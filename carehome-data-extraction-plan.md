# Carehome Data Extraction Pipeline: Analysis & Cost Planning

## Overview

This document outlines the complete data extraction pipeline for enriching carehome databases with website URLs and leadership information. The system consists of multiple scripts that can be chained together to process carehomes from basic CSV data to enriched leadership profiles.

## Script Analysis

### 1. `main.py` - Orchestrator Script
**Purpose**: Interactive runner that coordinates the entire pipeline
**Options**:
- **Option 1**: `process_carehomes_with_api` - Find official websites using Google Custom Search API
- **Option 2**: `process_leadership_linkedin` - Search for LinkedIn profiles of leadership team
- **Option 3**: `sync_websites_with_database` - Update database with found website URLs

### 2. `google_script.py` - Website Discovery
**Purpose**: Uses Google Custom Search API to find official carehome websites
**Input**: Carehome names from CSV
**Output**: `carehomes_websites_api.csv` with website URLs
**Process**: 
- Searches for each carehome name + "official website"
- Uses OpenAI to select the best result from search results
- Validates URLs are actual carehome websites

### 3. `linkedin.py` - Leadership Profile Discovery
**Purpose**: Finds LinkedIn profiles for carehome leadership team members
**Input**: Leadership data from `carehomes_leadership_analysis.json`
**Output**: Updated JSON with LinkedIn profile URLs
**Process**:
- Searches Google CSE for each leader's name + "LinkedIn"
- Uses OpenAI to verify and select the correct LinkedIn profile
- Updates the JSON with found profile URLs

### 4. `firecrawl_analysis.py` - Website Scraping & Analysis
**Purpose**: Scrapes carehome websites to extract leadership information
**Input**: Website URLs from previous steps
**Output**: Leadership data in `carehomes_leadership_analysis.json`
**Process**:
- Scrapes team/about pages from carehome websites
- Uses OpenAI to extract and structure leadership information
- Identifies roles, names, and contact details

### 5. `utils.py` - Shared Utilities
**Purpose**: Common functions for data processing and API interactions
**Features**:
- Database connection management
- CSV/JSON file handling
- API rate limiting and error handling
- Data validation and cleaning

## Cost Analysis & Rate Limits

### Unit Prices and Limits (by Provider)

| Provider | Unit ("credit") | Price | Daily Limits | Notes |
|----------|----------------:|------:|-------------:|-------|
| **Google Programmable Search JSON API** | 1 query | $0.005 | 100 free/day, 10,000 paid/day | $5 per 1,000 queries (after free tier) |
| **OpenAI gpt-4o-mini** | 1k input tokens | $0.00015 | None | $0.15 per 1M input tokens |
| **OpenAI gpt-4o-mini** | 1k output tokens | $0.0006 | None | $0.60 per 1M output tokens |
| **Firecrawl API** | 1 request | $0.00 | 50,500 credits available | FREE with available credits |

### Cost Breakdown by Pipeline Stage

#### Stage 1: Website Discovery (API Path)
**Process**: Find official websites for N carehomes

| Component | Credits per Carehome | Total Credits (N=200) | Cost |
|-----------|---------------------:|----------------------:|------:|
| Google CSE queries | 3 | 600 | $3.00 |
| OpenAI classification | 0.5k tokens | 100k tokens | $0.015 |
| **Subtotal** | | | **$3.02** |

#### Stage 2: Leadership Scraping
**Process**: Scrape P team pages per website, extract leadership data

| Component | Credits per Website | Total Credits (N=200) | Cost |
|-----------|-------------------:|----------------------:|------:|
| Firecrawl requests | 3 | 600 | $0.00 (FREE with credits) |
| OpenAI extraction | 2k tokens | 400k tokens | $0.06 |
| **Subtotal** | | | **$0.06** |

#### Stage 3: LinkedIn Profile Discovery
**Process**: Find LinkedIn profiles for leadership team members

| Component | Credits per Leader | Total Credits (N=200, P=3) | Cost |
|-----------|-------------------:|----------------------------:|------:|
| Google CSE queries | 2 | 1,200 | $6.00 |
| OpenAI verification | 0.3k tokens | 180k tokens | $0.027 |
| **Subtotal** | | | **$6.03** |

### Total Pipeline Cost (Example: 200 carehomes)

| Stage | Description | Cost |
|-------|-------------|------:|
| 1 | Website Discovery | $3.02 |
| 2 | Leadership Scraping | $0.06 |
| 3 | LinkedIn Discovery | $6.03 |
| **Total** | | **$9.11** |

