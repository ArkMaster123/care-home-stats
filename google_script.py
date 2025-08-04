from patchright.sync_api import sync_playwright
import pandas as pd
import time
import re
import random

def search_carehome_website(page, carehome_name, local_authority, company_name, is_first_search=False):
    # Set realistic user agent and viewport
    page.set_viewport_size({"width": 1920, "height": 1080})
    
    # Add random mouse movements to appear human
    page.mouse.move(random.randint(100, 800), random.randint(100, 600))
    
    # Navigate to Google
    print(f"Searching for: {carehome_name}")
    page.goto('https://www.google.com')
    
    # Random delay with human-like timing
    time.sleep(random.uniform(2, 4))  # Random delay 2-4 seconds
    
    # Find and fill the search box with better selectors
    try:
        search_box = page.locator('textarea[name="q"], input[name="q"]').first
    except:
        search_box = page.locator('xpath=/html/body/div[2]/div[4]/form/div[1]/div[1]/div[1]/div[1]/div[2]/textarea')
    
    # Click on search box first to focus
    search_box.click()
    time.sleep(random.uniform(0.5, 1.5))
    
    # Clear any existing text
    search_box.fill("")
    time.sleep(random.uniform(0.2, 0.5))
    
    # Type like a human (with small delays between characters)
    search_text = f"{carehome_name} in {local_authority} by {company_name} in uk official website"
    for char in search_text:
        search_box.type(char)
        time.sleep(random.uniform(0.05, 0.15))  # Random typing delay
    
    time.sleep(random.uniform(1, 2))  # Pause before pressing Enter
    
    # Press Enter instead of clicking search button
    search_box.press('Enter')
    
    # Add random mouse movement after search
    page.mouse.move(random.randint(100, 800), random.randint(100, 600))
    
    # Wait for user to verify they're human (after entering search)
    if is_first_search:  # Only on first search
        print("🔍 Search entered! Please verify you're human and press Enter to continue...")
        input("Press Enter when ready to start automated searches...")
    
    time.sleep(random.uniform(3, 5))  # Random delay 3-5 seconds
    
    # Look for website URLs in search results
    try:
        # Wait for user input before proceeding to get cites (only on first search)
        if is_first_search:
            print("🔍 Ready to extract URLs from search results. Press Enter to continue...")
            input("Press Enter to proceed with URL extraction...")
        
        # Get all search result URLs using CSS selectors
        search_results = page.locator('#rso')
        
        if search_results.count() > 0:
            # Get URLs from cite elements first
            cite_elements = page.locator('cite')
            urls = []
            
            for i in range(cite_elements.count()):
                try:
                    url = cite_elements.nth(i).inner_text()
                    # Clean up the URL and check if it's valid
                    if url and url.strip():
                        # Remove any extra text after the domain
                        if ' › ' in url:
                            url = url.split(' › ')[0]
                        
                        # Skip Google and all directory sites
                        excluded_sites = [
                            "google.com",
                            "carehomes.co.uk",
                            "carehome.co.uk",
                            "nhs.uk",
                            "cqc.org.uk",
                            "carechoices.co.uk",
                            "healthcarehomes.co.uk",
                            "kyn.co.uk",
                            "carehomes-uk.com",
                            "care-home-directory.co.uk",
                            "autumna.co.uk",
                            "lottie.org",
                            "ukhomecaredirectory.co.uk",
                            "nursing-home-directory.co.uk",
                            "careengland.org.uk",
                            "trustedcare.co.uk",
                            "elder.org",
                            "housingcare.org",
                            "carehome.org.uk",
                            "dirjournal.com",
                            "find-and-update.company-information.service.gov.uk"
                        ]
                        
                        # Check if URL contains any excluded site
                        is_excluded = any(excluded_site in url for excluded_site in excluded_sites)
                        
                        if not is_excluded:
                            
                            # Add https:// if not present
                            if not url.startswith('http'):
                                url = 'https://' + url
                            
                            urls.append(url)
                            print(f"Found valid URL: {url}")
                except Exception as e:
                    print(f"Error processing cite {i}: {e}")
                    continue
            
            if urls:
                # Return the first valid URL
                website_url = urls[0]
                print(f"Selected website: {website_url}")
                return website_url
            else:
                print("No valid website found in cite elements")
                return None
        else:
            print("No search results found")
            return None
            
    except Exception as e:
        print(f"Error clicking website link: {e}")
        return None

