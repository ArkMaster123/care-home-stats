#!/usr/bin/env python3
"""
Debug script to test Google Search API
"""

import os
import requests
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Get API keys
GOOGLE_API_KEY = os.getenv('GOOGLE_SEARCH_API_KEY')
GOOGLE_CSE_ID = os.getenv('GOOGLE_SEARCH_ENGINE_ID')

print(f"🔑 Google API Key: {GOOGLE_API_KEY[:20]}..." if GOOGLE_API_KEY else "❌ No API key found")
print(f"🔑 Google CSE ID: {GOOGLE_CSE_ID}" if GOOGLE_CSE_ID else "❌ No CSE ID found")

def test_google_search(care_home_name: str, company_name: str):
    """Test Google Search API directly"""
    try:
        # Build search query
        query = f'"{care_home_name}" "{company_name}" official website'
        print(f"\n🔍 Testing search query: {query}")
        
        # Make API request
        url = "https://www.googleapis.com/customsearch/v1"
        params = {
            'key': GOOGLE_API_KEY,
            'cx': GOOGLE_CSE_ID,
            'q': query,
            'num': 5
        }
        
        print(f"🌐 Making request to: {url}")
        print(f"📋 Parameters: {params}")
        
        response = requests.get(url, params=params)
        print(f"📊 Response status: {response.status_code}")
        
        if response.status_code != 200:
            print(f"❌ Error response: {response.text}")
            return
        
        data = response.json()
        print(f"📊 Response data: {data}")
        
        items = data.get('items', [])
        print(f"📋 Found {len(items)} search results")
        
        for i, item in enumerate(items, 1):
            title = item.get('title', '')
            url = item.get('link', '')
            snippet = item.get('snippet', '')
            print(f"\n{i}. Title: {title}")
            print(f"   URL: {url}")
            print(f"   Snippet: {snippet[:100]}...")
        
    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    # Test with the care homes from your CSV
    test_cases = [
        ("Sidney Avenue Lodge Residential Care Home", "AEGIS RESIDENTIAL CARE HOMES LIMITED"),
        ("The Spires", "BARCHESTER HEALTHCARE LIMITED"),
        ("Brentwood Arches Care Home", "WILLOWBROOK HEALTHCARE DEBTCO LIMITED")
    ]
    
    for care_home_name, company_name in test_cases:
        print(f"\n{'='*60}")
        print(f"🏠 Testing: {care_home_name}")
        print(f"🏢 Company: {company_name}")
        test_google_search(care_home_name, company_name) 