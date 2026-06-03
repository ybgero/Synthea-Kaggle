#!/usr/bin/env python3
import os
import sys
from pathlib import Path
from kaggle.api.kaggle_api_extended import KaggleApi

def download_100_files():
    dataset = 'krsna540/synthea-dataset-jsons-ehr'
    output_dir = Path('patient_data_100')
    output_dir.mkdir(parents=True, exist_ok=True)
    
    print("Authenticating with Kaggle...")
    api = KaggleApi()
    try:
        api.authenticate()
    except Exception as e:
        print(f"Failed to authenticate with Kaggle. Make sure KAGGLE_API_TOKEN is exported. Error: {e}")
        sys.exit(1)
        
    print(f"Retrieving first 100 files from dataset '{dataset}'...")
    try:
        res = api.dataset_list_files(dataset, page_size=100)
        files = res.files
    except Exception as e:
        print(f"Failed to list dataset files: {e}")
        sys.exit(1)
        
    if not files:
        print("No files found.")
        sys.exit(1)
        
    num_to_download = min(len(files), 100)
    print(f"Found {len(files)} files. Downloading the first {num_to_download} files to '{output_dir}'...")
    
    for idx, f in enumerate(files[:num_to_download], 1):
        file_name = f.name
        dest_filename = Path(file_name).name
        dest_path = output_dir / dest_filename
        
        if dest_path.exists():
            print(f"[{idx}/{num_to_download}] {dest_filename} already exists. Skipping.")
            continue
            
        print(f"[{idx}/{num_to_download}] Downloading {file_name}...")
        try:
            api.dataset_download_file(dataset, file_name, path=str(output_dir), quiet=True)
        except Exception as e:
            print(f"Warning: Failed to download {file_name}: {e}")
            
    print("\nDownload complete!")

if __name__ == '__main__':
    download_100_files()
