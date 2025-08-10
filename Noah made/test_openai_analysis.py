#!/usr/bin/env python3
"""
Test script to debug OpenAI analysis
"""

import os
import openai
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Configure OpenAI
openai.api_key = os.getenv('OPENAI_API_KEY')

def test_openai_analysis():
    """Test OpenAI analysis with sample search results"""
    
    # Sample search results from our test
    search_results = [
        {
            'title': 'Fairfield Care & Nursing Home near Hitchin - Country Court',
            'link': 'https://www.countrycourtcare.co/our-homes/fairfield-manor-care-home/',
            'snippet': 'Fairfield Manor Care & Nursing Home near Hitchin, offers a full range of care services, including nursing care...'
        },
        {
            'title': 'Fairfield Manor Care and Nursing Home - Care Quality Commission',
            'link': 'https://www.cqc.org.uk/location/1-17708769137',
            'snippet': 'Fairfield Manor Care and Nursing Home, Baycroft Fairfield, Hitchin Road, Fairfield...'
        }
    ]
    
    # Prepare results text
    results_text = []
    for i, result in enumerate(search_results, 1):
        title = result.get('title', '')
        url = result.get('link', '')
        snippet = result.get('snippet', '')
        results_text.append(f"{i}. Title: {title}\n   URL: {url}\n   Description: {snippet}\n")
    
    # Create prompt
    prompt = f"""
You are analyzing search results to find the official website of a UK care home.

Care Home Name: Fairfield Manor Care and Nursing Home
Company/Owner: AEGIS RESIDENTIAL CARE HOMES LIMITED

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
    
    print("🤖 Testing OpenAI Analysis")
    print("=" * 50)
    print(f"📝 Prompt: {prompt}")
    print("\n" + "=" * 50)
    
    try:
        response = openai.ChatCompletion.create(
            model="gpt-4o-mini",
            messages=[{"role": "user", "content": prompt}],
            max_tokens=100,
            temperature=0.1
        )
        
        result = response.choices[0].message.content.strip()
        print(f"🤖 OpenAI Response: {result}")
        
    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    test_openai_analysis() 