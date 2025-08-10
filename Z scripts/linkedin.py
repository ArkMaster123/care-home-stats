from patchright.sync_api import sync_playwright
import pandas as pd
import time
import re
import random
import json

def search_linkedin_profile(page, person_name, carehome_name, is_first_search=False):
    # Navigate to Google
    print(f"Searching for LinkedIn profile: {person_name} at {carehome_name}")
    page.goto('https://www.google.com')
    
    time.sleep(random.uniform(2, 4))  # Random delay 2-4 seconds
    
    # Find and fill the search box
    search_box = page.locator('xpath=/html/body/div[2]/div[4]/form/div[1]/div[1]/div[1]/div[1]/div[2]/textarea')
    
    # Type like a human (with small delays between characters)
    search_text = f'{person_name} working at {carehome_name} linkedin profile'
    for char in search_text:
        search_box.type(char)
        time.sleep(random.uniform(0.05, 0.15))  # Random typing delay
    
    time.sleep(random.uniform(1, 2))  # Pause before pressing Enter
    
    # Press Enter instead of clicking search button
    search_box.press('Enter')
    
    # Wait for user to verify they're human (after entering search)
    if is_first_search:  # Only on first search
        print("🔍 Search entered! Please verify you're human and press Enter to continue...")
        input("Press Enter when ready to start automated searches...")
    time.sleep(random.uniform(3, 5))  # Random delay 3-5 seconds
    
    # Look for LinkedIn URLs in search results
    try:
        # Get all search result URLs using the specific CSS selector
        search_results = page.locator('#rso > div')
        linkedin_urls = []
        
        # Check each search result div
        for i in range(search_results.count()):
            try:
                # Look for the specific link structure in each result
                result_links = search_results.nth(i).locator('div.kb0PBd.A9Y9g.jGGQ5e div div span a')
                
                for j in range(result_links.count()):
                    try:
                        link_element = result_links.nth(j)
                        url = link_element.get_attribute('href')
                        
                        if url and 'linkedin.com/in/' in url:
                            # Clean up the URL
                            if url.startswith('/url?q='):
                                url = url.split('/url?q=')[1].split('&')[0]
                            elif url.startswith('https://www.google.com/url?q='):
                                url = url.split('https://www.google.com/url?q=')[1].split('&')[0]
                            
                            # URL decode
                            import urllib.parse
                            url = urllib.parse.unquote(url)
                            
                            linkedin_urls.append(url)
                            print(f"Found LinkedIn URL: {url}")
                    except Exception as e:
                        print(f"Error processing link {j} in result {i}: {e}")
                        continue
                        
            except Exception as e:
                print(f"Error processing search result {i}: {e}")
                continue
        
        if linkedin_urls:
            # Return the first LinkedIn URL
            linkedin_url = linkedin_urls[0]
            print(f"Selected LinkedIn profile: {linkedin_url}")
            return linkedin_url
        else:
            print("No LinkedIn profiles found in search results")
            return None
            
    except Exception as e:
        print(f"Error searching for LinkedIn profile: {e}")
        return None
            
    except Exception as e:
        print(f"Error searching for LinkedIn profile: {e}")
        return None

def main():
    # Read the leadership analysis JSON file
    with open('carehomes_leadership_analysis.json', 'r') as f:
        leadership_data = json.load(f)
    
    # Create a copy of the data to modify
    updated_data = leadership_data.copy()
    
    with sync_playwright() as playwright:
        # Create browser once and reuse it
        browser = playwright.chromium.launch_persistent_context(
            user_data_dir="/Users/zulekhaimtiaz/playwright",
            channel="chrome",
            headless=False,
            no_viewport=True,
        )
        
        page = browser.new_page()
        
        try:
            search_count = 0
            total_searches = 0
            
            # Count total searches needed
            for carehome in leadership_data:
                leadership = carehome.get('leadership', [])
                for person in leadership:
                    if person.get('name', ''):
                        total_searches += 1
            
            print(f"🔍 Total searches to perform: {total_searches}")
            
            for carehome_index, carehome in enumerate(leadership_data):
                carehome_name = carehome['name']
                leadership = carehome.get('leadership', [])
                
                print(f"\n🏠 Processing care home: {carehome_name}")
                print(f"👥 Found {len(leadership)} leadership members")
                
                for person_index, person in enumerate(leadership):
                    person_name = person.get('name', '')
                    if not person_name:
                        continue
                    
                    search_count += 1
                    print(f"\n[{search_count}/{total_searches}] Searching for: {person_name}")
                    
                    # Search for LinkedIn profile
                    linkedin_url = search_linkedin_profile(
                        page, 
                        person_name, 
                        carehome_name, 
                        is_first_search=(search_count == 1)
                    )
                    
                    # Add LinkedIn URL to the person's data
                    updated_data[carehome_index]['leadership'][person_index]['linkedin'] = linkedin_url
                    
                    # Save progress immediately
                    with open('carehomes_leadership_analysis.json', 'w') as f:
                        json.dump(updated_data, f, indent=2)
                    print(f"💾 Saved progress ({search_count}/{total_searches} completed)")
                    
                    # Add delay between searches
                    delay = random.uniform(8, 15)
                    print(f"⏳ Waiting {delay:.1f} seconds...")
                    time.sleep(delay)
                    
                    # Stop after first 5 searches for testing
                    if search_count >= 5:
                        print("\n🛑 Stopping after first 5 searches for testing")
                        break
                
                # Stop after first care home for testing
                if search_count >= 5:
                    break
                    
        finally:
            browser.close()
    
    print(f"\n✅ Search completed! Processed {search_count} people")
    print("Results saved to carehomes_leadership_analysis.json")
    
    # Print summary
    found_profiles = 0
    for carehome in updated_data:
        for person in carehome.get('leadership', []):
            if person.get('linkedin'):
                found_profiles += 1
    
    print(f"📊 Summary: {found_profiles}/{search_count} LinkedIn profiles found")

if __name__ == "__main__":
    main() 