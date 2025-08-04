import asyncio
import pandas as pd
import time
import random
import os
import openai
import json
from firecrawl import AsyncFirecrawlApp
from datetime import datetime, timedelta

# Rate limiting for Firecrawl (10 requests per minute)
class RateLimiter:
    def __init__(self, max_requests=10, time_window=60):
        self.max_requests = max_requests
        self.time_window = time_window
        self.requests = []
    
    async def wait_if_needed(self):
        now = datetime.now()
        # Remove requests older than time_window
        self.requests = [req_time for req_time in self.requests 
                        if now - req_time < timedelta(seconds=self.time_window)]
        
        if len(self.requests) >= self.max_requests:
            # Wait until we can make another request
            oldest_request = min(self.requests)
            wait_time = (oldest_request + timedelta(seconds=self.time_window) - now).total_seconds()
            if wait_time > 0:
                print(f"⏳ Rate limit reached. Waiting {wait_time:.1f} seconds...")
                await asyncio.sleep(wait_time)
        
        # Add current request
        self.requests.append(now)

# Global rate limiter instance
rate_limiter = RateLimiter(max_requests=10, time_window=60)

async def map_website_links(website_url):
    """Use Firecrawl to get all links from a website"""
    try:
        print(f"🗺️ Mapping website: {website_url}")
        
        # Apply rate limiting
        await rate_limiter.wait_if_needed()
        
        app = AsyncFirecrawlApp(api_key='fc-6d9301e0ab1b46b8a58f146d587a644f')
        response = await app.map_url(
            url=website_url,
            include_subdomains=True
        )
        
        print(f"✅ Found {len(response.links)} links on website")
        print(len(response.links))
        return response.links
        
    except Exception as e:
        print(f"❌ Error mapping website: {e}")
        return []

async def scrape_url_content(url):
    """Use Firecrawl to scrape content from a specific URL"""
    try:
        print(f"📄 Scraping: {url}")
        
        # Apply rate limiting
        await rate_limiter.wait_if_needed()
        
        app = AsyncFirecrawlApp(api_key='fc-6d9301e0ab1b46b8a58f146d587a644f')
        response = await app.scrape_url(
            url=url,
            formats=['markdown'],
            only_main_content=True,
            parse_pdf=True,
            max_age=14400000
        )
        # print(response.markdown)
        # print(f"✅ Scraped content ({len(response)} characters)")
        return response.markdown
        
    except Exception as e:
        print(f"❌ Error scraping URL: {e}")
        return ""

def analyze_content_with_openai(content, carehome_name, source_url):
    """Use OpenAI to analyze scraped content for leader/manager information"""
    try:
        # Initialize OpenAI client
        openai_api_key = os.getenv('OPENAI_API_KEY')
        if not openai_api_key:
            print("❌ OPENAI_API_KEY environment variable not set")
            return []
        
        openai.api_key = openai_api_key
        
        # Create prompt for OpenAI
        prompt = f"""
        I have scraped content from a care home website called "{carehome_name}". 
        This content was scraped from: {source_url}
        
        Please analyze this content and extract information ONLY about people in leadership or management roles:
        
        LEADERSHIP ROLES TO INCLUDE:
        - General Manager, Home Manager, Care Home Manager
        - Deputy Manager, Assistant Manager
        - Director, CEO, Owner, Proprietor
        - Clinical Lead, Nursing Manager, Care Manager
        - Operations Manager, Facility Manager
        - Head of Department, Department Manager
        - Senior positions with "Manager", "Lead", "Head", "Director" in title
        - Executive positions (CEO, CFO, etc.)
        
        ROLES TO EXCLUDE:
        - Staff Nurse, Registered Nurse, Nurse Associate
        - Healthcare Assistant, Support Worker
        - Activities Co-ordinator, House Keeper, Kitchen Porter
        - Maintenance staff, kitchen staff
        - Any non-management positions
        
        Here's the scraped content:
        {content}
        
        IMPORTANT INSTRUCTIONS:
        1. Extract ONLY real information that appears in the content
        2. For emails: Only include actual email addresses found in the content (like info@carehome.com, manager@company.co.uk)
        3. For phones: Only include actual phone numbers found in the content
        4. If no email/phone is found in the content, use null instead of placeholder text
        5. Do NOT make up or generate fake contact information
        
        Please return ONLY a JSON array of objects with the following structure:
        [
            {{
                "name": "Actual Person Name from content",
                "title": "Actual Job Title from content", 
                "email": "actual_email@domain.com or null if not found",
                "phone": "actual phone number or null if not found",
                "source": "{source_url}"
            }}
        ]
        
        CRITICAL: 
        - Only include people who are in actual leadership or management positions
        - Do NOT include regular staff, nurses, assistants, or non-management roles
        - Only extract REAL information that appears in the content
        - Use null for missing contact information, not placeholders
        - Always use "{source_url}" as the source value for all entries
        - If no leadership/management information found, return an empty array: []
        """
        
        print(f"🤖 Sending to OpenAI for analysis...")
        
        # Call OpenAI API
        response = openai.ChatCompletion.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": "You are an expert at analyzing care home website content to extract leadership and management information."},
                {"role": "user", "content": prompt}
            ],
            max_tokens=None,
            temperature=0.1
        )
        
        response_text = response.choices[0].message.content
        print(f"🤖 OpenAI response: {response_text}")
        
        # Try to parse the response as JSON
        try:
            # Clean up the response to extract JSON
            if '[' in response_text and ']' in response_text:
                start = response_text.find('[')
                end = response_text.rfind(']') + 1
                json_str = response_text[start:end]
                people = json.loads(json_str)
                print(f"✅ Found {len(people)} people with leadership/management info")
                return people
            else:
                print("❌ No JSON array found in OpenAI response")
                return []
                
        except json.JSONDecodeError as e:
            print(f"❌ Failed to parse JSON response: {e}")
            return []
            
    except Exception as e:
        print(f"❌ Error analyzing content with OpenAI: {e}")
        return []

