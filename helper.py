# Copyright (c) 2025 Cyborg Business Development Solutions, LLC
# Licensed under the MIT License. See LICENSE file in the project root for full license information.
import re
import pdfplumber
import pandas as pd
from thefuzz import fuzz
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.chat_models import ChatOllama
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import PydanticOutputParser
from pydantic import BaseModel, Field
from typing import Optional
import config

# ==========================================
# 1. DATA MODELS
# ==========================================
class Requirement(BaseModel):
    req_id: str = Field(description="The paragraph number (e.g. C.3.2.1). Use 'N/A' if missing.")
    text: str = Field(description="The requirement text.")
    # Optional to handle lazy model outputs
    keyword: Optional[str] = Field(default="Unknown", description="Shall, Must, Will, or Evaluate")

class ExtractionResult(BaseModel):
    requirements: list[Requirement]

# Setup the Parser
parser = PydanticOutputParser(pydantic_object=ExtractionResult)

# ==========================================
# 2. PROMPTS
# ==========================================
PROMPT_SCANNER = """
You are a Compliance Scanner. Extract every mandatory requirement.
RULES:
1. Look for 'Shall', 'Must', 'Will'.
2. Be aggressive. If in doubt, extract it.
3. Return strictly valid JSON.

{format_instructions}
"""

PROMPT_READER = """
You are a Senior Systems Engineer. Read this entire section and extract the definitive list of requirements.
RULES:
1. Ignore general descriptions. Focus on binding contractor obligations.
2. For Section M, ignore what the Government will do; only list what the Offeror must demonstrate.
3. If a requirement has a list (a, b, c), include the list items in the text.
4. Return strictly valid JSON.

{format_instructions}
"""

# ==========================================
# 3. CORE FUNCTIONS
# ==========================================

def extract_text_sections(pdf_path):
    """Regex extraction logic."""
    print(f"📂 Loading PDF: {pdf_path}...")
    full_text = ""
    try:
        with pdfplumber.open(pdf_path) as pdf:
            for page in pdf.pages:
                text = page.extract_text(layout=True)
                if text: full_text += text + "\n"
    except FileNotFoundError:
        print(f"❌ Error: File not found at {pdf_path}")
        return {}

    sections = {}
    patterns = {
        'C': (r'(?m)^\s*SECTION\s+C', r'(?m)^\s*SECTION\s+D'),
        'L': (r'(?m)^\s*SECTION\s+L', r'(?m)^\s*SECTION\s+M'),
        'M': (r'(?m)^\s*SECTION\s+M', r'(?m)^\s*(?:\*\*\*?\s*END|EXHIBIT\s+[A-Z])')
    }
    
    for sec, (start_pat, end_pat) in patterns.items():
        match_start = re.search(start_pat, full_text, re.IGNORECASE)
        if match_start:
            start_idx = match_start.start()
            match_end = re.search(end_pat, full_text[start_idx:], re.IGNORECASE)
            if match_end:
                sections[sec] = full_text[start_idx : start_idx + match_end.start()]
            else:
                sections[sec] = full_text[start_idx:] 
            print(f"  ✅ Section {sec}: Found {len(sections[sec])} chars.")
        else:
            print(f"  ❌ Section {sec}: Not Found.")
            sections[sec] = ""
    return sections

