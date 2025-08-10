import pandas as pd
import json
from collections import Counter
import re
from urllib.parse import urlparse

def analyze_duplicate_websites(csv_file='carehomes_websites.csv'):
    """
    Check how many care homes have the same website and how many times that website is repeating.
    
    Args:
        csv_file (str): Path to the CSV file containing care homes data
        
    Returns:
        dict: Analysis results with duplicate website information
    """
    try:
        df = pd.read_csv(csv_file)
        print(f"📊 Loaded {len(df)} care homes from {csv_file}")
        
        # Remove rows with no website or empty website
        df_clean = df.dropna(subset=['website'])
        df_clean = df_clean[df_clean['website'].str.strip() != '']
        df_clean = df_clean[df_clean['website'] != 'nan']
        
        print(f"📊 After cleaning: {len(df_clean)} care homes with valid websites")
        
        # Count website occurrences
        website_counts = Counter(df_clean['website'])
        
        # Find duplicates (websites that appear more than once)
        duplicates = {website: count for website, count in website_counts.items() if count > 1}
        
        print(f"\n🔍 DUPLICATE WEBSITE ANALYSIS")
        print("=" * 50)
        print(f"Total unique websites: {len(website_counts)}")
        print(f"Websites with duplicates: {len(duplicates)}")
        
        if duplicates:
            print(f"\n📋 DUPLICATE WEBSITES:")
            for website, count in sorted(duplicates.items(), key=lambda x: x[1], reverse=True):
                print(f"  • {website} (appears {count} times)")
                
                # Show which care homes have this website
                carehomes_with_website = df_clean[df_clean['website'] == website]
                print(f"    Care homes with this website:")
                for _, row in carehomes_with_website.iterrows():
                    print(f"      - {row['name']} (Company: {row.get('company_name', 'N/A')})")
                print()
        
        return {
            'total_carehomes': len(df),
            'carehomes_with_websites': len(df_clean),
            'unique_websites': len(website_counts),
            'duplicate_websites': len(duplicates),
            'duplicate_details': duplicates
        }
        
    except FileNotFoundError:
        print(f"❌ Error: {csv_file} not found!")
        return None
    except Exception as e:
        print(f"❌ Error analyzing duplicate websites: {e}")
        return None

def check_company_name_consistency(csv_file='carehomes_websites.csv'):
    """
    Check if the website and company name are the same for duplicate website instances.
    
    Args:
        csv_file (str): Path to the CSV file containing care homes data
        
    Returns:
        dict: Analysis results with company name consistency information
    """
    try:
        df = pd.read_csv(csv_file)
        
        # Remove rows with no website or empty website
        df_clean = df.dropna(subset=['website'])
        df_clean = df_clean[df_clean['website'].str.strip() != '']
        df_clean = df_clean[df_clean['website'] != 'nan']
        
        # Count website occurrences
        website_counts = Counter(df_clean['website'])
        duplicates = {website: count for website, count in website_counts.items() if count > 1}
        
        print(f"\n🏢 COMPANY NAME CONSISTENCY ANALYSIS")
        print("=" * 50)
        
        inconsistent_groups = []
        consistent_groups = []
        
        for website, count in duplicates.items():
            carehomes_with_website = df_clean[df_clean['website'] == website]
            company_names = carehomes_with_website['company_name'].dropna().unique()
            
            print(f"\n🌐 Website: {website}")
            print(f"   Appears {count} times")
            print(f"   Unique company names: {len(company_names)}")
            
            if len(company_names) > 1:
                print(f"   ❌ INCONSISTENT - Multiple company names found:")
                inconsistent_groups.append({
                    'website': website,
                    'count': count,
                    'company_names': company_names.tolist(),
                    'carehomes': carehomes_with_website[['name', 'company_name']].to_dict('records')
                })
                for company in company_names:
                    print(f"     • {company}")
            else:
                print(f"   ✅ CONSISTENT - All care homes have same company name: {company_names[0]}")
                consistent_groups.append({
                    'website': website,
                    'count': count,
                    'company_name': company_names[0],
                    'carehomes': carehomes_with_website[['name', 'company_name']].to_dict('records')
                })
        
        print(f"\n📊 SUMMARY:")
        print(f"   Consistent groups: {len(consistent_groups)}")
        print(f"   Inconsistent groups: {len(inconsistent_groups)}")
        
        return {
            'consistent_groups': consistent_groups,
            'inconsistent_groups': inconsistent_groups,
            'total_duplicate_groups': len(duplicates)
        }
        
    except FileNotFoundError:
        print(f"❌ Error: {csv_file} not found!")
        return None
    except Exception as e:
        print(f"❌ Error checking company name consistency: {e}")
        return None