def extract_general_contact_email(content, carehome_name):
    """Extract general contact email from website content"""
    try:
        # Initialize OpenAI client
        openai_api_key = os.getenv('OPENAI_API_KEY')
        if not openai_api_key:
            print("❌ OPENAI_API_KEY environment variable not set")
            return None
        
        openai.api_key = openai_api_key
        
        # Create prompt for OpenAI to find general contact emails
        prompt = f"""
        I have scraped content from a care home website called "{carehome_name}". 
        
        Please analyze this content and extract the general contact email address for the care home.
        Look for:
        - General contact emails (info@, contact@, hello@, etc.)
        - Main office emails
        - General inquiry emails
        - Reception emails
        
        AVOID:
        - Personal staff emails
        - Job application emails
        - Specific department emails (unless they're the main contact)
        
        IMPORTANT: Only extract REAL email addresses that actually appear in the content.
        Do NOT make up or generate fake email addresses.
        
        Here's the scraped content:
        {content}
        
        Please return ONLY a JSON object with the following structure:
        {{
            "email": "actual_email@domain.com or null if not found",
            "source": "exact text where this email was found in the content"
        }}
        
        If no general contact email found, return: {{"email": null, "source": null}}
        """
        
        print(f"📧 Searching for general contact email...")
        
        # Call OpenAI API
        response = openai.ChatCompletion.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": "You are an expert at extracting contact information from care home websites."},
                {"role": "user", "content": prompt}
            ],
            max_tokens=None,
            temperature=0.1
        )
        
        response_text = response.choices[0].message.content
        print(f"🤖 OpenAI email extraction response: {response_text}")
        
        # Try to parse the response as JSON
        try:
            import json
            # Clean up the response to extract JSON
            if '{' in response_text and '}' in response_text:
                start = response_text.find('{')
                end = response_text.rfind('}') + 1
                json_str = response_text[start:end]
                result = json.loads(json_str)
                
                if result.get('email'):
                    print(f"✅ Found general contact email: {result['email']}")
                    return result['email']
                else:
                    print("❌ No general contact email found")
                    return None
            else:
                print("❌ No JSON object found in OpenAI response")
                return None
                
        except json.JSONDecodeError as e:
            print(f"❌ Failed to parse JSON response: {e}")
            return None
            
    except Exception as e:
        print(f"❌ Error extracting contact email with OpenAI: {e}")
        return None