def run_scanner_agent(text, section_name):
    """Agent A: Fast, medium chunks (High Recall)."""
    print(f"  🤖 Agent A (Scanner) working on Section {section_name}...")
    
    # Keep 8k context to prevent output truncation
    llm = ChatOllama(
        model=config.SCANNER_MODEL, 
        temperature=0, 
        keep_alive="5m", 
        format="json",
        num_ctx=8192
    )
    
    # OPTIMIZATION: 6000 chars is the Goldilocks zone.
    # ~1500 tokens input + ~6500 tokens output capacity = Safe from truncation.
    splitter = RecursiveCharacterTextSplitter(chunk_size=6000, chunk_overlap=500)
    chunks = splitter.split_text(text)
    
    print(f"     🚀 Processing {len(chunks)} chunks (Balanced Speed/Recall)...")
    
    reqs = []
    global_counter = 0 
    
    prompt = ChatPromptTemplate.from_messages([
        ("system", PROMPT_SCANNER),
        ("human", "{input}")
    ])
    
    chain = prompt | llm | parser
    
    for i, chunk in enumerate(chunks):
        print(f"     Processing Chunk {i+1}/{len(chunks)}...", end="\r")
        try:
            res = chain.invoke({
                "input": chunk,
                "format_instructions": parser.get_format_instructions()
            })
            if res and res.requirements:
                for r in res.requirements:
                    r_dict = r.model_dump()
                    r_dict['extraction_order'] = global_counter
                    reqs.append(r_dict)
                    global_counter += 1
        except Exception:
            continue
    
    print(f"\n     ✅ Scanner found {len(reqs)} items.")
    return reqs

def run_reader_agent(text, section_name):
    """Agent B: Slow, massive context (High Precision)."""
    print(f"  🧠 Agent B (Reader) analyzing Section {section_name} (Deep Think)...")
    
    llm = ChatOllama(
        model=config.READER_MODEL,
        temperature=0,
        num_ctx=config.READER_CONTEXT_WINDOW,
        keep_alive="5m",
        format="json"
    )
    
    splitter = RecursiveCharacterTextSplitter(chunk_size=50000, chunk_overlap=1000)
    large_chunks = splitter.split_text(text)
    
    reqs = []
    global_counter = 0 
    
    prompt = ChatPromptTemplate.from_messages([
        ("system", PROMPT_READER),
        ("human", "{input}")
    ])
    
    chain = prompt | llm | parser
    
    for i, chunk in enumerate(large_chunks):
        print(f"     Processing Big Block {i+1}/{len(large_chunks)}...", end="\r")
        try:
            res = chain.invoke({
                "input": chunk,
                "format_instructions": parser.get_format_instructions()
            })
            if res and res.requirements: 
                for r in res.requirements:
                    r_dict = r.model_dump()
                    r_dict['extraction_order'] = global_counter
                    reqs.append(r_dict)
                    global_counter += 1
        except Exception as e: 
            print(f"     ❌ Reader Error: {e}")
            
    print(f"\n     ✅ Reader found {len(reqs)} items.")
    return reqs

def reconcile_lists(scanner_list, reader_list):
    """Fuzzy matches items and merges consensus."""
    
    df_scan = pd.DataFrame(scanner_list)
    df_read = pd.DataFrame(reader_list)
    
    if df_scan.empty: return df_read.assign(Source="Reader Only") if not df_read.empty else pd.DataFrame()
    if df_read.empty: return df_scan.assign(Source="Scanner Only")
    
    final_rows = []
    reader_matched_indices = set()
    
    for _, scan_row in df_scan.iterrows():
        scan_text = scan_row['text']
        best_match_score = 0
        best_match_idx = -1
        
        for idx, read_row in df_read.iterrows():
            score = fuzz.token_sort_ratio(scan_text, read_row['text'])
            if score > best_match_score:
                best_match_score = score
                best_match_idx = idx
        
        if best_match_score > 85:
            merged_id = scan_row['req_id']
            if best_match_idx in df_read.index:
                read_id = df_read.loc[best_match_idx, 'req_id']
                if merged_id in ['N/A', 'None', None] and read_id not in ['N/A', 'None', None]:
                    merged_id = read_id
            
            final_rows.append({
                **scan_row, 
                'req_id': merged_id,
                'Source': 'Consensus (High Confidence)', 
                'Confidence': f"{best_match_score}%"
            })
            reader_matched_indices.add(best_match_idx)
        else:
            final_rows.append({**scan_row, 'Source': 'Scanner Only (Verify)', 'Confidence': 'N/A'})
            
    for idx, read_row in df_read.iterrows():
        if idx not in reader_matched_indices:
            final_rows.append({**read_row, 'Source': 'Reader Only (Context)', 'Confidence': 'N/A'})
            
    return pd.DataFrame(final_rows)