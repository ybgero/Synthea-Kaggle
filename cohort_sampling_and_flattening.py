#!/usr/bin/env python3
"""
FHIR R4 Bundle Cohort Sampling and Flattening Script
Author: Senior Healthcare Data Engineer

This script scans a directory of Synthea JSON files, performs simple random sampling
to select exactly 5000 patient cohort files, and flattens their contents into four
relational CSV tables (Patients, Encounters, Procedures, CarePlans) for dashboard utilization.
"""

import os
import json
import random
import argparse
import hashlib
import uuid
from pathlib import Path
import pandas as pd

def parse_args():
    parser = argparse.ArgumentParser(description="Sample and flatten FHIR R4 patient bundles.")
    parser.add_argument(
        "--input-dir",
        type=str,
        default="./kaggle_synthea_full_data",
        help="Path to the directory containing raw JSON bundles (default: ./kaggle_synthea_full_data)"
    )
    parser.add_argument(
        "--sample-size",
        type=int,
        default=5000,
        help="Number of files to sample (default: 5000)"
    )
    return parser.parse_args()

def generate_deterministic_id(file_name, resource_type, index):
    """Generates a reproducible UUID based on file name, resource type, and index in file."""
    hash_input = f"{file_name}_{resource_type}_{index}"
    hash_hex = hashlib.sha256(hash_input.encode('utf-8')).hexdigest()
    # Create UUID using the first 32 characters of the hex hash
    return str(uuid.UUID(hash_hex[:32]))

def collect_fhir_resources(sampled_files):
    """
    Iterates through the sampled JSON bundles and extracts Patient, Encounter,
    Procedure, and CarePlan resource dictionaries. Generates deterministic IDs
    for resources that do not have a root ID.
    """
    patients = []
    encounters = []
    procedures = []
    careplans = []

    total_files = len(sampled_files)
    print(f"\n--- Starting FHIR Bundle Extraction (Processing {total_files} files) ---")

    for idx, file_path in enumerate(sampled_files, 1):
        if idx % 1000 == 0 or idx == total_files:
            print(f"Processing file {idx} of {total_files}...")

        try:
            with open(file_path, "r", encoding="utf-8") as f:
                bundle = json.load(f)

            entries = bundle.get("entry", [])
            if not isinstance(entries, list):
                continue

            # Counters for resources lacking a root ID inside the file
            proc_idx = 0
            cp_idx = 0

            for entry in entries:
                resource = entry.get("resource", {})
                resource_type = resource.get("resourceType")

                if not resource_type:
                    continue

                if resource_type == "Patient":
                    # Fallback ID generation if missing
                    if "id" not in resource or not resource["id"]:
                        resource["id"] = generate_deterministic_id(file_path.name, "Patient", 1)
                    patients.append(resource)

                elif resource_type == "Encounter":
                    # Fallback ID generation if missing
                    if "id" not in resource or not resource["id"]:
                        resource["id"] = generate_deterministic_id(file_path.name, "Encounter", len(encounters) + 1)
                    encounters.append(resource)

                elif resource_type == "Procedure":
                    proc_idx += 1
                    if "id" not in resource or not resource["id"]:
                        resource["id"] = generate_deterministic_id(file_path.name, "Procedure", proc_idx)
                    procedures.append(resource)

                elif resource_type == "CarePlan":
                    cp_idx += 1
                    if "id" not in resource or not resource["id"]:
                        resource["id"] = generate_deterministic_id(file_path.name, "CarePlan", cp_idx)
                    careplans.append(resource)

        except (json.JSONDecodeError, IOError) as e:
            print(f"Warning: Failed to read/parse {file_path.name} due to: {e}")

    print("FHIR Bundle Extraction completed successfully.")
    return patients, encounters, procedures, careplans

def extract_procedure_name(row):
    """Helper to extract Procedure name from code.coding[0].display or code.text"""
    codings = row.get("code.coding")
    if isinstance(codings, list) and len(codings) > 0:
        coding = codings[0]
        if isinstance(coding, dict) and "display" in coding:
            return coding["display"]
    
    text = row.get("code.text")
    if pd.notna(text):
        return text
    return None