def merge_duplicate_people(people_list):
    """Merge duplicate people based on name, combining information from different sources"""
    merged_people = {}
    
    for person in people_list:
        name = person.get("name", "").strip()
        if not name:  # Skip entries without names
            continue
            
        # Normalize name for comparison (remove extra spaces, convert to lowercase)
        normalized_name = " ".join(name.lower().split())
        
        # Check for existing matches using smarter name matching
        matched_key = None
        for existing_key in merged_people.keys():
            if is_same_person(normalized_name, existing_key):
                matched_key = existing_key
                break
        
        if matched_key:
            # Merge with existing entry
            existing = merged_people[matched_key]
            
            # Use the longer/more complete name
            if len(name) > len(existing["name"]):
                existing["name"] = name
            
            # Merge titles (keep both if different)
            existing_title = existing.get("title", "")
            new_title = person.get("title", "")
            if new_title and new_title != existing_title:
                if existing_title:
                    existing["title"] = f"{existing_title}; {new_title}"
                else:
                    existing["title"] = new_title
            
            # Merge emails (keep both if different)
            existing_email = existing.get("email")
            new_email = person.get("email")
            if new_email and new_email != existing_email:
                if existing_email:
                    existing["email"] = f"{existing_email}; {new_email}"
                else:
                    existing["email"] = new_email
            
            # Merge phones (keep both if different)
            existing_phone = existing.get("phone")
            new_phone = person.get("phone")
            if new_phone and new_phone != existing_phone:
                if existing_phone:
                    existing["phone"] = f"{existing_phone}; {new_phone}"
                else:
                    existing["phone"] = new_phone
            
            # Merge sources (keep all sources)
            existing_source = existing.get("source", "")
            new_source = person.get("source", "")
            if new_source and new_source not in existing_source:
                if existing_source:
                    existing["source"] = f"{existing_source}; {new_source}"
                else:
                    existing["source"] = new_source
                    
        else:
            # Add new person
            merged_people[normalized_name] = {
                "name": name,
                "title": person.get("title", ""),
                "email": person.get("email"),
                "phone": person.get("phone"),
                "source": person.get("source", "")
            }
    
    # Convert back to list
    result = list(merged_people.values())
    print(f"🔗 Merged {len(people_list)} entries into {len(result)} unique people")
    return result

def is_same_person(name1, name2):
    """Check if two names likely refer to the same person"""
    # Split names into parts
    parts1 = name1.split()
    parts2 = name2.split()
    
    # If either name has only one part, check if it's contained in the other
    if len(parts1) == 1 or len(parts2) == 1:
        shorter = parts1 if len(parts1) == 1 else parts2
        longer = parts2 if len(parts1) == 1 else parts1
        
        # Check if the single name is contained in the longer name
        if shorter[0] in longer:
            return True
    
    # Check for exact match
    if name1 == name2:
        return True
    
    # Check if one name is contained within the other
    if name1 in name2 or name2 in name1:
        return True
    
    # Check for common first name matches
    if len(parts1) > 0 and len(parts2) > 0:
        if parts1[0] == parts2[0]:  # Same first name
            return True
    
    return False

def analyze_links_with_openai(all_links, carehome_name):
    """Use OpenAI to analyze all links and identify which ones likely contain team/leadership information"""
    try:
        # Initialize OpenAI client
        openai_api_key = os.getenv('OPENAI_API_KEY')
        if not openai_api_key:
            print("❌ OPENAI_API_KEY environment variable not set")
            return []
        
        openai.api_key = openai_api_key
        
        # Create a list of links for the prompt
        links_text = "\n".join([f"- {link}" for link in all_links])
        
        # Create prompt for OpenAI
        prompt = f"""
        I have a list of URLs from a care home website called "{carehome_name}". 
        Please analyze these URLs and identify which ones are most likely to contain:
        
        IMPORTANT:
        - If you think these are the url of care home listing sites, then return an empty array.
        - If you think the url is not related or is the official website of the care home, then return an empty array. It could be link of the care group in which case it should be fine to scrape.
        
        1. Team member information (staff, employees, team, about us, meet the team)
        2. Management information (directors, managers, leadership, executives)
        3. Contact information for staff/management
        4. About us pages that might mention team members
        5. Staff profiles or biographies
        6. Leadership team pages
        7. Management contact details
        8. Job descriptions that could have manager information
        
        Here are all the URLs from the website:
        {links_text}

        IMPORTANT:
        - NEVER make up URLs. Only return URLs that are in the list.
        
        Please return ONLY a JSON array of URLs that you think could contain team/leadership information. 
        Format: ["url1", "url2", "url3"]
        If no relevant URLs found, return an empty array: []
        
        Focus on URLs that are most likely to contain actual names, titles, and contact information of leaders/managers.
        """
        
        print(f"🤖 Sending {len(all_links)} links to OpenAI for analysis...")
        
        # Call OpenAI API
        response = openai.ChatCompletion.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": "You are an expert at analyzing website URLs to identify pages containing leadership and team information."},
                {"role": "user", "content": prompt}
            ],
            max_tokens=None,
            temperature=0.1
        )
        
        response_text = response.choices[0].message.content
        print(f"🤖 OpenAI link analysis response: {response_text}")
        
        # Try to parse the response as JSON
        try:
            # Clean up the response to extract JSON
            if '[' in response_text and ']' in response_text:
                start = response_text.find('[')
                end = response_text.rfind(']') + 1
                json_str = response_text[start:end]
                selected_urls = json.loads(json_str)
                print(f"✅ OpenAI selected {len(selected_urls)} URLs for further analysis")
                return selected_urls
            else:
                print("❌ No JSON array found in OpenAI response")
                return []
                
        except json.JSONDecodeError as e:
            print(f"❌ Failed to parse JSON response: {e}")
            return []
            
    except Exception as e:
        print(f"❌ Error analyzing links with OpenAI: {e}")
        return []

