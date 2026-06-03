#!/usr/bin/env python3
import os
import json
import csv
import argparse
from collections import Counter
from pathlib import Path

def analyze_ehr_files(input_dir, output_csv=None):
    """
    Scans the input directory for JSON files, extracts resourceTypes from each file,
    and returns a summary of the unique resourceTypes and their counts.
    """
    input_path = Path(input_dir)
    if not input_path.exists():
        print(f"Error: Path '{input_dir}' does not exist.")
        return None

    # Gather all JSON files recursively
    if input_path.is_file():
        json_files = [input_path]
        print(f"Analyzing single file: {input_path}")
    else:
        json_files = list(input_path.glob("**/*.json"))
        print(f"Found {len(json_files)} JSON files in '{input_dir}'")

    if not json_files:
        print("No JSON files found to analyze.")
        return None

    # To store global counts
    global_counter = Counter()
    # To store per-file details
    file_summaries = []

    print("\nProcessing files...")
    processed_count = 0
    for file_path in json_files:
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            
            # Synthea JSONs are usually bundles containing an "entry" list
            entries = data.get("entry", [])
            if not isinstance(entries, list):
                # If it's not a standard FHIR bundle list, check if it's a single resource
                single_type = data.get("resourceType")
                if single_type:
                    global_counter[single_type] += 1
                    file_summaries.append({
                        "file_name": file_path.name,
                        "file_path": str(file_path.relative_to(input_path.parent)),
                        "resource_type": single_type,
                        "count": 1
                    })
                continue

            file_types = Counter()
            for entry in entries:
                resource = entry.get("resource", {})
                resource_type = resource.get("resourceType")
                if resource_type:
                    file_types[resource_type] += 1
                    global_counter[resource_type] += 1

            for r_type, count in file_types.items():
                file_summaries.append({
                    "file_name": file_path.name,
                    "file_path": str(file_path.relative_to(input_path.parent)),
                    "resource_type": r_type,
                    "count": count
                })
            
            processed_count += 1
            if processed_count % 100 == 0:
                print(f"Processed {processed_count}/{len(json_files)} files...")

        except (json.JSONDecodeError, IOError) as e:
            print(f"Warning: Failed to parse {file_path.name} - {e}")

    print(f"Successfully processed {processed_count} files.")

    # Print summary table
    print("\n" + "="*50)
    print(f"{'Resource Type':<30} | {'Total Count':<15}")
    print("="*50)
    for r_type, count in global_counter.most_common():
        print(f"{r_type:<30} | {count:<15}")
    print("="*50)

    # Save to CSV if requested
    if output_csv and file_summaries:
        try:
            with open(output_csv, "w", newline="", encoding="utf-8") as csvfile:
                fieldnames = ["file_name", "file_path", "resource_type", "count"]
                writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
                writer.writeheader()
                writer.writerows(file_summaries)
            print(f"\nDetailed file summaries saved to: {output_csv}")
        except IOError as e:
            print(f"Error saving CSV: {e}")

    return global_counter

def main():
    parser = argparse.ArgumentParser(description="Extract FHIR Resource Types from Synthea EHR JSON files.")
    parser.add_argument(
        "input_dir", 
        type=str, 
        help="Directory containing JSON files (or path to a single JSON file)"
    )
    parser.add_argument(
        "--output-csv", 
        type=str, 
        default="resource_types_summary.csv",
        help="Path to save the detailed CSV output"
    )
    args = parser.parse_args()

    analyze_ehr_files(args.input_dir, args.output_csv)

if __name__ == "__main__":
    main()