def extract_procedure_date(row):
    """Helper to extract performed date from performedDateTime or performedPeriod.start"""
    dt = row.get("performedDateTime")
    if pd.notna(dt):
        return dt
    
    period_start = row.get("performedPeriod.start")
    if pd.notna(period_start):
        return period_start
    return None

def extract_careplan_category(row):
    """Helper to extract CarePlan category/name from category[0].coding[0].display or category[0].text"""
    categories = row.get("category")
    if isinstance(categories, list) and len(categories) > 0:
        category = categories[0]
        if isinstance(category, dict):
            codings = category.get("coding")
            if isinstance(codings, list) and len(codings) > 0:
                coding = codings[0]
                if isinstance(coding, dict) and "display" in coding:
                    return coding["display"]
            text = category.get("text")
            if pd.notna(text):
                return text
    return None

def extract_encounter_patient_id(row):
    """Resolves Patient ID reference using subject.reference or patient.reference"""
    ref = row.get("subject.reference")
    if pd.notna(ref):
        return ref
    ref = row.get("patient.reference")
    if pd.notna(ref):
        return ref
    return None

def extract_procedure_patient_id(row):
    """Resolves Patient ID reference using subject.reference or patient.reference"""
    ref = row.get("subject.reference")
    if pd.notna(ref):
        return ref
    ref = row.get("patient.reference")
    if pd.notna(ref):
        return ref
    return None

def extract_careplan_patient_id(row):
    """Resolves Patient ID reference using subject.reference or patient.reference"""
    ref = row.get("subject.reference")
    if pd.notna(ref):
        return ref
    ref = row.get("patient.reference")
    if pd.notna(ref):
        return ref
    return None