**Cost per carehome**: $0.046

## Chaining Plan

### Phase 1: Website Discovery
```bash
# Run website discovery for your CSV
python main.py
# Select Option 1: process_carehomes_with_api
# Input: 1000-carehomes-z.csv or carehomes_websites_200.csv
# Output: carehomes_websites_api.csv
```

### Phase 2: Leadership Data Extraction
```bash
# Run Firecrawl analysis on discovered websites
python firecrawl_analysis.py
# Input: carehomes_websites_api.csv
# Output: carehomes_leadership_analysis.json
```

### Phase 3: LinkedIn Profile Discovery
```bash
# Find LinkedIn profiles for leadership team
python main.py
# Select Option 2: process_leadership_linkedin
# Input: carehomes_leadership_analysis.json
# Output: Updated JSON with LinkedIn URLs
```

### Phase 4: Database Integration
```bash
# Sync results with your database
python main.py
# Select Option 3: sync_websites_with_database
# Input: carehomes_websites_api.csv
# Output: Updated database records
```

## Rate Limiting Considerations

### Google Custom Search API
- **Limit**: 10,000 queries per day
- **Strategy**: Process in batches of 1,000 carehomes per day
- **Cost**: $5 per 1,000 queries

### OpenAI API
- **Limit**: No daily limit, but rate limits apply
- **Strategy**: Implement exponential backoff for rate limit errors
- **Cost**: $0.15 per 1M input tokens, $0.60 per 1M output tokens

### Firecrawl API
- **Limit**: 50,500 credits available (FREE)
- **Strategy**: Process up to 16,833 carehomes (50,500 ÷ 3 requests per site)
- **Cost**: $0.00 (FREE with available credits)

## Scalability Considerations

### For 1,000 Carehomes
- **Total Cost**: ~$45.55
- **Processing Time**: 3-5 days (due to rate limits)
- **Daily Limits**: 1,000 websites/day, 1,000 LinkedIn searches/day

### For 10,000 Carehomes
- **Total Cost**: ~$455.50
- **Processing Time**: 10-15 days
- **Considerations**: May need to upgrade API quotas

### For 16,833 Carehomes (Maximum with Firecrawl credits)
- **Total Cost**: ~$245.25
- **Processing Time**: 17-20 days
- **Firecrawl credits**: All 50,500 credits used

## Error Handling & Data Quality

### Common Issues
1. **Invalid websites**: Some carehomes may not have websites
2. **Rate limiting**: APIs may throttle requests
3. **Data quality**: Leadership information may be incomplete
4. **LinkedIn matching**: Names may not be unique

### Mitigation Strategies
- Implement retry logic with exponential backoff
- Use fuzzy matching for name comparisons
- Validate URLs before processing
- Store partial results and resume from failures

## Environment Setup

### Required Environment Variables
```bash
GOOGLE_API_KEY=your_google_cse_api_key
GOOGLE_CSE_ID=your_custom_search_engine_id
OPENAI_API_KEY=your_openai_api_key
FIRECRAWL_API_KEY=your_firecrawl_api_key
DATABASE_URL=your_database_connection_string
```

### Installation
```bash
pip install -r requirements.txt
```

## Monitoring & Optimization

### Cost Monitoring
- Track API usage in real-time
- Set up alerts for approaching rate limits
- Monitor success rates for each stage

### Performance Optimization
- Batch API calls where possible
- Cache results to avoid duplicate requests
- Use async processing for I/O operations
- Implement proper error handling and retries

## Next Steps

1. **Set up environment variables** with your API keys
2. **Test with a small batch** (10-20 carehomes) to validate the pipeline
3. **Monitor costs** during the test run
4. **Scale up gradually** based on results and budget
5. **Implement monitoring** to track progress and costs

## Budget Planning Template

| Scale | Carehomes | Estimated Cost | Processing Time | Daily Cost |
|-------|-----------|---------------:|----------------:|-----------:|
| Small | 200 | $9.11 | 1 day | $9.11 |
| Medium | 1,000 | $45.55 | 3-5 days | $9-15 |
| Large | 10,000 | $455.50 | 10-15 days | $30-45 |
| Maximum | 16,833 | $245.25 | 17-20 days | $12-15 |

*Note: Costs are estimates based on current API pricing. Firecrawl costs are $0.00 due to available 50,500 credits. Actual costs may vary based on data quality and API usage patterns.* 