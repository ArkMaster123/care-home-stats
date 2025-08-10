#!/usr/bin/env python3
"""
Master Care Home Enrichment Pipeline
====================================

This script combines all enrichment functionality into one comprehensive pipeline:
1. Website Discovery (Google CSE API)
2. Leadership Data Extraction (Firecrawl + OpenAI)
3. LinkedIn Profile Discovery (Google CSE API)
4. Database Integration

Usage:
    python master_enrichment_pipeline.py <input_csv> [--max-entries N] [--stages website,leadership,linkedin]
"""

import asyncio
import os
import sys
import argparse
import pandas as pd
import json
import time
import random
from typing import Optional, Dict, List, Tuple
from urllib.parse import urlparse
from dotenv import load_dotenv
import openai
import psycopg2
from psycopg2.extras import RealDictCursor
import requests
from datetime import datetime, timedelta
from firecrawl import AsyncFirecrawlApp

# Load environment variables
load_dotenv()

# Configure OpenAI
openai.api_key = os.getenv('OPENAI_API_KEY')

# Configure Google CSE
GOOGLE_API_KEY = os.getenv('GOOGLE_SEARCH_API_KEY')
GOOGLE_CSE_ID = os.getenv('GOOGLE_SEARCH_ENGINE_ID')

# Configure Firecrawl
FIRECRAWL_API_KEY = os.getenv('FIRECRAWL_API_KEY', 'fc-6d9301e0ab1b46b8a58f146d587a644f')

# Database connection
DATABASE_URL = os.getenv('DATABASE_URL')