def main():
    # Read the care homes CSV file
    df = pd.read_csv('1000-carehomes-z.csv')
    
    # Create a new simplified dataframe with just the columns we need
    new_df = pd.DataFrame({
        'name': df['name'],
        'website': '',  # Will be filled by the script
        'local_authority': df['local_authority'],
        'company_name': df['company_name']
    })
    
    with sync_playwright() as playwright:
        # Create browser once and reuse it
        browser = playwright.chromium.launch_persistent_context(
            user_data_dir="/Users/zulekhaimtiaz/playwright",
            channel="chrome",
            headless=False,
            no_viewport=True,
            args=[
                '--disable-blink-features=AutomationControlled',
                '--disable-web-security',
                '--disable-features=VizDisplayCompositor',
                '--no-sandbox',
                '--disable-dev-shm-usage',
                '--disable-gpu',
                '--disable-extensions',
                '--disable-plugins',
                '--disable-images',
                '--disable-javascript',
                '--disable-background-timer-throttling',
                '--disable-backgrounding-occluded-windows',
                '--disable-renderer-backgrounding',
                '--disable-field-trial-config',
                '--disable-ipc-flooding-protection',
                '--disable-background-networking',
                '--disable-default-apps',
                '--disable-sync',
                '--disable-translate',
                '--hide-scrollbars',
                '--mute-audio',
                '--no-first-run',
                '--disable-background-mode',
                '--disable-component-extensions-with-background-pages',
                '--disable-default-apps',
                '--disable-extensions-except',
                '--disable-sync',
                '--disable-translate',
                '--no-default-browser-check',
                '--no-first-run',
                '--disable-default-apps',
                '--disable-extensions',
                '--disable-plugins',
                '--disable-images',
                '--disable-javascript',
                '--disable-background-timer-throttling',
                '--disable-backgrounding-occluded-windows',
                '--disable-renderer-backgrounding',
                '--disable-field-trial-config',
                '--disable-ipc-flooding-protection',
                '--disable-background-networking',
                '--disable-default-apps',
                '--disable-sync',
                '--disable-translate',
                '--hide-scrollbars',
                '--mute-audio',
                '--no-first-run',
                '--disable-background-mode',
                '--disable-component-extensions-with-background-pages',
                '--disable-default-apps',
                '--disable-extensions-except',
                '--disable-sync',
                '--disable-translate',
                '--no-default-browser-check',
                '--no-first-run'
            ]
        )
        
        page = browser.new_page()
        
        # Set up stealth mode
        page.add_init_script("""
            Object.defineProperty(navigator, 'webdriver', {
                get: () => undefined,
            });
            Object.defineProperty(navigator, 'plugins', {
                get: () => [1, 2, 3, 4, 5],
            });
            Object.defineProperty(navigator, 'languages', {
                get: () => ['en-US', 'en'],
            });
            window.chrome = {
                runtime: {},
            };
        """)
        
        try:
            for index, row in df.iterrows():
                carehome_name = row['name']
                
                print(f"\nProcessing {index + 1}/{len(df)}: {carehome_name}")
                
                # Search for the website using the same page instance
                found_website = search_carehome_website(page, carehome_name, row['local_authority'], row['company_name'], is_first_search=(index == 0))
                
                if found_website:
                    new_df.at[index, 'website'] = found_website
                    # Save immediately after finding a website
                    new_df.to_csv('carehomes_websites.csv', index=False)
                    print(f"✅ Saved website for {carehome_name}: {found_website}")
                else:
                    print(f"❌ No website found for {carehome_name}")
                
                # Add a longer, random delay between searches to be respectful
                delay = random.uniform(15, 30)  # Increased delay to avoid detection
                print(f"⏳ Waiting {delay:.1f} seconds before next search...")
                time.sleep(delay)
                
                # Add random mouse movements between searches
                page.mouse.move(random.randint(100, 800), random.randint(100, 600))
                time.sleep(random.uniform(1, 3))
                
                # Stop after first 10 care homes for testing
                if index >= 9:  # 0-9 = first 10 care homes
                    print("\n🛑 Stopping after first 10 care homes for testing")
                    break
        finally:
            browser.close()
    
    print("\nSearch completed! Results saved to carehomes_websites.csv")

if __name__ == "__main__":
    main() 