def remove_carehomes_without_websites(csv_file='carehomes_websites.csv', output_file=None):
    """
    Remove care homes with no website and save the cleaned data.
    
    Args:
        csv_file (str): Path to the input CSV file
        output_file (str): Path to save the cleaned CSV file (default: adds '_cleaned' suffix)
        
    Returns:
        bool: True if successful, False otherwise
    """
    try:
        df = pd.read_csv(csv_file)
        original_count = len(df)
        
        print(f"📊 Original care homes: {original_count}")
        
        # Remove rows with no website or empty website
        df_cleaned = df.dropna(subset=['website'])
        df_cleaned = df_cleaned[df_cleaned['website'].str.strip() != '']
        df_cleaned = df_cleaned[df_cleaned['website'] != 'nan']
        
        removed_count = original_count - len(df_cleaned)
        
        print(f"📊 Care homes with websites: {len(df_cleaned)}")
        print(f"🗑️  Removed care homes without websites: {removed_count}")
        
        # Generate output filename if not provided
        if output_file is None:
            name_parts = csv_file.rsplit('.', 1)
            output_file = f"{name_parts[0]}_cleaned.{name_parts[1]}"
        
        # Save cleaned data
        df_cleaned.to_csv(output_file, index=False)
        print(f"💾 Cleaned data saved to: {output_file}")
        
        return True
        
    except FileNotFoundError:
        print(f"❌ Error: {csv_file} not found!")
        return False
    except Exception as e:
        print(f"❌ Error removing care homes without websites: {e}")
        return False

def check_websites_with_directories(csv_file='carehomes_websites.csv'):
    """
    Check if any websites have directories in their URL paths.
    
    Args:
        csv_file (str): Path to the CSV file containing care homes data
        
    Returns:
        dict: Analysis results with directory information
    """
    try:
        df = pd.read_csv(csv_file)
        print(f"📊 Loaded {len(df)} care homes from {csv_file}")
        
        # Remove rows with no website or empty website
        df_clean = df.dropna(subset=['website'])
        df_clean = df_clean[df_clean['website'].str.strip() != '']
        df_clean = df_clean[df_clean['website'] != 'nan']
        
        print(f"📊 After cleaning: {len(df_clean)} care homes with valid websites")
        
        websites_with_directories = []
        websites_without_directories = []
        
        # Look for directory sites
        directory_keywords = ['directory', 'directories']
        
        print(f"\n🔍 WEBSITE DIRECTORY ANALYSIS")
        print("=" * 50)
        
        for index, row in df_clean.iterrows():
            website = row['website']
            carehome_name = row['name']
            
            try:
                # Parse the URL
                parsed_url = urlparse(website)
                path = parsed_url.path.lower()
                
                # Check if path has multiple segments (indicating directories)
                path_segments = [seg for seg in path.split('/') if seg.strip()]
                
                # Check for "directory" keywords in the full website URL
                has_directory_keywords = any(keyword in website.lower() for keyword in directory_keywords)
                
                # Check if path has multiple segments (more than just domain)
                has_multiple_segments = len(path_segments) > 0
                
                # Check if it looks like a directory listing
                is_likely_directory = has_directory_keywords or (has_multiple_segments and len(path_segments) > 1)
                
                if is_likely_directory:
                    # Determine what type of site it is
                    site_type = []
                    if has_directory_keywords:
                        site_type.append("directory")
                    if has_multiple_segments and len(path_segments) > 1:
                        site_type.append("multi-segment")
                    
                    websites_with_directories.append({
                        'name': carehome_name,
                        'website': website,
                        'path': path,
                        'segments': path_segments,
                        'keywords_found': [kw for kw in directory_keywords if kw in website.lower()],
                        'site_type': ', '.join(site_type)
                    })
                else:
                    websites_without_directories.append({
                        'name': carehome_name,
                        'website': website,
                        'path': path
                    })
                    
            except Exception as e:
                print(f"❌ Error parsing website {website}: {e}")
                continue
        
        # Display results
        print(f"📊 WEBSITES WITH DIRECTORY INDICATORS: {len(websites_with_directories)}")
        print(f"📊 WEBSITES WITHOUT DIRECTORY INDICATORS: {len(websites_without_directories)}")
        
        if websites_with_directories:
            print(f"\n📋 WEBSITES WITH DIRECTORY INDICATORS:")
            for item in websites_with_directories:
                print(f"  • {item['name']}")
                print(f"    Website: {item['website']}")
                print(f"    Path: {item['path']}")
                print(f"    Site Type: {item['site_type']}")
                if item['keywords_found']:
                    print(f"    Directory keywords found: {', '.join(item['keywords_found'])}")
                print()
        
        return {
            'total_websites': len(df_clean),
            'websites_with_directory_keywords': len(websites_with_directories),
            'websites_without_directory_keywords': len(websites_without_directories),
            'directory_details': websites_with_directories,
            'clean_websites': websites_without_directories
        }
        
    except FileNotFoundError:
        print(f"❌ Error: {csv_file} not found!")
        return None
    except Exception as e:
        print(f"❌ Error checking websites with directories: {e}")
        return None