class EnrichmentPipeline:
    def __init__(self, input_csv: str, max_entries: int = None):
        self.input_csv = input_csv
        self.max_entries = max_entries
        self.results = {
            'website_discovery': {'processed': 0, 'found': 0, 'failed': 0},
            'leadership_extraction': {'processed': 0, 'found': 0, 'failed': 0},
            'linkedin_discovery': {'processed': 0, 'found': 0, 'failed': 0}
        }
        self.output_data = []
        
    def load_data(self) -> pd.DataFrame:
        """Load and prepare the input CSV data"""
        print(f"📊 Loading data from {self.input_csv}")
        df = pd.read_csv(self.input_csv)
        
        if self.max_entries:
            df = df.head(self.max_entries)
            print(f"📊 Limited to {self.max_entries} entries")
        
        print(f"📊 Loaded {len(df)} care homes")
        return df
    
    def search_website_google_cse(self, care_home_name: str, company_name: str, local_authority: str = None) -> Optional[str]:
        """Search for care home website using Google Custom Search API"""
        try:
            # Try multiple search strategies
            search_queries = [
                # Strategy 1: Exact care home name + company
                f'"{care_home_name}" "{company_name}" official website',
                # Strategy 2: Care home name only
                f'"{care_home_name}" official website',
                # Strategy 3: Company name + care home
                f'"{company_name}" "{care_home_name}" website',
                # Strategy 4: Simplified care home name
                f'"{care_home_name.split()[0]} {care_home_name.split()[-1]}" "{company_name}"',
                # Strategy 5: Just company name + care
                f'"{company_name}" care home website'
            ]
            
            for i, query in enumerate(search_queries, 1):
                print(f"🔍 Strategy {i}: {query}")
                
                # Make API request
                url = "https://www.googleapis.com/customsearch/v1"
                params = {
                    'key': GOOGLE_API_KEY,
                    'cx': GOOGLE_CSE_ID,
                    'q': query,
                    'num': 5
                }
                
                response = requests.get(url, params=params)
                response.raise_for_status()
                
                data = response.json()
                items = data.get('items', [])
                
                if items:
                    print(f"✅ Found {len(items)} results with strategy {i}")
                    # Use OpenAI to select the best result
                    result = self.analyze_search_results_with_openai(items, care_home_name, company_name)
                    if result:
                        return result
                else:
                    print(f"❌ No results with strategy {i}")
            
            return None
            
        except Exception as e:
            print(f"❌ Error searching for website: {e}")
            return None
    
    def analyze_search_results_with_openai(self, search_results: List[Dict], care_home_name: str, company_name: str) -> Optional[str]:
        """Use OpenAI to analyze search results and find the best website"""
        try:
            # Prepare search results for OpenAI
            results_text = []
            for i, result in enumerate(search_results, 1):
                title = result.get('title', '')
                url = result.get('link', '')
                snippet = result.get('snippet', '')
                results_text.append(f"{i}. Title: {title}\n   URL: {url}\n   Description: {snippet}\n")
            
            # Create prompt for OpenAI
            prompt = f"""
You are analyzing search results to find the official website of a UK care home.

Care Home Name: {care_home_name}
Company/Owner: {company_name}

Search Results:
{chr(10).join(results_text)}

Instructions:
1. Analyze each result to determine if it could be the official website of this specific care home
2. Look for:
   - Exact or close matches to the care home name (this is the most important factor)
   - Company websites that mention the specific care home
   - UK care home websites (.co.uk domains preferred)
   - Official company websites that list this care home
   - Avoid directory sites, review sites, government pages, or social media
3. If you find a likely official website, return ONLY the URL
4. If none of the results appear to be the official website, return "NONE"

Important: The care home name is more important than the company name. Companies can change ownership, but the care home name usually stays the same. If you find a website that clearly mentions this specific care home, it's likely the official site regardless of the company name.

Respond with either:
- The URL of the most likely official website
- "NONE" if no suitable website found

Be reasonable - if a website clearly mentions this specific care home, it's likely the official site.
"""
            
            response = openai.ChatCompletion.create(
                model="gpt-4o-mini",
                messages=[{"role": "user", "content": prompt}],
                max_tokens=100,
                temperature=0.1
            )
            
            result = response.choices[0].message.content.strip()
            
            if result.upper() == "NONE":
                return None
            elif result.startswith(('http://', 'https://')):
                # Extract base URL
                parsed_url = urlparse(result)
                base_url = f"{parsed_url.scheme}://{parsed_url.netloc}"
                return base_url
            else:
                return None
                
        except Exception as e:
            print(f"❌ Error analyzing search results: {e}")
            return None
    
    async def scrape_leadership_data(self, website_url: str, care_home_name: str) -> List[Dict]:
        """Scrape leadership data from care home website using Firecrawl"""
        try:
            print(f"🔍 Scraping leadership data from: {website_url}")
            
            app = AsyncFirecrawlApp(api_key=FIRECRAWL_API_KEY)
            
            # First, map the website to find relevant pages
            map_response = await app.map_url(
                url=website_url,
                include_subdomains=True
            )
            
            # Look for team/about pages
            team_keywords = ['team', 'about', 'staff', 'management', 'leadership', 'contact']
            relevant_urls = []
            
            for link in map_response.links:
                link_lower = link.lower()
                if any(keyword in link_lower for keyword in team_keywords):
                    relevant_urls.append(link)
            
            if not relevant_urls:
                # If no team pages found, scrape the main page
                relevant_urls = [website_url]
            
            # Scrape content from relevant pages
            all_content = ""
            for url in relevant_urls[:3]:  # Limit to 3 pages
                try:
                    scrape_response = await app.scrape_url(
                        url=url,
                        formats=['markdown'],
                        only_main_content=True,
                        parse_pdf=True
                    )
                    all_content += f"\n\n--- Content from {url} ---\n\n"
                    all_content += scrape_response.markdown
                except Exception as e:
                    print(f"❌ Error scraping {url}: {e}")
                    continue
            
            # Use OpenAI to extract leadership information
            return self.extract_leadership_with_openai(all_content, care_home_name, website_url)
            
        except Exception as e:
            print(f"❌ Error scraping leadership data: {e}")
            return []
    
    def extract_leadership_with_openai(self, content: str, care_home_name: str, website_url: str) -> List[Dict]:
        """Use OpenAI to extract leadership information from scraped content"""
        try:
            prompt = f"""
I have scraped content from a care home website called "{care_home_name}". 
This content was scraped from: {website_url}

Please analyze this content and extract information ONLY about people in leadership or management roles:

Content:
{content[:4000]}  # Limit content length

Extract the following information for each person:
1. Full name
2. Job title/role
3. Email address (if available)
4. Phone number (if available)

Return the results as a JSON array with this structure:
[
    {{
        "name": "Full Name",
        "title": "Job Title",
        "email": "email@domain.com",
        "phone": "phone number"
    }}
]

If no leadership information is found, return an empty array [].
Only include people who appear to be in management or leadership positions.
"""
            
            response = openai.ChatCompletion.create(
                model="gpt-4o-mini",
                messages=[{"role": "user", "content": prompt}],
                max_tokens=1000,
                temperature=0.1
            )
            
            result = response.choices[0].message.content.strip()
            
            # Try to parse JSON
            try:
                # Clean up the result - remove markdown formatting
                clean_result = result
                if '```json' in clean_result:
                    json_start = clean_result.find('```json') + 7
                    json_end = clean_result.find('```', json_start)
                    if json_end != -1:
                        clean_result = clean_result[json_start:json_end].strip()
                elif '```' in clean_result:
                    json_start = clean_result.find('```') + 3
                    json_end = clean_result.find('```', json_start)
                    if json_end != -1:
                        clean_result = clean_result[json_start:json_end].strip()
                
                leadership_data = json.loads(clean_result)
                if isinstance(leadership_data, list):
                    return leadership_data
                else:
                    return []
            except json.JSONDecodeError as e:
                print(f"❌ Error parsing leadership data JSON: {e}")
                print(f"📄 Raw result: {result[:200]}...")
                return []
                
        except Exception as e:
            print(f"❌ Error extracting leadership data: {e}")
            return []
    
    def search_linkedin_profiles(self, person_name: str, care_home_name: str, company_name: str) -> Optional[str]:
        """Search for LinkedIn profiles using Google CSE API"""
        try:
            # Build search query
            query = f'"{person_name}" "{care_home_name}" "{company_name}" site:linkedin.com/in/'
            
            # Make API request
            url = "https://www.googleapis.com/customsearch/v1"
            params = {
                'key': GOOGLE_API_KEY,
                'cx': GOOGLE_CSE_ID,
                'q': query,
                'num': 3
            }
            
            response = requests.get(url, params=params)
            response.raise_for_status()
            
            data = response.json()
            items = data.get('items', [])
            
            if not items:
                return None
            
            # Use OpenAI to verify the best LinkedIn profile
            return self.verify_linkedin_profile_with_openai(person_name, company_name, items)
            
        except Exception as e:
            print(f"❌ Error searching for LinkedIn profile: {e}")
            return None
    
    def verify_linkedin_profile_with_openai(self, person_name: str, company_name: str, search_results: List[Dict]) -> Optional[str]:
        """Use OpenAI to verify and select the best LinkedIn profile"""
        try:
            # Prepare search results for OpenAI
            results_text = []
            for i, result in enumerate(search_results, 1):
                title = result.get('title', '')
                url = result.get('link', '')
                snippet = result.get('snippet', '')
                results_text.append(f"{i}. Title: {title}\n   URL: {url}\n   Description: {snippet}\n")
            
            prompt = f"""
I'm looking for the LinkedIn profile of {person_name} who works at {company_name}.

Search Results:
{chr(10).join(results_text)}

Instructions:
1. Analyze each LinkedIn profile result
2. Look for:
   - Name matches (exact or close match to {person_name})
   - Company matches (mentions {company_name} or related company)
   - Current position that matches the person's role
3. If you find a likely match, return ONLY the LinkedIn URL
4. If none of the results appear to be the correct person, return "NONE"

Respond with either:
- The LinkedIn URL of the most likely match
- "NONE" if no suitable match found

Be strict - only return a URL if you're confident it's the right person.
"""
            
            response = openai.ChatCompletion.create(
                model="gpt-4o-mini",
                messages=[{"role": "user", "content": prompt}],
                max_tokens=100,
                temperature=0.1
            )
            
            result = response.choices[0].message.content.strip()
            
            if result.upper() == "NONE":
                return None
            elif 'linkedin.com/in/' in result:
                return result
            else:
                return None
                
        except Exception as e:
            print(f"❌ Error verifying LinkedIn profile: {e}")
            return None
    
    def update_database(self, care_home_id: str, website: str = None, leadership_data: List[Dict] = None):
        """Database updates disabled - this function is kept for compatibility but does nothing"""
        print(f"⚠️ Database updates disabled - data only saved to CSV")
        return
    
    def generate_report(self) -> Dict:
        """Generate a comprehensive report of the enrichment process"""
        total_processed = len(self.output_data)
        
        report = {
            'timestamp': datetime.now().isoformat(),
            'input_file': self.input_csv,
            'total_processed': total_processed,
            'stages': {}
        }
        
        for stage, stats in self.results.items():
            processed = stats['processed']
            found = stats['found']
            failed = stats['failed']
            
            success_rate = (found / processed * 100) if processed > 0 else 0
            
            report['stages'][stage] = {
                'processed': processed,
                'found': found,
                'failed': failed,
                'success_rate': round(success_rate, 2)
            }
        
        return report
    
    async def run_website_discovery(self, df: pd.DataFrame) -> pd.DataFrame:
        """Stage 1: Website Discovery"""
        print("\n🌐 STAGE 1: WEBSITE DISCOVERY")
        print("=" * 50)
        
        results = []
        
        for idx, row in df.iterrows():
            if pd.isna(row.get('website')) or row.get('website') == '':
                print(f"\n🔍 Processing {idx + 1}/{len(df)}: {row['name']}")
                
                website = self.search_website_google_cse(
                    row['name'], 
                    row.get('company_name', ''), 
                    row.get('local_authority', '')
                )
                
                if website:
                    print(f"✅ Found website: {website}")
                    self.results['website_discovery']['found'] += 1
                else:
                    print(f"❌ No website found")
                    self.results['website_discovery']['failed'] += 1
                
                # Update the row with the found website
                row['website'] = website
                self.results['website_discovery']['processed'] += 1
                
                # Add delay to respect API limits
                time.sleep(1)
            
            results.append(row)
        
        return pd.DataFrame(results)
    
    async def run_leadership_extraction(self, df: pd.DataFrame) -> pd.DataFrame:
        """Stage 2: Leadership Data Extraction"""
        print("\n👥 STAGE 2: LEADERSHIP DATA EXTRACTION")
        print("=" * 50)
        
        results = []
        
        for idx, row in df.iterrows():
            website = row.get('website')
            if website and not pd.isna(website) and website != '':
                print(f"\n🔍 Processing {idx + 1}/{len(df)}: {row['name']}")
                
                leadership_data = await self.scrape_leadership_data(website, row['name'])
                
                if leadership_data:
                    print(f"✅ Found {len(leadership_data)} leadership contacts")
                    self.results['leadership_extraction']['found'] += 1
                    
                    # Add LinkedIn profiles
                    for person in leadership_data:
                        if person.get('name'):
                            linkedin_url = self.search_linkedin_profiles(
                                person['name'], 
                                row['name'], 
                                row.get('company_name', '')
                            )
                            if linkedin_url:
                                person['linkedin_url'] = linkedin_url
                                self.results['linkedin_discovery']['found'] += 1
                            else:
                                self.results['linkedin_discovery']['failed'] += 1
                    
                    # Store leadership data in the row
                    row['leadership_data'] = json.dumps(leadership_data)
                else:
                    print(f"❌ No leadership data found")
                    self.results['leadership_extraction']['failed'] += 1
                
                self.results['leadership_extraction']['processed'] += 1
                self.results['linkedin_discovery']['processed'] += len(leadership_data) if leadership_data else 0
                
                # Add delay to respect API limits
                time.sleep(2)
            
            results.append(row)
        
        return pd.DataFrame(results)
    
    async def run_database_integration(self, df: pd.DataFrame):
        """Stage 3: Database Integration - SKIPPED"""
        print("\n💾 STAGE 3: DATABASE INTEGRATION - SKIPPED")
        print("=" * 50)
        print("📊 Database integration disabled - only CSV output will be generated")
        print("💾 Final enriched data will be saved to CSV file only")
        
        # No database updates - just return the dataframe
        return df
    
    async def run_pipeline(self, stages: List[str] = None):
        """Run the complete enrichment pipeline"""
        if stages is None:
            stages = ['website', 'leadership', 'database']
        
        print(f"🚀 Starting Care Home Enrichment Pipeline")
        print(f"📊 Input file: {self.input_csv}")
        print(f"🎯 Stages: {', '.join(stages)}")
        print("=" * 60)
        
        # Load data
        df = self.load_data()
        
        # Stage 1: Website Discovery
        if 'website' in stages:
            df = await self.run_website_discovery(df)
        
        # Stage 2: Leadership Extraction
        if 'leadership' in stages:
            df = await self.run_leadership_extraction(df)
        
        # Stage 3: Database Integration (disabled)
        if 'database' in stages:
            df = await self.run_database_integration(df)
        
        # Save results
        output_file = self.input_csv.replace('.csv', '_completed.csv')
        df.to_csv(output_file, index=False)
        print(f"\n💾 Saved completed data to: {output_file}")
        print(f"📊 Total care homes processed: {len(df)}")
        print(f"📊 Care homes with websites found: {len(df[df['website'].notna() & (df['website'] != '')])}")
        # Check if leadership_data column exists
        if 'leadership_data' in df.columns:
            print(f"📊 Care homes with leadership data: {len(df[df['leadership_data'].notna() & (df['leadership_data'] != '')])}")
        else:
            print("📊 Care homes with leadership data: 0 (column not created yet)")
        
        # Generate and save report
        report = self.generate_report()
        report_file = self.input_csv.replace('.csv', '_enrichment_report.json')
        
        with open(report_file, 'w') as f:
            json.dump(report, f, indent=2)
        
        print(f"📊 Saved enrichment report to: {report_file}")
        
        # Print summary
        self.print_summary(report)
    
    def print_summary(self, report: Dict):
        """Print a summary of the enrichment results"""
        print("\n" + "=" * 60)
        print("📊 ENRICHMENT PIPELINE SUMMARY")
        print("=" * 60)
        
        print(f"📁 Input file: {report['input_file']}")
        print(f"📊 Total processed: {report['total_processed']}")
        print(f"⏰ Completed at: {report['timestamp']}")
        
        print("\n📈 Stage Results:")
        for stage, stats in report['stages'].items():
            stage_name = stage.replace('_', ' ').title()
            print(f"  {stage_name}:")
            print(f"    Processed: {stats['processed']}")
            print(f"    Found: {stats['found']}")
            print(f"    Failed: {stats['failed']}")
            print(f"    Success Rate: {stats['success_rate']}%")
        
        print("\n✅ Pipeline completed successfully!")

def main():
    parser = argparse.ArgumentParser(description='Care Home Enrichment Pipeline')
    parser.add_argument('input_csv', help='Input CSV file with care homes')
    parser.add_argument('--max-entries', type=int, help='Maximum number of entries to process')
    parser.add_argument('--stages', default='website,leadership,database', 
                       help='Comma-separated list of stages to run (website,leadership,linkedin,database)')
    
    args = parser.parse_args()
    
    # Parse stages
    stages = [stage.strip() for stage in args.stages.split(',')]
    
    # Create and run pipeline
    pipeline = EnrichmentPipeline(args.input_csv, args.max_entries)
    
    # Run the pipeline
    asyncio.run(pipeline.run_pipeline(stages))

if __name__ == "__main__":
    main() 