async def process_carehome_website(website_url, carehome_name):
    """Complete workflow: map website, find team URLs, scrape them, analyze with Groq"""
    
    print(f"\n🔍 Processing: {carehome_name}")
    print(f"🌐 Website: {website_url}")
    
    # Step 1: Map the website to get all links
    all_links = await map_website_links(website_url)
    
    if not all_links:
        print("❌ No links found on website")
        return []
    
    # Step 2: Send all links to OpenAI to identify team/leadership related URLs
    print(f"🤖 Analyzing {len(all_links)} links with OpenAI to find team/leadership URLs...")
    
    team_urls = analyze_links_with_openai(all_links, carehome_name)
    # for url in team_urls:
    #     if 'careers' in url or 'jobs' in url or 'vacancies' in url or 'news' in url:
    #         team_urls.remove(url)

    print(team_urls)

    print(f"🎯 We identified {len(team_urls)} potential team/leadership URLs")
    
    # Step 3: Scrape each team URL and analyze with Groq
    all_people = []
    
    for i, url in enumerate(team_urls[:5]):  # Limit to first 5 URLs to avoid too many API calls
        print(f"\n📄 Processing team URL {i+1}/{min(len(team_urls), 5)}: {url}")
        
        # Scrape the URL content
        content = await scrape_url_content(url)
        
        if content:
            # Analyze with OpenAI and pass the URL as source
            people = analyze_content_with_openai(content, carehome_name, url)
            all_people.extend(people)
        
        # Add delay between requests
        await asyncio.sleep(random.uniform(2, 4))
    
    return all_people

async def main():
    # Read the care homes websites CSV
    df = pd.read_csv('carehomes_websites.csv')
    
    # Initialize JSON data structure
    leadership_data = []
    
    print(f"Processing {len(df)} care homes with Firecrawl and Gemini...")
    
    # Process only the first care home for testing
    for index, row in df.iterrows():
        carehome_name = row['name']
        website = row['website']
        
        print(f"\n[{index + 1}/{len(df)}] Processing: {carehome_name}")
        
        if pd.isna(website) or website == '' or website == 'No Website Found':
            print(f"⏭️ Skipping - No website available")
            leadership_data.append({
                "name": carehome_name,
                "website": "No Website",
                "leadership": [],
                "general_contact_email": None
            })
        else:
            # Process the website
            people = await process_carehome_website(website, carehome_name)
            
            # Extract general contact email from the first scraped content
            general_email = None
            if people:
                # Get the first person's source URL to extract email from that page
                first_person = people[0]
                source_url = first_person.get('source', '')
                if source_url:
                    # Re-scrape the contact page to extract general email
                    content = await scrape_url_content(source_url)
                    if content:
                        general_email = extract_general_contact_email(content, carehome_name)
            
            if people:
                # Format leadership data and merge duplicates
                leadership_info = merge_duplicate_people(people)
                
                leadership_data.append({
                    "name": carehome_name,
                    "website": website,
                    "leadership": leadership_info,
                    "general_contact_email": general_email
                })
                print(f"✅ Found {len(leadership_info)} unique people with leadership info (after merging duplicates)")
                if general_email:
                    print(f"📧 General contact email: {general_email}")
            else:
                leadership_data.append({
                    "name": carehome_name,
                    "website": website,
                    "leadership": [],
                    "general_contact_email": general_email
                })
                print(f"❌ No leadership info found")
                if general_email:
                    print(f"📧 General contact email: {general_email}")
            
            # Save progress to JSON file
            with open('carehomes_leadership_analysis.json', 'w') as f:
                json.dump(leadership_data, f, indent=2)
            print(f"💾 Saved progress to JSON")
        
        # Stop after first care home for testing
        if index >= 10:
            print("\n🛑 Stopping after first care home for testing")
            break
    
    print(f"\n✅ Completed! Results saved to carehomes_leadership_analysis.json")
    
    # Print summary
    total = len(leadership_data)
    with_leadership = len([item for item in leadership_data if item['leadership']])
    without_leadership = total - with_leadership
    
    print(f"\n📊 Summary:")
    print(f"Total care homes: {total}")
    print(f"With leadership info: {with_leadership}")
    print(f"Without leadership info: {without_leadership}")
    
    # Print the JSON structure for verification
    print(f"\n📄 JSON Structure:")
    print(json.dumps(leadership_data, indent=2))

if __name__ == "__main__":
    asyncio.run(main()) 