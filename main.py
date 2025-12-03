# Copyright (c) 2025 Cyborg Business Development Solutions, LLC
# Licensed under the MIT License. See LICENSE file in the project root for full license information.
import pandas as pd
import numpy as np
import config
import helper

def main():
    print("🚀 STARTING SOVEREIGN AI COMPLIANCE ENGINE...")
    
    # 1. Ingest PDF
    sections = helper.extract_text_sections(config.PDF_PATH)
    
    all_dfs = []
    
    # 2. Process Each Section
    for sec in ['C', 'L', 'M']:
        text = sections.get(sec, "")
        if not text: continue
        
        print(f"\n--- ⚡ Processing Section {sec} ---")
        
        # Run Agents (Now optimized for 64GB VRAM in helper.py)
        scan_results = helper.run_scanner_agent(text, sec)
        read_results = helper.run_reader_agent(text, sec)
        
        # Reconcile (Fuzzy Matcher)
        print(f"  ⚖️ Reconciling Section {sec}...")
        df_sec = helper.reconcile_lists(scan_results, read_results)
        
        if not df_sec.empty:
            df_sec['Section'] = sec
            all_dfs.append(df_sec)
        
    # 3. Export & Post-Processing
    if all_dfs:
        final_df = pd.concat(all_dfs, ignore_index=True)
        
        # --- SMART FILL LOGIC (The "Human" Intuition) ---
        print("\n🔧 Applying Smart ID Inference...")
        
        # A. Sort by Section and Extraction Order to restore document sequence
        # (Crucial: This puts the 'N/A' rows immediately after their parent requirement)
        if 'extraction_order' in final_df.columns:
            final_df = final_df.sort_values(by=['Section', 'extraction_order'])
        
        # B. Convert "N/A" strings to actual Empty values (NaN)
        final_df['req_id'] = final_df['req_id'].replace({'N/A': np.nan, 'None': np.nan, 'nan': np.nan, None: np.nan})
        
        # C. Forward Fill (ffill)
        # If Row 10 is 'C.3.1' and Row 11 is NaN, Row 11 becomes 'C.3.1'
        final_df['inferred_id'] = final_df.groupby('Section')['req_id'].ffill()
        
        # D. Tag the inferred IDs so the user knows AI guessed them
        mask = final_df['req_id'].isna() & final_df['inferred_id'].notna()
        final_df.loc[mask, 'req_id'] = final_df.loc[mask, 'inferred_id'] + " (Inferred)"
        
        # E. Cleanup: If still NaN (orphans at start of section), revert to "N/A"
        final_df['req_id'] = final_df['req_id'].fillna('N/A')
        final_df = final_df.drop(columns=['inferred_id'])
        # --- END SMART FILL ---

        # 4. Final Ranking & Sorting
        # We prioritize Consensus items, then high-value Context items
        final_df['sort_rank'] = final_df['Source'].map({
            'Consensus (High Confidence)': 1,
            'Reader Only (Context)': 2,
            'Scanner Only (Verify)': 3
        })
        
        # Sort by Section -> ID -> Quality
        final_df = final_df.sort_values(by=['Section', 'req_id', 'sort_rank'])
        
        # Select professional columns for output
        output_cols = ['Section', 'req_id', 'text', 'keyword', 'Source', 'Confidence']
        # Filter to ensure we only select columns that exist (in case of empty run)
        final_cols = [c for c in output_cols if c in final_df.columns]
        
        filename = "OMFV_100_Percent_Compliance_Matrix_Optimized.xlsx"
        final_df[final_cols].to_excel(filename, index=False)
        
        print("\n" + "="*50)
        print(f"🎉 DONE. Matrix saved to {filename}")
        print(f"📊 Total Requirements: {len(final_df)}")
        print(f"🧠 Smart Inferences Made: {mask.sum()}")
        print("="*50)
    else:
        print("❌ No requirements extracted.")

if __name__ == "__main__":
    main()