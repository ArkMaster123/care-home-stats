#!/usr/bin/env python3
"""
Test script for the specific care home mentioned by user
"""

import os
import requests
import openai
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Configure OpenAI
openai.api_key = os.getenv('OPENAI_API_KEY')

# Get API keys
GOOGLE_API_KEY = os.getenv('GOOGLE_SEARCH_API_KEY')
GOOGLE_CSE_ID = os.getenv('GOOGLE_SEARCH_ENGINE_ID')

def test_specific_carehome():
    """Test the specific care home mentioned by user"""
    
    # Test with the care home you mentioned
    care_home_name = "Fairfield Manor Care and Nursing Home"
    company_name = "AEGIS RESIDENTIAL CARE HOMES LIMITED"
    
    print(f"🏠 Testing: {care_home_name}")
    print(f"🏢 Company: {company_name}")
    
    # Try different search strategies
    search_queries = [
        f'"{care_home_name}" official website',
        f'"{care_home_name}"',
        f'Fairfield Manor Care Home',
        f'Fairfield Manor official website',
        f'"{company_name}" Fairfield Manor'
    ]
    
    for i, query in enumerate(search_queries, 1):
        print(f"\n🔍 Strategy {i}: {query}")
        
        # Make API request
        url = "https://www.googleapis.com/customsearch/v1"
        params = {
            'key': GOOGLE_API_KEY,
            'cx': GOOGLE_CSE_ID,
            'q': query,
            'num': 5
        }
        
        response = requests.get(url, params=params)
        
        if response.status_code == 200:
            data = response.json()
            items = data.get('items', [])
            
            print(f"📊 Found {len(items)} results")
            
            for j, item in enumerate(items, 1):
                title = item.get('title', '')
                url = item.get('link', '')
                snippet = item.get('snippet', '')
                print(f"\n{j}. Title: {title}")
                print(f"   URL: {url}")
                print(f"   Snippet: {snippet[:100]}...")
        else:
            print(f"❌ Error: {response.status_code}")

if __name__ == "__main__":
    test_specific_carehome() 