#!/usr/bin/env python3
import zipfile
import random
from pathlib import Path

def main():
    zip_path = Path('synthea-dataset-jsons-ehr.zip')
    out_dir = Path('kaggle_synthea_full_data')
    out_dir.mkdir(parents=True, exist_ok=True)
    
    print(f"Opening zip file {zip_path}...")
    with zipfile.ZipFile(zip_path, 'r') as zip_ref:
        # Get list of all json files inside the archive
        all_files = [f for f in zip_ref.namelist() if f.endswith('.json')]
        total_files = len(all_files)
        print(f"Found {total_files} JSON files inside zip.")
        
        # Sample 6,000 files randomly
        sample_size = min(total_files, 6000)
        print(f"Randomly selecting {sample_size} files to extract...")
        sampled_files = random.sample(all_files, k=sample_size)
        
        # Extract files preserving directory structure
        print("Extracting files...")
        for idx, f_name in enumerate(sampled_files, 1):
            if idx % 1000 == 0 or idx == sample_size:
                print(f"Extracted {idx} of {sample_size} files...")
            zip_ref.extract(f_name, path=out_dir)
            
    print(f"\nExtraction complete! Files are saved in '{out_dir}/fhir/'.")

if __name__ == '__main__':
    main()