def compare_website_datasets(file1='carehomes_websites_api.csv', file2='100-carehomes-website.csv'):
    """
    Compare websites between two CSV files to analyze differences and similarities
    
    Args:
        file1 (str): Path to the first CSV file (API results)
        file2 (str): Path to the second CSV file (manual results)
        
    Returns:
        dict: Comparison analysis results
    """
    try:
        print(f"🔍 WEBSITE DATASET COMPARISON")
        print("=" * 60)
        print(f"📁 File 1 (API): {file1}")
        print(f"📁 File 2 (Manual): {file2}")
        print("=" * 60)
        
        # Load both datasets
        df1 = pd.read_csv(file1)
        df2 = pd.read_csv(file2)
        
        print(f"📊 File 1: {len(df1)} entries")
        print(f"📊 File 2: {len(df2)} entries")
        
        # Clean and prepare data for comparison
        def clean_website_data(df, source_name):
            # Create a clean dataframe with only relevant columns
            clean_df = df[['name', 'company_name', 'website']].copy()
            
            # Clean website URLs - remove None, empty strings, and 'nan'
            clean_df['website'] = clean_df['website'].replace(['', 'nan', 'NULL', None], '')
            clean_df = clean_df[clean_df['website'].str.strip() != '']
            
            # Extract base domain for better comparison
            def extract_domain(url):
                try:
                    parsed = urlparse(url)
                    # Remove www. prefix for comparison
                    netloc = parsed.netloc.lower()
                    if netloc.startswith('www.'):
                        netloc = netloc[4:]
                    return f"{parsed.scheme}://{netloc}"
                except:
                    return url.lower()
            
            clean_df['domain'] = clean_df['website'].apply(extract_domain)
            clean_df['source'] = source_name
            
            print(f"📊 {source_name}: {len(clean_df)} entries with valid websites")
            return clean_df
        
        df1_clean = clean_website_data(df1, "API Results")
        df2_clean = clean_website_data(df2, "Manual Results")
        
        # Find common care homes by name and company
        common_carehomes = []
        api_only = []
        manual_only = []
        
        # Create lookup dictionaries for faster comparison
        df1_lookup = {}
        df2_lookup = {}
        
        for _, row in df1_clean.iterrows():
            key = (row['name'].lower().strip(), row['company_name'].lower().strip())
            df1_lookup[key] = row
        
        for _, row in df2_clean.iterrows():
            key = (row['name'].lower().strip(), row['company_name'].lower().strip())
            df2_lookup[key] = row
        
        # Compare entries
        all_keys = set(df1_lookup.keys()) | set(df2_lookup.keys())
        
        for key in all_keys:
            name, company = key
            api_entry = df1_lookup.get(key)
            manual_entry = df2_lookup.get(key)
            
            if api_entry is not None and manual_entry is not None:
                common_carehomes.append({
                    'name': name,
                    'company': company,
                    'api_website': api_entry['website'],
                    'manual_website': manual_entry['website'],
                    'api_domain': api_entry['domain'],
                    'manual_domain': manual_entry['domain']
                })
            elif api_entry is not None:
                api_only.append({
                    'name': name,
                    'company': company,
                    'website': api_entry['website'],
                    'domain': api_entry['domain']
                })
            else:
                manual_only.append({
                    'name': name,
                    'company': company,
                    'website': manual_entry['website'],
                    'domain': manual_entry['domain']
                })
        
        # Analyze results
        print(f"\n📊 COMPARISON RESULTS")
        print("=" * 40)
        print(f"Total care homes in both datasets: {len(all_keys)}")
        print(f"Common care homes with websites: {len(common_carehomes)}")
        print(f"API found website, manual didn't: {len(api_only)}")
        print(f"Manual found website, API didn't: {len(manual_only)}")
        print(f"Neither found website: {len(all_keys) - len(common_carehomes) - len(api_only) - len(manual_only)}")
        
        # Analyze website matches for common care homes
        exact_matches = 0
        domain_matches = 0
        different_websites = 0
        api_only_websites = 0
        manual_only_websites = 0
        
        for entry in common_carehomes:
            api_has_website = entry['api_website'] != ''
            manual_has_website = entry['manual_website'] != ''
            
            if api_has_website and manual_has_website:
                # Normalize URLs for comparison (remove trailing slashes, normalize www)
                def normalize_url(url):
                    url = url.lower().rstrip('/')
                    if url.startswith('https://www.'):
                        url = url.replace('https://www.', 'https://')
                    elif url.startswith('http://www.'):
                        url = url.replace('http://www.', 'http://')
                    return url
                
                api_normalized = normalize_url(entry['api_website'])
                manual_normalized = normalize_url(entry['manual_website'])
                
                if api_normalized == manual_normalized:
                    exact_matches += 1
                elif entry['api_domain'] == entry['manual_domain']:
                    domain_matches += 1
                else:
                    different_websites += 1
            elif api_has_website:
                api_only_websites += 1
            elif manual_has_website:
                manual_only_websites += 1
        
        print(f"\n🌐 WEBSITE MATCH ANALYSIS (Common Care Homes)")
        print("=" * 50)
        print(f"Exact URL matches: {exact_matches}")
        print(f"Same domain, different URL: {domain_matches}")
        print(f"Completely different websites: {different_websites}")
        print(f"API found website, manual didn't: {api_only_websites}")
        print(f"Manual found website, API didn't: {manual_only_websites}")
        
        # Show examples of differences
        if different_websites > 0:
            print(f"\n🔍 EXAMPLES OF DIFFERENT WEBSITES:")
            print("-" * 40)
            count = 0
            for entry in common_carehomes:
                if (entry['api_website'] != '' and entry['manual_website'] != '' and 
                    entry['api_website'] != entry['manual_website'] and 
                    entry['api_domain'] != entry['manual_domain']):
                    print(f"Care Home: {entry['name']}")
                    print(f"  API: {entry['api_website']}")
                    print(f"  Manual: {entry['manual_website']}")
                    print()
                    count += 1
                    if count >= 5:  # Show only first 5 examples
                        break
        
        # Show examples of API-only websites
        if api_only_websites > 0:
            print(f"\n🔍 EXAMPLES OF API-ONLY WEBSITES:")
            print("-" * 40)
            count = 0
            for entry in common_carehomes:
                if entry['api_website'] != '' and entry['manual_website'] == '':
                    print(f"Care Home: {entry['name']}")
                    print(f"  API found: {entry['api_website']}")
                    print()
                    count += 1
                    if count >= 5:
                        break
        
        # Show examples of manual-only websites
        if manual_only_websites > 0:
            print(f"\n🔍 EXAMPLES OF MANUAL-ONLY WEBSITES:")
            print("-" * 40)
            count = 0
            for entry in common_carehomes:
                if entry['manual_website'] != '' and entry['api_website'] == '':
                    print(f"Care Home: {entry['name']}")
                    print(f"  Manual found: {entry['manual_website']}")
                    print()
                    count += 1
                    if count >= 5:
                        break
        
        # Summary statistics
        total_common = len(common_carehomes)
        if total_common > 0:
            print(f"\n📈 SUMMARY STATISTICS")
            print("=" * 30)
            print(f"Exact match rate: {(exact_matches/total_common)*100:.1f}%")
            print(f"Domain match rate: {((exact_matches + domain_matches)/total_common)*100:.1f}%")
            print(f"API success rate: {((exact_matches + domain_matches + api_only_websites)/total_common)*100:.1f}%")
            print(f"Manual success rate: {((exact_matches + domain_matches + manual_only_websites)/total_common)*100:.1f}%")
        
        return {
            'common_carehomes': len(common_carehomes),
            'api_only': len(api_only),
            'manual_only': len(manual_only),
            'exact_matches': exact_matches,
            'domain_matches': domain_matches,
            'different_websites': different_websites,
            'api_only_websites': api_only_websites,
            'manual_only_websites': manual_only_websites
        }
        
    except FileNotFoundError as e:
        print(f"❌ Error: One of the files not found! {e}")
        return None
    except Exception as e:
        print(f"❌ Error comparing datasets: {e}")
        return None

