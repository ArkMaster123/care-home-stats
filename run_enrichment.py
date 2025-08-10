#!/usr/bin/env python3
"""
Simple wrapper to run the Care Home Enrichment Pipeline
======================================================

This script makes it easy to run the enrichment pipeline on your critical care homes.
"""

import subprocess
import sys
import os

def main():
    print("🚀 Care Home Enrichment Pipeline")
    print("=" * 50)
    
    # Show available CSV files
    csv_files = []
    
    # Check critical_carehomes_for_enrichment folder
    if os.path.exists("critical_carehomes_for_enrichment"):
        for file in os.listdir("critical_carehomes_for_enrichment"):
            if file.endswith('.csv'):
                csv_files.append(f"critical_carehomes_for_enrichment/{file}")
    
    # Check current directory
    for file in os.listdir('.'):
        if file.endswith('.csv'):
            csv_files.append(file)
    
    if csv_files:
        print("📁 Available CSV files:")
        for i, csv_file in enumerate(csv_files, 1):
            file_size = os.path.getsize(csv_file) / 1024  # KB
            print(f"  {i}. {csv_file} ({file_size:.1f} KB)")
        
        choice = input(f"\n🤔 Select CSV file (1-{len(csv_files)}) or enter custom path: ").strip()
        
        try:
            choice_num = int(choice)
            if 1 <= choice_num <= len(csv_files):
                input_csv = csv_files[choice_num - 1]
            else:
                input_csv = choice
        except ValueError:
            input_csv = choice
    else:
        input_csv = input("📁 Enter path to your CSV file: ").strip()
    
    # Validate file exists
    if not os.path.exists(input_csv):
        print(f"❌ Error: File '{input_csv}' not found!")
        sys.exit(1)
    
    # Show file info
    file_size = os.path.getsize(input_csv) / 1024  # KB
    print(f"\n📊 Selected file: {input_csv}")
    print(f"📏 Size: {file_size:.1f} KB")
    
    # Show what the pipeline will do
    print("\n🔧 This will run the enrichment pipeline:")
    print("1. 🌐 Website Discovery (Google CSE API)")
    print("2. 👥 Leadership Data Extraction (Firecrawl + OpenAI)")
    print("3. 📊 CSV Output (no database updates)")
    
    # Show output file name
    output_file = input_csv.replace('.csv', '_completed.csv')
    print(f"\n💾 Output will be saved as: {output_file}")
    
    # Ask for confirmation
    response = input("\nDo you want to proceed? (y/N): ")
    if response.lower() != 'y':
        print("❌ Cancelled by user")
        sys.exit(0)
    
    # Ask for max entries (for testing)
    max_entries = input("\nHow many care homes to process? (press Enter for all): ")
    max_entries = int(max_entries) if max_entries.strip() else None
    
    # Build the command
    cmd = [
        "python3", "master_enrichment_pipeline.py",
        input_csv,
        "--stages", "website,leadership"
    ]
    
    if max_entries:
        cmd.extend(["--max-entries", str(max_entries)])
    
    print(f"\n🔧 Running command: {' '.join(cmd)}")
    print("\n" + "=" * 60)
    
    # Run the pipeline
    try:
        subprocess.run(cmd, check=True)
        print("\n✅ Enrichment pipeline completed successfully!")
        
        # Show output files
        base_name = input_csv.replace('.csv', '')
        output_files = [
            f"{base_name}_completed.csv",
            f"{base_name}_enrichment_report.json"
        ]
        
        print("\n📁 Generated files:")
        for file in output_files:
            if os.path.exists(file):
                file_size = os.path.getsize(file) / 1024  # KB
                print(f"  ✅ {file} ({file_size:.1f} KB)")
            else:
                print(f"  ❌ {file} (not found)")
                
    except subprocess.CalledProcessError as e:
        print(f"\n❌ Pipeline failed with error code: {e.returncode}")
        sys.exit(1)
    except KeyboardInterrupt:
        print("\n❌ Pipeline interrupted by user")
        sys.exit(1)

if __name__ == "__main__":
    main() 