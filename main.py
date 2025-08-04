import asyncio
import os
import requests
import json
from typing import Optional, Dict, List
import pandas as pd
from urllib.parse import urlparse
from dotenv import load_dotenv
import google.generativeai as genai
import openai
import psycopg2
from psycopg2.extras import RealDictCursor
import random
import time

# Load environment variables from .env file
load_dotenv()

# Configure Gemini AI
genai.configure(api_key=os.getenv('GEMINI_API_KEY'))
model = genai.GenerativeModel('gemini-2.5-pro')

# Configure OpenAI
openai.api_key = os.getenv('OPENAI_API_KEY')


def analyze_search_results_with_gemini(search_results: List[Dict], care_home_name: str, company_name: str) -> Optional[str]:
    """
    Use Gemini AI to analyze search results and find the most likely official website
    
    Args:
        search_results: List of search result dictionaries
        care_home_name: Name of the care home
        company_name: Company name that owns the care home
    
    Returns:
        Best website URL or None if no suitable match found
    """
    
    if not search_results:
        return None
    
    # Prepare search results for Gemini
    results_text = []
    for i, result in enumerate(search_results, 1):
        title = result.get('title', '')
        url = result.get('link', '')
        snippet = result.get('snippet', '')
        results_text.append(f"{i}. Title: {title}\n   URL: {url}\n   Description: {snippet}\n")
    
    # Create prompt for Gemini
    prompt = f"""
You are analyzing search results to find the official website of a UK care home.

Care Home Name: {care_home_name}
Company/Owner: {company_name}

Search Results:
{chr(10).join(results_text)}

Instructions:
1. Analyze each result to determine if it could be the official website of this specific care home
2. Look for:
   - Exact or close matches to the care home name or company name
   - UK care home websites (.co.uk domains preferred)
   - Official company websites
   - Avoid directory sites, review sites, or government pages
3. If you find a likely official website, return ONLY the URL
4. If none of the results appear to be the official website, return "NONE"

Respond with either:
- The URL of the most likely official website
- "NONE" if no suitable website found

Be strict - only return a URL if you're confident it's the official website of this specific care home.
"""
    
    try:
        print(f"🤖 Analyzing results with Gemini AI...")
        
        response = model.generate_content(prompt)
        result = response.text.strip()
        
        print(f"🤖 Gemini response: {result}")
        
        # Check if result is a valid URL
        if result.upper() == "NONE":
            print(f"❌ Gemini determined no suitable website found")
            return None
        elif result.startswith(('http://', 'https://')):
            # Extract base URL
            parsed_url = urlparse(result)
            base_url = f"{parsed_url.scheme}://{parsed_url.netloc}"
            print(f"✅ Gemini selected: {base_url}")
            return base_url
        else:
            print(f"❌ Invalid response from Gemini: {result}")
            return None
            
    except Exception as e:
        print(f"❌ Error calling Gemini API: {e}")
        return None

def analyze_search_results_with_openai(search_results: List[Dict], care_home_name: str, company_name: str) -> Optional[str]:
    """
    Use OpenAI to analyze search results and find the most likely official website
    
    Args:
        search_results: List of search result dictionaries
        care_home_name: Name of the care home
        company_name: Company name that owns the care home
    
    Returns:
        Best website URL or None if no suitable match found
    """
    
    if not search_results:
        return None
    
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
   - Exact or close matches to the care home name or company name
   - UK care home websites (.co.uk domains preferred)
   - Official company websites
   - Avoid directory sites, review sites, or government pages
3. If you find a likely official website, return ONLY the URL
4. If none of the results appear to be the official website, return "NONE"

Respond with either:
- The URL of the most likely official website
- "NONE" if no suitable website found

