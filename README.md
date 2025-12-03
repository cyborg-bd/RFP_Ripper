# 🤖 RFP Ripper: Sovereign AI Compliance Agent

**A Dual-Agent AI Audit System for Defense Proposals (Local Compute)**

## 🚀 Overview
RFP Ripper is a "Cyborg" compliance tool designed to shred complex Government Requests for Proposals (RFPs) using **local, sovereign AI**. 

Unlike cloud-based wrappers, this tool runs entirely offline on consumer hardware (tested on ASUS Z13 / Ryzen AI 9), demonstrating **Zero Data Leakage** for sensitive defense workflows (ITAR/CUI).

It employs a **Dual-Path Consensus Architecture**:
1.  **Agent A (The Scanner):** Uses `Llama 3` with high-speed chunking to maximize recall (finding every "shall").
2.  **Agent B (The Reader):** Uses `Llama 3.1` with a **128k Context Window** to read entire sections at once, understanding deep context and resolving list logic.
3.  **The Judge:** A fuzzy-logic reconciliation engine that merges results to create a **100% Compliance Matrix**.

## ⚡ Key Features
* **Sovereign Compute:** Runs 100% local via Ollama. No API bills, no data leaving your laptop.
* **128k Context Handling:** Processes massive technical specs (Section C) without truncation using memory optimization.
* **AMD Ryzen AI Optimization:** Includes hardware workarounds for RDNA 3.5 (Radeon 890M) acceleration.
* **Smart Fill:** auto-infers missing paragraph numbers based on document sequence.

## 📂 Data Source (The Target)

This project was stress-tested against the publicly available **OMFV (Optionally Manned Fighting Vehicle)** Phase 3-4 Request for Proposal (RFP), one of the most complex solicitation documents in recent Army history.

* **Official Solicitation:** [SAM.gov - W56HZV-22-R-0026](https://sam.gov/workspace/contract/opp/be550581dc2f438ea24c785f469d3d52/view)
* **Target File:** `W56HZV-22-R-0026_Conformed_26SEP2022.pdf` (Approx. 9MB)
* **Complexity:** 800+ requirements across Section C, L, and M.

**Reproducibility:**
To replicate our results, download the conformed PDF from the link above and place it in your `data/` folder.

## 📊 Results (Case Study: OMFV Phase 3-4)

We stress-tested this engine against the **OMFV Solicitation (W56HZV-22-R-0026)**, processing 300+ pages of dense technical requirements.

### 📥 Input Data
* **Source:** [SAM.gov](https://sam.gov/workspace/contract/opp/be550581dc2f438ea24c785f469d3d52/view)
* **File:** `W56HZV-22-R-0026_Conformed_26SEP2022.pdf` (9MB)
* **Scope:** Section C (SOW), Section L (Instructions), Section M (Evaluation).

### 📤 Output Metrics
| Metric | Count | Description |
| :--- | :--- | :--- |
| **Total Requirements** | **835** | Total unique binding obligations found. |
| **High Confidence** | **199** | "Golden" requirements verified by both AI agents independently. |
| **Contextual Findings** | **168** | Complex lists/tables found *only* by the 128k Reader Agent (Human-like precision). |
| **Noise Reduction** | **-40%** | Optimization removed ~400 redundant "shall" statements compared to standard scrapers. |

📂 **Download the full output:** [OMFV_Compliance_Matrix_Example.xlsx](sample/OMFV_Compliance_Matrix_Example.xlsx)

### 🔑 ROI Takeaways
1.  **Consensus Eliminates Hallucinations:** The "Consensus" method mathematically validates requirements. If Agent A (Scanner) and Agent B (Reader) agree, there is a very high probability that the requirement is real.
2.  **Human-in-the-Loop:** Because there are a number of implied or nuanced requirements, this was a challenging task. The RFP Ripper, overall, performed well - though you will see some false positives in the dataset (not many). More importantly, the output correctly flagged the items that required human verification. Sometimes they were real, sometimes they were not. 
3.  **The "One-Hour" Audit:** The system processed the entire solicitation in **~60 minutes of unattended background compute** on a consumer laptop.
    * *Human Benchmark:* ~3-5 business days (Manual Shred).
    * *Cloud Benchmark:* Faster, but requires uploading sensitive/classified data.
    * *Cyborg Benchmark:* 100% Local, 100% Private, while you eat lunch.
3.  **Deep Context Logic:** The runtime reflects the **128k Context Reader** (Agent B) performing deep analysis on massive text blocks to reconstruct fragmented deliverables lists that standard "fast" scrapers miss.

## 🛠️ Architecture
```mermaid
graph TD
    PDF["RFP PDF"] --> Regex["Regex Pre-Processor"]
    Regex --> SectionC["Section C: SOW"]
    Regex --> SectionL["Section L: Instructions"]
    Regex --> SectionM["Section M: Eval Criteria"]
    
    SectionC --> AgentA["Agent A: Scanner (Llama 3)"]
    SectionC --> AgentB["Agent B: Reader (Llama 3.1 - 128k)"]
    
    AgentA --> ListA["High Recall List"]
    AgentB --> ListB["High Precision List"]
    
    ListA --> Judge["Fuzzy Logic Judge"]
    ListB --> Judge
    
    Judge --> Excel["Compliance Matrix (.xlsx)"]
```
## ⚙️ Hardware Requirements

This tool is optimized for **Unified Memory** architectures (Apple Silicon M2/M3 or AMD Ryzen AI), but works on discrete NVIDIA GPUs as well.

| Component | Minimum | Recommended (128k Context) |
| :--- | :--- | :--- |
| **RAM** | 32 GB | **64 GB+** (Crucial for Agent B) |
| **GPU VRAM** | 12 GB | **24 GB+** (or Unified Memory) |
| **GPU Model** | RTX 3060 / Radeon 780M | **RTX 4090 / Radeon 890M** |
| **Storage** | 20 GB SSD | 50 GB SSD (for Model Weights) |

## 📦 Installation

### 1. Environment Setup
Clone the repo and install dependencies:
```bash
git clone https://github.com/cyborg-bd/RFP_Ripper.git
cd RFP_Ripper
pip install -r requirements.txt
```

### 2. Install Ollama & Pull Models
Download Ollama, then pull the specific models used by the agents:
```bash
# Agent A (Scanner) - Fast
ollama pull llama3
```
```bash
# Agent B (Reader) - Smart (128k context support)
ollama pull llama3.1
```

### 3. Configuration
Rename config.example.py to config.py and set your target file:

```bash
# config.py
PDF_PATH = "data/my_rfp.pdf"
SCANNER_MODEL = "llama3"
READER_MODEL = "llama3.1"
READER_CONTEXT_WINDOW = 131072  # Force 128k context
```

## 🏃 Usage
Ensure Ollama is running (System Tray or ollama serve).

Run the pipeline:
```bash
python main.py
```
The Process:

* Phase 1 (Scanning): Fast scroll. Agent A breaks the doc into 15k character chunks.

* Phase 2 (Reading): Deep think. Agent B loads the full section into VRAM (may pause for 1-2 mins to load).

* Phase 3 (Reconciliation): The "Judge" compares lists and generates the Excel matrix.

## 📄 License
MIT License.

Copyright (c) 2025 Cyborg Business Development Solutions, LLC.

Disclaimer: This tool is for information extraction only. Always verify compliance matrices with a human Proposal Manager.