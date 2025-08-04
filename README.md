# CareScrope Email Extractor

A comprehensive tool for extracting care home data, finding websites, scraping leadership information, and searching for LinkedIn profiles using Google Search API, OpenAI, and Firecrawl.

## 🚀 Features

### **1. Care Home Website Search**

- Uses Google Search API to find official care home websites
- Analyzes search results with OpenAI to identify the best matches
- Saves results to CSV files for further processing

### **2. Leadership LinkedIn Profile Search**

- Searches for LinkedIn profiles of care home leadership
- Uses OpenAI to verify and choose the best profile matches
- Collects all potential profiles and lets AI choose the best one
- Includes rate limiting and error handling

### **3. Database Sync**

- Syncs care home websites between CSV files and PostgreSQL database
- Maps database columns: `name`, `provider_name`, `website`
- Handles missing data and conflicts intelligently

### **4. Firecrawl Leadership Scraping**

- Scrapes care home websites using Firecrawl
- Extracts leadership and management information
- Uses OpenAI to analyze and structure the data
- Includes rate limiting (10 requests/minute)

## 📋 Prerequisites

### **Required APIs:**

1. **Google Search API** - For finding websites and LinkedIn profiles
2. **OpenAI API** - For content analysis and verification
3. **Firecrawl API** - For website scraping (optional)

### **Required Software:**

- Python 3.8+
- PostgreSQL (for database sync feature)

## 🔧 Setup Instructions

### **1. Install Dependencies**

```bash
pip install -r requirements.txt
```

### **2. Environment Variables**

Create a `.env` file in the project root:

```env
# Google Search API
GOOGLE_SEARCH_API_KEY=your_google_search_api_key_here
GOOGLE_SEARCH_ENGINE_ID=your_custom_search_engine_id_here

# OpenAI API
OPENAI_API_KEY=your_openai_api_key_here

# Firecrawl API (optional)
FIRECRAWL_API_KEY=fc-6d9301e0ab1b46b8a58f146d587a644f

# Database (for sync feature)
DB_HOST=localhost
DB_PORT=5432
DB_NAME=postgres
DB_USER=postgres
DB_PASSWORD=your_database_password

# Processing limits
MAX_ENTRIES=10
MAX_LINKEDIN_SEARCHES=50
```

### **3. API Setup**

#### **Google Search API:**

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Enable Custom Search API
3. Create credentials (API Key)
4. Create a custom search engine at [https://cse.google.com/](https://cse.google.com/)
5. Add your API key and search engine ID to `.env`

#### **OpenAI API:**

1. Sign up at [OpenAI](https://platform.openai.com/)
2. Get your API key
3. Add to `.env` file

#### **Firecrawl API:**

1. Sign up at [Firecrawl](https://firecrawl.dev/)
2. Get your API key
3. Add to `.env` file (optional)

## 📁 Input Files

### **CSV File Format:**

Your CSV file should contain these columns:

- `name` - Care home name
- `company_name` - Company/provider name
- `website` - Website URL (can be empty)
- `local_authority` - Local authority area
- `email` - Contact email (optional)

### **Example CSV:**

```csv
name,company_name,website,local_authority,email
Parkside Care Home,BUPA CARE HOMES LIMITED,https://www.bupa.co.uk,Reading,
Park House Care Home,ELLISON DALES LIMITED,,Cheshire East,
```

## 🎯 Usage

### **Running the Script:**

```bash
python main.py
```

### **Interactive Menu:**

The script will show you available CSV files and ask you to select one, then present these options:

1. **Search for care home websites** - Find official websites
2. **Search for leadership LinkedIn profiles** - Find and verify LinkedIn profiles
3. **Sync websites with database** - Sync CSV with PostgreSQL database
4. **Scrape leadership with Firecrawl** - Scrape websites for leadership info
5. **Exit**

### **Option 1: Website Search**

- Searches for official care home websites
- Uses Google Search API with OpenAI verification
- Saves results to `carehomes_websites_api.csv`

### **Option 2: LinkedIn Profile Search**

- Searches for LinkedIn profiles of leadership
- Collects all potential profiles
- Uses OpenAI to choose the best match
- Updates `carehomes_leadership_analysis.json`

### **Option 3: Database Sync**

- Syncs websites between CSV and PostgreSQL database
- Maps columns: `name`, `provider_name`, `website`
- Handles conflicts and missing data

### **Option 4: Firecrawl Leadership Scraping**

- Scrapes care home websites for leadership information
- Uses OpenAI to extract and structure data
- Rate limited to 10 requests/minute
- Saves to `carehomes_leadership_analysis.json`

## 📊 Output Files

### **Generated Files:**

- `carehomes_websites_api.csv` - Care home websites found
- `carehomes_leadership_analysis.json` - Leadership data with LinkedIn profiles
- `leadership_linkedin_results.csv` - LinkedIn search results

### **JSON Structure:**

```json
[
  {
    "name": "Care Home Name",
    "website": "https://example.com",
    "leadership": [
      {
        "name": "John Doe",
        "title": "Manager",
        "email": "john@example.com",
        "phone": "01234 567890",
        "linkedin": "https://linkedin.com/in/johndoe",
        "source": "https://example.com/team"
      }
    ],
    "general_contact_email": "info@example.com"
  }
]
```

## 🔍 Advanced Features

### **Rate Limiting:**

- Google Search API: Automatic delays between requests
- Firecrawl: 10 requests/minute limit
- LinkedIn search: 5-10 second delays between people

### **Error Handling:**

- SSL certificate errors
- Connection timeouts
- Rate limiting detection
- Invalid JSON responses

### **Verification:**

- OpenAI verifies LinkedIn profile matches
- Compares multiple profiles to find best match
- Provides confidence levels and reasoning

## 🛠️ Troubleshooting

### **Common Issues:**

1. **403 Forbidden Error:**

   - Check your API key and search engine ID
   - Verify API quotas and billing
   - Wait for rate limits to reset

2. **SSL Certificate Errors:**

   - The script handles these automatically
   - Adds delays between requests

3. **No Results Found:**

   - Check your search queries
   - Verify API credentials
   - Try different search terms

4. **Database Connection Issues:**
   - Verify PostgreSQL is running
   - Check database credentials in `.env`
   - Ensure database table exists

### **Debug Mode:**

The script includes extensive logging to help debug issues:

- API response status codes
- Search query details
- OpenAI verification reasoning
- Rate limiting information

## 📈 Performance Tips

1. **Start Small:** Use `MAX_ENTRIES=5` for testing
2. **Monitor API Usage:** Check your API quotas regularly
3. **Use Rate Limiting:** The script includes automatic delays
4. **Verify Results:** Check output files for accuracy

## 🤝 Contributing

Feel free to submit issues and enhancement requests!

## 📄 License

This project is for educational and research purposes.