def main():
    args = parse_args()
    input_path = Path(args.input_dir)

    if not input_path.exists():
        print(f"Error: Input directory '{args.input_dir}' does not exist.")
        return

    # Task 1: Data Sampling
    print(f"Scanning directory '{args.input_dir}' for JSON files...")
    json_files = list(input_path.glob("**/*.json"))
    total_found = len(json_files)
    print(f"Found {total_found} JSON files recursively in the folder.")

    if total_found == 0:
        print("Error: No JSON files found to process.")
        return

    sample_size = min(total_found, args.sample_size)
    print(f"Performing Simple Random Sampling: Selecting exactly {sample_size} cohort files...")
    random.seed(42)  # For reproducible cohort sampling
    sampled_files = random.sample(json_files, k=sample_size)

    # Task 2: Data Extraction
    patients_raw, encounters_raw, procedures_raw, careplans_raw = collect_fhir_resources(sampled_files)

    print("\n--- Flattening and Cleaning Tables with Pandas ---")

    # 1. Patients Table
    if patients_raw:
        patients_df = pd.json_normalize(patients_raw)
        # Flatten address city field
        if "address" in patients_df.columns:
            patients_df["city"] = patients_df["address"].apply(
                lambda x: x[0].get("city") if isinstance(x, list) and len(x) > 0 and isinstance(x[0], dict) else None
            )
        else:
            patients_df["city"] = None
        
        # Ensure column presence for structural safety
        for col in ["id", "gender", "birthDate"]:
            if col not in patients_df.columns:
                patients_df[col] = None
        
        patients_final = patients_df[["id", "gender", "birthDate", "city"]].copy()
    else:
        patients_final = pd.DataFrame(columns=["id", "gender", "birthDate", "city"])

    # 2. Encounters Table
    if encounters_raw:
        encounters_df = pd.json_normalize(encounters_raw)
        
        encounters_df["patient_id"] = encounters_df.apply(extract_encounter_patient_id, axis=1)
        
        # Safe extract of class.code
        if "class.code" in encounters_df.columns:
            encounters_df["encounter_class"] = encounters_df["class.code"]
        elif "class" in encounters_df.columns:
            encounters_df["encounter_class"] = encounters_df["class"].apply(
                lambda x: x.get("code") if isinstance(x, dict) else x
            )
        else:
            encounters_df["encounter_class"] = None

        # Safe extract of period.start
        if "period.start" in encounters_df.columns:
            encounters_df["start_date"] = encounters_df["period.start"]
        elif "period" in encounters_df.columns:
            encounters_df["start_date"] = encounters_df["period"].apply(
                lambda x: x.get("start") if isinstance(x, dict) else None
            )
        else:
            encounters_df["start_date"] = None

        for col in ["id", "patient_id", "encounter_class", "start_date"]:
            if col not in encounters_df.columns:
                encounters_df[col] = None

        encounters_final = encounters_df[["id", "patient_id", "encounter_class", "start_date"]].copy()
    else:
        encounters_final = pd.DataFrame(columns=["id", "patient_id", "encounter_class", "start_date"])

    # 3. Procedures Table
    if procedures_raw:
        procedures_df = pd.json_normalize(procedures_raw)
        
        procedures_df["patient_id"] = procedures_df.apply(extract_procedure_patient_id, axis=1)
        procedures_df["procedure_name"] = procedures_df.apply(extract_procedure_name, axis=1)
        procedures_df["performed_date"] = procedures_df.apply(extract_procedure_date, axis=1)

        for col in ["id", "patient_id", "procedure_name", "performed_date"]:
            if col not in procedures_df.columns:
                procedures_df[col] = None

        procedures_final = procedures_df[["id", "patient_id", "procedure_name", "performed_date"]].copy()
    else:
        procedures_final = pd.DataFrame(columns=["id", "patient_id", "procedure_name", "performed_date"])

    # 4. CarePlans Table
    if careplans_raw:
        careplans_df = pd.json_normalize(careplans_raw)
        
        careplans_df["patient_id"] = careplans_df.apply(extract_careplan_patient_id, axis=1)
        careplans_df["category_name"] = careplans_df.apply(extract_careplan_category, axis=1)

        for col in ["id", "patient_id", "status", "category_name"]:
            if col not in careplans_df.columns:
                careplans_df[col] = None

        careplans_final = careplans_df[["id", "patient_id", "status", "category_name"]].copy()
    else:
        careplans_final = pd.DataFrame(columns=["id", "patient_id", "status", "category_name"])

    # Data Quality: Strip both 'Patient/' and 'urn:uuid:' prefixes from references
    for df in [encounters_final, procedures_final, careplans_final]:
        if "patient_id" in df.columns:
            df["patient_id"] = (
                df["patient_id"]
                .astype(str)
                .str.replace("Patient/", "", regex=False)
                .str.replace("urn:uuid:", "", regex=False)
            )

    # Data Quality: Clean up root ID references if they use urn:uuid: format (like in resource references)
    for df in [patients_final, encounters_final, procedures_final, careplans_final]:
        if "id" in df.columns:
            df["id"] = df["id"].astype(str).str.replace("urn:uuid:", "", regex=False)

    # Data Quality: Deduplicate tables on unique resource IDs
    patients_final = patients_final.drop_duplicates(subset=["id"], keep="first")
    encounters_final = encounters_final.drop_duplicates(subset=["id"], keep="first")
    procedures_final = procedures_final.drop_duplicates(subset=["id"], keep="first")
    careplans_final = careplans_final.drop_duplicates(subset=["id"], keep="first")

    # Save to CSV Files
    patients_final.to_csv("patients.csv", index=False)
    encounters_final.to_csv("encounters.csv", index=False)
    procedures_final.to_csv("procedures.csv", index=False)
    careplans_final.to_csv("careplans.csv", index=False)

    print("\n--- Export Summary ---")
    print(f"Patients Table:     {len(patients_final)} unique records saved to 'patients.csv'")
    print(f"Encounters Table:   {len(encounters_final)} unique records saved to 'encounters.csv'")
    print(f"Procedures Table:   {len(procedures_final)} unique records saved to 'procedures.csv'")
    print(f"CarePlans Table:    {len(careplans_final)} unique records saved to 'careplans.csv'")
    print("----------------------")
    print("Process complete!")

if __name__ == "__main__":
    main()