def analyze_carehomes_data(csv_file='carehomes_websites.csv'):
    """
    Comprehensive analysis of care homes data including all checks.
    
    Args:
        csv_file (str): Path to the CSV file containing care homes data
    """
    print("🏥 CARE HOMES DATA ANALYSIS")
    print("=" * 50)
    
    # Check if file exists
    try:
        df = pd.read_csv(csv_file)
        print(f"✅ File loaded successfully: {csv_file}")
        print(f"📊 Total care homes: {len(df)}")
        print(f"📋 Columns: {', '.join(df.columns.tolist())}")
    except FileNotFoundError:
        print(f"❌ Error: {csv_file} not found!")
        return
    
    # Analyze duplicate websites
    print("\n" + "=" * 50)
    duplicate_analysis = analyze_duplicate_websites(csv_file)
    
    # Check company name consistency
    print("\n" + "=" * 50)
    consistency_analysis = check_company_name_consistency(csv_file)
    
    # Check websites with directories
    print("\n" + "=" * 50)
    directory_analysis = check_websites_with_directories(csv_file)
    
    # Show summary
    print("\n" + "=" * 50)
    print("📋 SUMMARY")
    print("=" * 50)
    
    if duplicate_analysis:
        print(f"• Total care homes: {duplicate_analysis['total_carehomes']}")
        print(f"• Care homes with websites: {duplicate_analysis['carehomes_with_websites']}")
        print(f"• Unique websites: {duplicate_analysis['unique_websites']}")
        print(f"• Duplicate websites: {duplicate_analysis['duplicate_websites']}")
    
    if consistency_analysis:
        print(f"• Consistent duplicate groups: {len(consistency_analysis['consistent_groups'])}")
        print(f"• Inconsistent duplicate groups: {len(consistency_analysis['inconsistent_groups'])}")
    
    if directory_analysis:
        print(f"• Websites with directory indicators: {directory_analysis['websites_with_directory_keywords']}")
        print(f"• Websites without directory indicators: {directory_analysis['websites_without_directory_keywords']}")