Be strict - only return a URL if you're confident it's the official website of this specific care home.
"""
    
    try:
        print(f"🤖 Analyzing results with OpenAI...")
        
        response = openai.ChatCompletion.create(
            model="gpt-4.1",
            messages=[
                {"role": "system", "content": "You are an expert at analyzing search results to find official websites of UK care homes."},
                {"role": "user", "content": prompt}
            ],
            max_tokens=100,
            temperature=0.1
        )
        
        result = response.choices[0].message.content.strip()
        
        print(f"🤖 OpenAI response: {result}")
        
        # Check if result is a valid URL
        if result.upper() == "NONE":
            print(f"❌ OpenAI determined no suitable website found")
            return None
        elif result.startswith(('http://', 'https://')):
            # Extract base URL
            parsed_url = urlparse(result)
            base_url = f"{parsed_url.scheme}://{parsed_url.netloc}"
            print(f"✅ OpenAI selected: {base_url}")
            return base_url
        else:
            print(f"❌ Invalid response from OpenAI: {result}")
            return None
            
    except Exception as e:
        print(f"❌ Error calling OpenAI API: {e}")
        return None

def verify_linkedin_profile_with_openai(person_name: str, company_name: str, job_title: str, linkedin_url: str, search_title: str, search_snippet: str) -> bool:
    """
    Use OpenAI to verify if a LinkedIn profile belongs to the correct person
    
    Args:
        person_name: Name of the person we're searching for
        company_name: Company name where the person works
        job_title: Job title of the person
        linkedin_url: LinkedIn profile URL found
        search_title: Title from search result
        search_snippet: Snippet from search result
    
    Returns:
        True if the profile is likely the correct person, False otherwise
    """
    
    try:
        # Initialize OpenAI client
        openai_api_key = os.getenv('OPENAI_API_KEY')
        if not openai_api_key:
            print("❌ OPENAI_API_KEY environment variable not set")
            return False
        
        openai.api_key = openai_api_key
        
        # Create prompt for verification
        prompt = f"""
        I need to verify if a LinkedIn profile belongs to the correct person.
        
        PERSON WE'RE LOOKING FOR:
        - Name: {person_name}
        - Job Title: {job_title} (or someone working at a care home)
        
        LINKEDIN PROFILE FOUND:
        - URL: {linkedin_url}
        - Search Result Title: {search_title}
        - Search Result Snippet: {search_snippet}
        
        Please analyze if this LinkedIn profile likely belongs to the person we're searching for.
        
        CONSIDER:
        1. Name similarity (exact match, partial match, initials, etc.)
        2. Company/employer match
        3. Job title relevance
        4. Location/industry consistency
        5. Professional background alignment
        
        Respond with ONLY a JSON object:
        {{
            "is_correct_person": true/false,
            "confidence": "high/medium/low",
            "reasoning": "brief explanation of why this is or isn't the right person"
        }}
        
        Be strict - only return true if you're confident this is the correct person.
        """
        
        # Call OpenAI API
        response = openai.ChatCompletion.create(
            model="gpt-4.1",
            messages=[
                {"role": "system", "content": "You are an expert at verifying LinkedIn profile matches. Be strict and only confirm matches you're confident about."},
                {"role": "user", "content": prompt}
            ],
            max_tokens=200,
            temperature=0.1
        )
        
        response_text = response.choices[0].message.content
        
        # Parse the response
        try:
            if '{' in response_text and '}' in response_text:
                start = response_text.find('{')
                end = response_text.rfind('}') + 1
                json_str = response_text[start:end]
                result = json.loads(json_str)
                
                is_correct = result.get('is_correct_person', False)
                confidence = result.get('confidence', 'low')
                reasoning = result.get('reasoning', 'No reasoning provided')
                
                print(f"🤖 OpenAI verification: {confidence} confidence - {reasoning}")
                
                return is_correct
            else:
                print("❌ Invalid JSON response from OpenAI verification")
                return False
                
        except json.JSONDecodeError as e:
            print(f"❌ Failed to parse OpenAI verification response: {e}")
            return False
            
    except Exception as e:
        print(f"❌ Error during LinkedIn verification: {e}")
        return False

def choose_best_linkedin_profile_with_openai(person_name: str, company_name: str, job_title: str, website: str, linkedin_profiles: list) -> Optional[str]:
    """
    Use OpenAI to choose the best LinkedIn profile from a list of candidates
    
    Args:
        person_name: Name of the person we're searching for
        company_name: Company name where the person works
        job_title: Job title of the person
        linkedin_profiles: List of dictionaries with 'url', 'title', 'snippet' keys
    
    Returns:
        Best LinkedIn profile URL if found, None otherwise
    """
    
    try:
        # Initialize OpenAI client
        openai_api_key = os.getenv('OPENAI_API_KEY')
        if not openai_api_key:
            print("❌ OPENAI_API_KEY environment variable not set")
            return None
        
        openai.api_key = openai_api_key
        
        # Create a list of profiles for the prompt
        profiles_text = ""
        for i, profile in enumerate(linkedin_profiles, 1):
            profiles_text += f"""
