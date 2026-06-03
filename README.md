# Kaggle Electronic Health Records (EHR) Data Exploration

This directory contains the Kaggle notebook and a helper script to extract FHIR resource types from the JSON data.

## Files

- [extract_resources.py](file:///Users/yogbatra/.gemini/antigravity-ide/scratch/kaggle_ehr_exploration/extract_resources.py): A Python script to extract and summarize all `resourceType` fields present in the JSON bundles.
- [electronic-health-records-ehrs-data-exploration.ipynb](file:///Users/yogbatra/.gemini/antigravity-ide/scratch/kaggle_ehr_exploration/electronic-health-records-ehrs-data-exploration.ipynb): The pulled Kaggle notebook.
- `0000e4c0-2057-4c43-a90e-33891c7bc097.json`: A sample patient bundle downloaded from the dataset `krsna540/synthea-dataset-jsons-ehr`.

## How to Use

### 1. Set environment variables
To use the Kaggle CLI:
```bash
export KAGGLE_API_TOKEN=<YOUR_KAGGLE_API_TOKEN>
```

### 2. Run the extraction script

To run the analysis script on a single file:
```bash
python3 extract_resources.py 0000e4c0-2057-4c43-a90e-33891c7bc097.json --output-csv sample_summary.csv
```

To run the analysis script on a directory of JSON files (e.g., after downloading the dataset):
```bash
python3 extract_resources.py /path/to/json/directory --output-csv resource_types_summary.csv
```