def main():
    """Main function to run the analysis"""
    print("🔧 Care Homes Data Analysis Tools")
    print("=" * 40)
    print("1. Analyze duplicate websites")
    print("2. Check company name consistency")
    print("3. Remove care homes without websites")
    print("4. Check websites with directories")
    print("5. Run comprehensive analysis")
    print("6. Compare website datasets")
    print("7. Exit")
    
    while True:
        try:
            choice = input("\nSelect an option (1-7): ").strip()
            
            if choice == "1":
                analyze_duplicate_websites()
                break
            elif choice == "2":
                check_company_name_consistency()
                break
            elif choice == "3":
                csv_file = input("Enter CSV file path (default: carehomes_websites.csv): ").strip()
                if not csv_file:
                    csv_file = 'carehomes_websites.csv'
                remove_carehomes_without_websites(csv_file)
                break
            elif choice == "4":
                csv_file = input("Enter CSV file path (default: carehomes_websites.csv): ").strip()
                if not csv_file:
                    csv_file = 'carehomes_websites.csv'
                check_websites_with_directories(csv_file)
                break
            elif choice == "5":
                csv_file = input("Enter CSV file path (default: carehomes_websites.csv): ").strip()
                if not csv_file:
                    csv_file = 'carehomes_websites.csv'
                analyze_carehomes_data(csv_file)
                break
            elif choice == "6":
                file1 = input("Enter API results file (default: carehomes_websites_api.csv): ").strip()
                if not file1:
                    file1 = 'carehomes_websites_api.csv'
                file2 = input("Enter manual results file (default: 100-carehomes-website.csv): ").strip()
                if not file2:
                    file2 = '100-carehomes-website.csv'
                compare_website_datasets(file1, file2)
                break
            elif choice == "7":
                print("👋 Goodbye!")
                break
            else:
                print("❌ Please enter a valid option (1-7)")
                
        except KeyboardInterrupt:
            print("\n👋 Goodbye!")
            break
        except Exception as e:
            print(f"❌ Error: {e}")

if __name__ == "__main__":
    main() 