Profile {i}:
- URL: {profile['url']}
- Title: {profile['title']}
- Snippet: {profile['snippet']}
"""
        
        # Create prompt for OpenAI
        prompt = f"""
        I need to find the best LinkedIn profile match for a person from a list of candidates.
        
        PERSON WE'RE LOOKING FOR:
        - Name: {person_name}
        - Job Title: {job_title} (or similar but working at a care home)
        - Company: {company_name} or {website} (could be a care home or its care home group)
        
        LINKEDIN PROFILES FOUND:
        {profiles_text}
        
        Please analyze all profiles and choose the one that best matches the person we're looking for.
        
        CONSIDER:
        1. Name similarity (exact match, partial match, initials, etc.)
        2. Company/employer match
        3. Job title relevance
        4. Location/industry consistency (care home, healthcare, etc.)
        5. Professional background alignment
        6. Some profiles may be really out of date, so even if they have a background in care home, that might be the correct url
        
        Respond with ONLY a JSON object:
        {{
            "best_match_url": "url_of_best_match_or_null",
            "confidence": "high/medium/low",
            "reasoning": "brief explanation of why this is the best match"
        }}
        
        IMPORTANT:
        - Only return a URL if you're confident it's the correct person
        - If none of the profiles match well, return null
        - Be strict - better to return null than a wrong match
        """
        
        # Call OpenAI API
        response = openai.ChatCompletion.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": "You are an expert at matching LinkedIn profiles to people. Be strict and only confirm matches you're confident about."},
                {"role": "user", "content": prompt}
            ],
            max_tokens=None,
            temperature=0.1
        )
        
        response_text = response.choices[0].message.content
        
        # Parse the response
        try:
            if '{' in response_text and '}' in response_text:
                start = response_text.find('{')
                end = response_text.rfind('}') + 1
                json_str = response_text[start:end]
                result = json.loads(json_str)
                
                best_match_url = result.get('best_match_url')
                confidence = result.get('confidence', 'low')
                reasoning = result.get('reasoning', 'No reasoning provided')
                
                print(f"🤖 OpenAI analysis: {confidence} confidence - {reasoning}")
                
                return best_match_url if best_match_url and best_match_url != 'null' else None
            else:
                print("❌ Invalid JSON response from OpenAI profile selection")
                return None
                
        except json.JSONDecodeError as e:
            print(f"❌ Failed to parse OpenAI profile selection response: {e}")
            return None
            
    except Exception as e:
        print(f"❌ Error during LinkedIn profile selection: {e}")
        return None

def search_linkedin_profile(person_name: str, company_name: str = None, title: str = None, website: str = None) -> Optional[str]:
    """
    Search for a person's LinkedIn profile using Google Search API
    
    Args:
        person_name: Name of the person to search for
        company_name: Company name (optional, for better search results)
        title: Job title (optional, for better search results)
    
    Returns:
        LinkedIn profile URL if found, None otherwise
    """
    
    # Get API key from environment
    api_key = os.getenv('GOOGLE_SEARCH_API_KEY')
    if not api_key:
        print("❌ GOOGLE_SEARCH_API_KEY environment variable not set")
        return None
    
    # Custom Search Engine ID
    search_engine_id = os.getenv('GOOGLE_SEARCH_ENGINE_ID')
    if not search_engine_id:
        print("❌ GOOGLE_SEARCH_ENGINE_ID environment variable not set")
        return None

    
        # Build search queries for LinkedIn
    search_queries = []
    
    # Query 1: Simple name + LinkedIn
    search_queries.append(f'{person_name} working at a care home LinkedIn profile')
    
    # Query 2: Name + Company + LinkedIn
    if company_name:
        search_queries.append(f'{person_name} {company_name} LinkedIn profile')
    
    # Query 3: Name + Title + LinkedIn
    if title:
        search_queries.append(f'{person_name} {title} LinkedIn profile')
    
    # Google Custom Search API endpoint
    api_url = "https://www.googleapis.com/customsearch/v1"
    
    params = {
        'key': api_key,
        'cx': search_engine_id,
        'num': 10,
    }
    
    # Store all LinkedIn profiles found across all queries
    linkedin_profiles = []
    
    for i, query in enumerate(search_queries, 1):
        print(f"🔍 LinkedIn search attempt {i}/{len(search_queries)}: {query}")
        
        params['q'] = query
        
        try:
            try:
                response = requests.get(api_url, params=params, timeout=30)
                if 'application/json' not in response.headers.get('Content-Type', ''):
                    print(f"⚠️ Unexpected content type: {response.headers.get('Content-Type')}")
                    print(response.text[:500])  # Optional, just for debugging
                    continue

            except requests.exceptions.SSLError as e:
                print(f"❌ SSL Error for query {i}: {e}")
                print(f"⚠️  Skipping query {i} due to SSL issues...")
                continue
            except requests.exceptions.ConnectionError as e:
                print(f"❌ Connection Error for query {i}: {e}")
                print(f"⚠️  Skipping query {i} due to connection issues...")
                continue
            except requests.exceptions.Timeout as e:
                print(f"❌ Timeout Error for query {i}: {e}")
                print(f"⚠️  Skipping query {i} due to timeout...")
                continue
            
            # Debug: Print response status and content
            print(f"🔍 Query {i} response status: {response.status_code}")
            
            if response.status_code != 200:
                print(f"❌ API returned status {response.status_code}")
                print(f"❌ Response content: {response.text[:200]}...")
                
            
            # Check if response is empty
            if not response.text.strip():
                print(f"❌ Empty response from API for query {i}")
                continue
            
            try:
                data = response.json()
            except json.JSONDecodeError as e:
                print(f"❌ Invalid JSON response for query {i}: {e}")
                print(f"❌ Raw response: {response.text[:500]}...")
                continue
            
            if 'items' not in data or not data['items']:
                print(f"❌ No results for query {i}")
                continue
            
            print(f"✅ Found {len(data['items'])} results for query {i}")
            
            # Look for LinkedIn URLs in the results
            for item in data['items']:
                url = item.get('link', '')
                title = item.get('title', '')
                snippet = item.get('snippet', '')
                
                # Check if it's a LinkedIn profile
                if 'linkedin.com/in/' in url:
                    print(f"🔍 Found potential LinkedIn profile: {url}")
                    print(f"   Title: {title}")
                    print(f"   Snippet: {snippet}")
                    
                    # Store all LinkedIn profiles found
                    linkedin_profiles.append({
                        'url': url,
                        'title': title,
                        'snippet': snippet
                    })
                        
                elif 'linkedin.com/company/' in url and person_name.lower() in title.lower():
                    print(f"✅ Found LinkedIn company page with person: {url}")
                    return url
            
            print(f"⚠️  Query {i} didn't yield a LinkedIn profile, trying next query...")
                
        except requests.exceptions.RequestException as e:
            print(f"❌ API request failed for query {i}: {e}")
            continue
        except Exception as e:
            print(f"❌ Unexpected error for query {i}: {e}")
            continue
    
    # After all queries, let OpenAI choose the best LinkedIn profile
    if linkedin_profiles:
        print(f"\n🤖 Found {len(linkedin_profiles)} LinkedIn profiles, asking OpenAI to choose the best match...")
        best_profile = choose_best_linkedin_profile_with_openai(person_name, company_name, title, website, linkedin_profiles)
        if best_profile:
            print(f"✅ OpenAI selected: {best_profile}")
            return best_profile
        else:
            print(f"❌ OpenAI couldn't find a good match among the profiles")
    else:
        print(f"❌ No LinkedIn profiles found for: {person_name}")
    
    return None

def search_carehome_website_api(company_name: str, name: str, local_authority: str) -> Optional[str]:
    """
    Search for a care home website using Google Search API
    
    Args:
        company_name: Name of the care home company
        name: Name of the care home
        local_authority: Local authority area
    
    Returns:
        Website URL if found, None otherwise
    """
    
    # Get API key from environment
    api_key = os.getenv('GOOGLE_SEARCH_API_KEY')
    if not api_key:
        print("❌ GOOGLE_SEARCH_API_KEY environment variable not set")
        print("💡 Get your API key from: https://developers.google.com/custom-search/v1/overview")
        return None
    
    # Custom Search Engine ID
    search_engine_id = os.getenv('GOOGLE_SEARCH_ENGINE_ID')
    if not search_engine_id:
        print("❌ GOOGLE_SEARCH_ENGINE_ID environment variable not set")
        print("💡 Create a custom search engine at: https://cse.google.com/")
        return None
    
    # Build multiple targeted search queries to improve results
    # Query 1: Direct company name search
    search_query_1 = f'{name} official website'
    
    # Query 2: Care home name with company
    search_query_2 = f'{name} by {company_name} website'
    
    # Query 3: Company name with care home keywords
    search_query_3 = f'{company_name} care home website'
    
    # Start with the most specific query
    search_query = search_query_1
    
    # Google Custom Search API endpoint
    url = "https://www.googleapis.com/customsearch/v1"
    
    params = {
        'key': api_key,
        'cx': search_engine_id,
        'q': search_query,
        'num': 10,  # Number of results to return
        'gl': 'uk',  # Geolocation for UK
    }
    
    # Try multiple search queries for better results
    search_queries = [search_query_1, search_query_2, search_query_3]
    
    for i, query in enumerate(search_queries, 1):
        print(f"🔍 Search attempt {i}/3: {query}")
        
        params['q'] = query
        
        try:
            response = requests.get(url, params=params)
            response.raise_for_status()
            
            data = response.json()
            
            if 'items' not in data or not data['items']:
                print(f"❌ No results for query {i}")
                continue
            
            print(f"✅ Found {len(data['items'])} results for query {i}")
            
            # Display results
            for item in data['items']:
                print(f"🔍 Item: {item['title']}")
                print(f"🔍 Item: {item['link']}")
                print(f"🔍 Item: {item['snippet']}")
                print("-" * 50)
            
            # Use OpenAI to analyze the results
            result = analyze_search_results_with_openai(data['items'], name, company_name)
            
            # If we found a good result, return it
            if result:
                return result
            else:
                print(f"⚠️  Query {i} didn't yield a suitable website, trying next query...")
                
        except requests.exceptions.RequestException as e:
            print(f"❌ API request failed for query {i}: {e}")
            continue
        except json.JSONDecodeError as e:
            print(f"❌ Invalid JSON response for query {i}: {e}")
            continue
        except Exception as e:
            print(f"❌ Unexpected error for query {i}: {e}")
            continue
    
    print(f"❌ No suitable website found after trying all queries for: {company_name}")
    return None

def process_leadership_linkedin(json_file: str = 'carehomes_leadership_analysis.json', max_people: int = None):
    """
    Process leadership data from JSON file and search for LinkedIn profiles
    
    Args:
        json_file: Input JSON file with leadership data
        max_people: Maximum number of people to process (defaults to 10)
    """
    
    max_people = max_people or int(os.getenv('MAX_LINKEDIN_SEARCHES', '10'))
    
    print("🚀 Starting LinkedIn Profile Search for Leadership...")
    print("=" * 60)
    print(f"📁 Input file: {json_file}")
    print(f"👥 Max people to process: {max_people}")
    print("=" * 60)
    
    # Load leadership data
    try:
        with open(json_file, 'r') as f:
            leadership_data = json.load(f)
        print(f"📊 Loaded {len(leadership_data)} care homes from {json_file}")
    except FileNotFoundError:
        print(f"❌ File not found: {json_file}")
        return
    except json.JSONDecodeError as e:
        print(f"❌ Invalid JSON file: {e}")
        return
    
    # Collect all leadership people with their indices
    all_people = []
    for care_home_idx, care_home in enumerate(leadership_data):
        care_home_name = care_home.get('name', '')
        website = care_home.get('website', '')
        
        for person_idx, person in enumerate(care_home.get('leadership', [])):
            person_name = person.get('name', '')
            title = person.get('title', '')
            
            if person_name:
                all_people.append({
                    'care_home_idx': care_home_idx,
                    'person_idx': person_idx,
                    'care_home_name': care_home_name,
                    'person_name': person_name,
                    'title': title,
                    'website': website
                })
    
    print(f"👥 Found {len(all_people)} leadership people to search")
    
    # Process people (limit to max_people)
    processed_count = 0
    found_linkedin_count = 0
    verified_linkedin_count = 0
    skipped_count = 0
    
    for i, person in enumerate(all_people):
        if processed_count >= max_people:
            print(f"\n⏹️  Reached limit of {max_people} people. Stopping.")
            break
        
        print(f"\n🔍 Processing {i + 1}/{len(all_people)}: {person['person_name']}")
        print(f"   Care Home: {person['care_home_name']}")
        print(f"   Title: {person['title']}")
        
        # Check if LinkedIn already exists for this person
        existing_linkedin = leadership_data[person['care_home_idx']]['leadership'][person['person_idx']].get('linkedin')
        
        if existing_linkedin and existing_linkedin != 'null' and existing_linkedin != '':
            print(f"⏭️  LinkedIn already exists: {existing_linkedin}")
            skipped_count += 1
            continue
        
        # Search for LinkedIn profile
        linkedin_url = search_linkedin_profile(
            person_name=person['person_name'],
            company_name=person['care_home_name'],
            website=person['website'],
            title=person['title']
        )
        
        # Update the JSON data with LinkedIn URL
        if linkedin_url:
            leadership_data[person['care_home_idx']]['leadership'][person['person_idx']]['linkedin'] = linkedin_url
            found_linkedin_count += 1
            verified_linkedin_count += 1
            print(f"✅ Added verified LinkedIn URL to JSON: {linkedin_url}")
        else:
            # Add empty LinkedIn field if not found
            leadership_data[person['care_home_idx']]['leadership'][person['person_idx']]['linkedin'] = None
            print(f"❌ No LinkedIn profile found")
        
        processed_count += 1
        print(f"💾 Progress: {processed_count}/{max_people} people processed")
        
    # Save updated JSON file
    try:
        with open(json_file, 'w') as f:
            json.dump(leadership_data, f, indent=2)
        print(f"\n✅ LinkedIn search complete!")
        print(f"📊 Total people processed: {processed_count}")
        print(f"⏭️  People skipped (already had LinkedIn): {skipped_count}")
        print(f"🔗 LinkedIn profiles found: {found_linkedin_count}")
        print(f"✅ Verified LinkedIn profiles: {verified_linkedin_count}")
        print(f"📈 Success rate: {verified_linkedin_count/processed_count*100:.1f}%")
        print(f"📄 Updated JSON saved to: {json_file}")
        
        # Show some examples of found LinkedIn profiles
        if found_linkedin_count > 0:
            print(f"\n🔍 EXAMPLES OF FOUND LINKEDIN PROFILES:")
            print("-" * 50)
            example_count = 0
            for care_home in leadership_data:
                for person in care_home.get('leadership', []):
                    if person.get('linkedin'):
                        print(f"👤 {person['name']} - {person['title']}")
                        print(f"   Care Home: {care_home['name']}")
                        print(f"   LinkedIn: {person['linkedin']}")
                        print()
                        example_count += 1
                        if example_count >= 5:
                            break
                if example_count >= 5:
                    break
    except Exception as e:
        print(f"❌ Error saving updated JSON file: {e}")

def sync_websites_with_database(csv_file: str = 'carehomes_websites_200.csv', db_table: str = 'care_homes'):
    """
    Sync websites between PostgreSQL database and CSV file
    
    Database columns: name, provider_name, website
    CSV columns: name, company_name, website
    
    Args:
        csv_file: CSV file with script results
        db_table: Database table name containing care homes data
    """
    
    print("🔄 Starting website sync with database...")
    print("=" * 60)
    print(f"📁 CSV file: {csv_file}")
    print(f"🗄️  Database table: {db_table}")
    print("=" * 60)
    
    # Get database connection details from environment
    db_host = os.getenv('DB_HOST', 'localhost')
    db_port = os.getenv('DB_PORT', '5432')
    db_name = os.getenv('DB_NAME', 'postgres')
    db_user = os.getenv('DB_USER', 'postgres')
    db_password = os.getenv('DB_PASSWORD', '')
    csv_file = csv_file or os.getenv('OUTPUT_FILE', 'carehomes_websites_api.csv')
    
    if not db_password:
        print("❌ DB_PASSWORD environment variable not set")
        print("💡 Add your database password to the .env file")
        return
    
    # Load CSV data
    try:
        df_csv = pd.read_csv(csv_file)
        print(f"📊 Loaded {len(df_csv)} entries from CSV")
        
        # Check for NaN values and handle them
        df_csv = df_csv.fillna('')
        print(f"✅ Handled NaN values in CSV data")
        
    except FileNotFoundError:
        print(f"❌ CSV file not found: {csv_file}")
        return
    except Exception as e:
        print(f"❌ Error loading CSV: {e}")
        return
    
    # Connect to database
    try:
        conn = psycopg2.connect(
            host=db_host,
            port=db_port,
            database=db_name,
            user=db_user,
            password=db_password
        )
        print("✅ Connected to database successfully")
    except Exception as e:
        print(f"❌ Database connection failed: {e}")
        return
    
    # Get database data - map DB columns to CSV columns
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute(f"""
                SELECT name, provider_name, website 
                FROM {db_table} 
                WHERE website IS NOT NULL AND website != ''
            """)
            db_results = cursor.fetchall()
        
        # Convert to DataFrame with mapped column names
        df_db = pd.DataFrame(db_results)
        # Rename columns to match CSV structure for easier comparison
        df_db = df_db.rename(columns={
            'name': 'name',
            'provider_name': 'company_name',  # Map provider_name to company_name
            'website': 'website'
        })
        
        # Check for NaN values and handle them
        df_db = df_db.fillna('')
        print(f"📊 Loaded {len(df_db)} entries with websites from database")
        print(f"✅ Handled NaN values in database data")
        
    except Exception as e:
        print(f"❌ Error querying database: {e}")
        conn.close()
        return
    
    # Create lookup dictionaries using name for matching
    csv_lookup = {}
    db_lookup = {}
    
    for _, row in df_csv.iterrows():
        name = str(row.get('name', '')).strip()
        website = str(row.get('website', '')).strip()
        if name and name != 'nan':
            csv_lookup[name.lower()] = {
                'website': website,
                'company_name': str(row.get('company_name', '')).strip()
            }
    
    for _, row in df_db.iterrows():
        name = str(row.get('name', '')).strip()
        website = str(row.get('website', '')).strip()
        if name and name != 'nan':
            db_lookup[name.lower()] = {
                'website': website,
                'company_name': str(row.get('company_name', '')).strip()
            }
    
    # Compare and update
    updates_made = 0
    new_websites_added = 0
    unchanged_count = 0
    
    print(f"\n📊 COMPARISON RESULTS")
    print("=" * 40)
    
    for name_lower, csv_data in csv_lookup.items():
        db_data = db_lookup.get(name_lower, {})
        csv_website = csv_data.get('website', '')
        db_website = db_data.get('website', '')
        csv_company = csv_data.get('company_name', '')
        db_company = db_data.get('company_name', '')
        
        # Find the original case name from CSV
        original_name = None
        for _, row in df_csv.iterrows():
            if str(row.get('name', '')).strip().lower() == name_lower:
                original_name = str(row.get('name', '')).strip()
                break
        
        if not original_name:
            continue
        
        print(f"\n🏠 Care Home: {original_name}")
        print(f"   CSV company: {csv_company}")
        print(f"   DB company: {db_company}")
        print(f"   CSV website: {csv_website if csv_website else 'None'}")
        print(f"   DB website: {db_website if db_website else 'None'}")
        
        # Decision logic
        if csv_website and db_website:
            if csv_website == db_website:
                print(f"   ✅ Same website - no change needed")
                unchanged_count += 1
            else:
                print(f"   🔄 Different websites - keeping CSV version")
                print(f"   📝 CSV website kept: {csv_website}")
                updates_made += 1
        elif csv_website and not db_website:
            print(f"   ✅ CSV has website, DB doesn't - keeping CSV")
            unchanged_count += 1
        elif not csv_website and db_website:
            print(f"   ➕ CSV missing website, DB has one - adding from DB")
            # Update CSV with DB website
            df_csv.loc[df_csv['name'] == original_name, 'website'] = db_website
            new_websites_added += 1
        else:
            print(f"   ❌ Neither has website")
            unchanged_count += 1
    
    # Save updated CSV
    if new_websites_added > 0:
        try:
            df_csv.to_csv(csv_file, index=False)
            print(f"\n✅ Updated CSV saved to: {csv_file}")
        except Exception as e:
            print(f"❌ Error saving updated CSV: {e}")
    
    # Summary
    print(f"\n📈 SYNC SUMMARY")
    print("=" * 30)
    print(f"Total care homes compared: {len(csv_lookup)}")
    print(f"Unchanged: {unchanged_count}")
    print(f"Different websites (kept CSV): {updates_made}")
    print(f"New websites added from DB: {new_websites_added}")
    
    # Close database connection
    conn.close()
    print("✅ Database connection closed")

async def process_leadership_with_firecrawl(csv_file: str = None, max_entries: int = None):
    """
    Process care homes using Firecrawl to scrape leadership information
    
    Args:
        csv_file: Input CSV file with care home data (defaults to env var or 'carehomes_websites.csv')
        max_entries: Maximum number of entries to process (defaults to env var or 10)
    """
    
    # Get configuration from environment variables with fallbacks
    csv_file = csv_file or os.getenv('OUTPUT_FILE', 'carehomes_websites_api.csv')
    max_entries = max_entries or int(os.getenv('MAX_ENTRIES', '10'))
    
    print("🚀 Starting Firecrawl Leadership Scraping...")
    print("=" * 60)
    print(f"📁 Input file: {csv_file}")
    print(f"🔢 Max entries: {max_entries}")
    print("=" * 60)
    
    # Import functions from firecrawl_analysis
    import sys
    import importlib.util
    
    # Load firecrawl_analysis module
    spec = importlib.util.spec_from_file_location("firecrawl_analysis", "firecrawl_analysis.py")
    firecrawl_module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(firecrawl_module)
    
    # Load care homes data
    try:
        df = pd.read_csv(csv_file)
        print(f"📊 Loaded {len(df)} care homes from {csv_file}")
    except FileNotFoundError:
        print(f"❌ File not found: {csv_file}")
        return
    
    # Load existing leadership data
    try:
        with open('carehomes_leadership_analysis.json', 'r') as f:
            existing_data = json.load(f)
        print(f"📊 Found {len(existing_data)} existing care homes in leadership data")
    except FileNotFoundError:
        existing_data = []
        print("📊 Creating new leadership analysis file")
    
    # Process each care home (limit to max_entries)
    processed_count = 0
    
    for index, row in df.iterrows():
        # Stop after processing max_entries
        if processed_count >= max_entries:
            print(f"\n⏹️  Reached limit of {max_entries} entries. Stopping.")
            break
            
        carehome_name = row.get('name', '')
        website = row.get('website', '')
        
        if not carehome_name:
            print(f"⚠️  Skipping row {index}: No care home name")
            continue
        
        # Check if already processed
        existing_match = [item for item in existing_data if item.get('name') == carehome_name]
        if existing_match:
            print(f"⏭️  Already processed: {carehome_name}")
            continue
        
        if not website or pd.isna(website) or website == '':
            print(f"⏭️  Skipping {carehome_name}: No website available")
            # Add empty entry
            existing_data.append({
                "name": carehome_name,
                "website": "No Website",
                "leadership": [],
                "general_contact_email": None
            })
            processed_count += 1
            continue
        
        print(f"\n🔍 Processing {index + 1}/{len(df)}: {carehome_name}")
        print(f"🌐 Website: {website}")
        
        try:
            # Use the process_carehome_website function from firecrawl_analysis
            people = await firecrawl_module.process_carehome_website(website, carehome_name)
            
            # Extract general contact email
            general_email = None
            if people:
                # Get the first person's source URL to extract email from that page
                first_person = people[0]
                source_url = first_person.get('source', '')
                if source_url:
                    # Re-scrape the contact page to extract general email
                    content = await firecrawl_module.scrape_url_content(source_url)
                    if content:
                        general_email = firecrawl_module.extract_general_contact_email(content, carehome_name)
            
            if people:
                # Format leadership data and merge duplicates
                leadership_info = firecrawl_module.merge_duplicate_people(people)
                
                existing_data.append({
                    "name": carehome_name,
                    "website": website,
                    "leadership": leadership_info,
                    "general_contact_email": general_email
                })
                print(f"✅ Found {len(leadership_info)} unique people with leadership info")
                if general_email:
                    print(f"📧 General contact email: {general_email}")
            else:
                existing_data.append({
                    "name": carehome_name,
                    "website": website,
                    "leadership": [],
                    "general_contact_email": general_email
                })
                print(f"❌ No leadership info found")
                if general_email:
                    print(f"📧 General contact email: {general_email}")
            
            # Save progress after each entry
            with open('carehomes_leadership_analysis.json', 'w') as f:
                json.dump(existing_data, f, indent=2)
            print(f"💾 Progress saved: {processed_count + 1}/{max_entries} entries processed")
            
            processed_count += 1
            
        except Exception as e:
            print(f"❌ Error processing {carehome_name}: {e}")
            # Add error entry
            existing_data.append({
                "name": carehome_name,
                "website": website,
                "leadership": [],
                "general_contact_email": None
            })
            processed_count += 1
            continue
    
    print(f"\n✅ Leadership scraping complete!")
    print(f"📊 Total entries processed: {processed_count}")
    print(f"📄 Results saved to: carehomes_leadership_analysis.json")
    
    # Show summary
    total = len(existing_data)
    with_leadership = len([item for item in existing_data if item['leadership']])
    without_leadership = total - with_leadership
    
    print(f"\n📊 Summary:")
    print(f"Total care homes: {total}")
    print(f"With leadership info: {with_leadership}")
    print(f"Without leadership info: {without_leadership}")

def process_carehomes_with_api(csv_file: str = None, output_file: str = None, max_entries: int = None):
    """
    Process care homes using Google Search API
    
    Args:
        csv_file: Input CSV file with care home data (defaults to env var or '1000-carehomes-z.csv')
        output_file: Output CSV file for results (defaults to env var or 'carehomes_websites_api.csv')
        max_entries: Maximum number of entries to process (defaults to env var or 10)
    """
    
    # Get configuration from environment variables with fallbacks
    csv_file = csv_file or os.getenv('CSV_FILE', '1000-carehomes-z.csv')
    output_file = output_file or os.getenv('OUTPUT_FILE', 'carehomes_websites_api.csv')
    max_entries = max_entries or int(os.getenv('MAX_ENTRIES', '10'))
    
    print("🚀 Starting Google Search API processing...")
    print("=" * 50)
    print(f"📁 Input file: {csv_file}")
    print(f"📄 Output file: {output_file}")
    print(f"🔢 Max entries: {max_entries}")
    print("=" * 50)
    
    # Load existing results if available
    try:
        existing_df = pd.read_csv(output_file)
        print(f"📁 Found existing results file: {output_file}")
        print(f"📊 Existing entries: {len(existing_df)}")
    except FileNotFoundError:
        existing_df = pd.DataFrame(columns=['name', 'email', 'local_authority', 'company_name', 'website'])
        print(f"📁 Creating new results file: {output_file}")
    
    # Load care homes data
    try:
        df = pd.read_csv(csv_file)
        print(f"📊 Loaded {len(df)} care homes from {csv_file}")
    except FileNotFoundError:
        print(f"❌ File not found: {csv_file}")
        return
    
    # Process each care home (limit to max_entries)
    new_results = []
    processed_count = 0
    
    for index, row in df.iterrows():
        # Stop after processing 10 entries
        if processed_count >= max_entries:
            print(f"\n⏹️  Reached limit of {max_entries} entries. Stopping.")
            break
            
        company_name = row.get('company_name', '')
        name = row.get('name', '')
        local_authority = row.get('local_authority', '')
        
        if not company_name:
            print(f"⚠️  Skipping row {index}: No company name")
            continue
        
        # Check if already processed
        if not existing_df.empty:
            existing_match = existing_df[existing_df['company_name'] == company_name]
            if not existing_match.empty:
                print(f"⏭️  Already processed: {company_name}")
                continue
        
        print(f"\n🔍 Processing {index + 1}/{len(df)}: {name} by {company_name}")
        
        # Search for website
        website = search_carehome_website_api(company_name, name, local_authority)
        
        # Store result
        result = {
            'name': name,
            'email': row.get('email', ''),
            'local_authority': row.get('local_authority', ''),
            'company_name': company_name,
            'website': website if website else ''
        }
        
        new_results.append(result)
        processed_count += 1
        
        # Save progress after each entry for testing
        temp_df = pd.concat([existing_df, pd.DataFrame(new_results)], ignore_index=True)
        temp_df.to_csv(output_file, index=False)
        print(f"💾 Progress saved: {processed_count}/{max_entries} entries processed")


    
    # Save final results
    if new_results:
        final_df = pd.concat([existing_df, pd.DataFrame(new_results)], ignore_index=True)
        final_df.to_csv(output_file, index=False)
        print(f"\n✅ Processing complete!")
        print(f"📊 Total entries: {len(final_df)}")
        print(f"📄 Results saved to: {output_file}")
        
        # Show summary
        found_websites = final_df[final_df['website'].notna() & (final_df['website'] != '')]
        print(f"🌐 Websites found: {len(found_websites)}/{len(final_df)} ({len(found_websites)/len(final_df)*100:.1f}%)")
    else:
        print("ℹ️  No new results to save")

def main():
    """Main function to run the API-based search"""
    print("🔍 Google Search API - Care Home Tools")
    print("=" * 50)
    
    # Check environment variables
    api_key = os.getenv('GOOGLE_SEARCH_API_KEY')
    search_engine_id = os.getenv('GOOGLE_SEARCH_ENGINE_ID')
    
    if not api_key or api_key == 'your_google_search_api_key_here':
        print("❌ GOOGLE_SEARCH_API_KEY not set or still has placeholder value")
        print("💡 Update your .env file with your actual API key")
        print("💡 Get your API key from: https://developers.google.com/custom-search/v1/overview")
        return
    
    if not search_engine_id or search_engine_id == 'your_custom_search_engine_id_here':
        print("❌ GOOGLE_SEARCH_ENGINE_ID not set or still has placeholder value")
        print("💡 Update your .env file with your actual search engine ID")
        print("💡 Create a custom search engine at: https://cse.google.com/")
        return
    
    print("✅ Environment variables loaded successfully")
    print(f"🔑 API Key: {api_key[:10]}...{api_key[-4:] if len(api_key) > 14 else '***'}")
    print(f"🔍 Search Engine ID: {search_engine_id}")
    print("=" * 50)
    
    # Get CSV file input from user
    print("\n📁 CSV File Configuration:")
    print("Available CSV files in current directory:")
    
    # List CSV files in current directory
    csv_files = [f for f in os.listdir('.') if f.endswith('.csv')]
    if csv_files:
        for i, file in enumerate(csv_files, 1):
            print(f"  {i}. {file}")
        print(f"  {len(csv_files) + 1}. Enter custom filename")
        
        try:
            csv_choice = input(f"\nSelect CSV file (1-{len(csv_files) + 1}): ").strip()
            if csv_choice.isdigit():
                choice_num = int(csv_choice)
                if 1 <= choice_num <= len(csv_files):
                    csv_file = csv_files[choice_num - 1]
                elif choice_num == len(csv_files) + 1:
                    csv_file = input("Enter custom CSV filename: ").strip()
                else:
                    print("❌ Invalid choice, using default: carehomes_websites.csv")
                    csv_file = "carehomes_websites.csv"
            else:
                csv_file = csv_choice
        except:
            csv_file = "carehomes_websites.csv"
    else:
        csv_file = input("Enter CSV filename: ").strip()
    
    print(f"✅ Using CSV file: {csv_file}")
    
    # Show menu
    print("\n📋 Available Options:")
    print("1. Search for care home websites")
    print("2. Search for leadership LinkedIn profiles")
    print("3. Sync websites with database")
    print("4. Scrape leadership with Firecrawl")
    print("5. Exit")
    
    while True:
        try:
            choice = input("\nSelect an option (1-5): ").strip()
            
            if choice == "1":
                print("\n🚀 Starting care home website search...")
                process_carehomes_with_api(csv_file=csv_file)
                break
            elif choice == "2":
                print("\n🚀 Starting LinkedIn profile search...")
                process_leadership_linkedin()
                break
            elif choice == "3":
                print("\n🔄 Starting database sync...")
                sync_websites_with_database(csv_file=csv_file)
                break
            elif choice == "4":
                print("\n🕷️ Starting Firecrawl leadership scraping...")
                asyncio.run(process_leadership_with_firecrawl(csv_file=csv_file))
                break
            elif choice == "5":
                print("👋 Goodbye!")
                break
            else:
                print("❌ Please enter a valid option (1-5)")
                
        except KeyboardInterrupt:
            print("\n👋 Goodbye!")
            break
        except Exception as e:
            print(f"❌ Error: {e}")
            break

if __name__ == "__main__":
    main()
