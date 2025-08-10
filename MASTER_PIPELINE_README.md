# Master Care Home Enrichment Pipeline

## 🚀 Overview

This is a comprehensive Python pipeline that combines all enrichment functionality into one unified system. It processes care homes through multiple stages to discover websites, extract leadership data, and update your database.

## 📁 Files

- **`master_enrichment_pipeline.py`** - Main pipeline script
- **`run_enrichment.py`** - Simple wrapper to run the pipeline
- **`critical_carehomes_for_enrichment/`** - Folder with your targeted CSV files

## 🎯 What It Does

### Stage 1: Website Discovery 🌐
- Uses Google Custom Search API to find official care home websites
- Uses OpenAI to analyze search results and select the best website
- Updates the CSV with found website URLs

### Stage 2: Leadership Data Extraction 👥
- Uses Firecrawl to scrape care home websites
- Extracts leadership/management contact information
- Uses OpenAI to structure the data
- Searches for LinkedIn profiles of leadership team
- Updates the CSV with leadership data

### Stage 3: Database Integration 💾 (DISABLED)
- Database integration is disabled by default
- All enriched data is saved to CSV files only
- No database updates are performed

## 🛠️ Setup

### 1. Environment Variables

Create a `.env` file with your API keys:

```bash
# OpenAI API
OPENAI_API_KEY=your_openai_api_key_here

# Google Custom Search API
GOOGLE_API_KEY=your_google_api_key_here
GOOGLE_CSE_ID=your_custom_search_engine_id_here

# Firecrawl API (optional - has default key)
FIRECRAWL_API_KEY=your_firecrawl_api_key_here

# Database (optional - currently disabled)
# DATABASE_URL=your_database_connection_string_here
```

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

## 🚀 Usage

### Option 1: Simple Wrapper (Recommended)

```bash
python run_enrichment.py
```

This will:
1. Check for your critical care homes CSV
2. Ask for confirmation
3. Let you choose how many care homes to process
4. Run the complete pipeline

### Option 2: Direct Pipeline

```bash
# Process all care homes
python master_enrichment_pipeline.py critical_carehomes_for_enrichment/ultimate_priority_high_value_carehomes_missing_decision_makers_and_websites_500.csv

# Process only 10 care homes (for testing)
python master_enrichment_pipeline.py critical_carehomes_for_enrichment/ultimate_priority_high_value_carehomes_missing_decision_makers_and_websites_500.csv --max-entries 10

# Run only website discovery
python master_enrichment_pipeline.py critical_carehomes_for_enrichment/ultimate_priority_high_value_carehomes_missing_decision_makers_and_websites_500.csv --stages website

# Run website and leadership extraction (no database)
python master_enrichment_pipeline.py critical_carehomes_for_enrichment/ultimate_priority_high_value_carehomes_missing_decision_makers_and_websites_500.csv --stages website,leadership
```

## 📊 Output Files

For each run, the pipeline generates:

1. **`*_completed.csv`** - Updated CSV with all enrichment data
2. **`*_enrichment_report.json`** - Detailed report with success rates

### Report Structure

```json
{
  "timestamp": "2024-08-07T22:30:00",
  "input_file": "ultimate_priority_high_value_carehomes_missing_decision_makers_and_websites_500.csv",
  "total_processed": 500,
  "stages": {
    "website_discovery": {
      "processed": 500,
      "found": 350,
      "failed": 150,
      "success_rate": 70.0
    },
    "leadership_extraction": {
      "processed": 350,
      "found": 280,
      "failed": 70,
      "success_rate": 80.0
    },
    "linkedin_discovery": {
      "processed": 840,
      "found": 420,
      "failed": 420,
      "success_rate": 50.0
    }
  }
}
```

## 💰 Cost Estimation

### For 500 Care Homes:

| Stage | API Calls | Cost |
|-------|-----------|------|
| Website Discovery | 500 Google CSE + 500 OpenAI | ~$7.50 |
| Leadership Extraction | 350 Firecrawl + 350 OpenAI | ~$5.25 |
| LinkedIn Discovery | 840 Google CSE + 840 OpenAI | ~$12.60 |
| **Total** | | **~$25.35** |

### For 50 Care Homes (Testing):

| Stage | API Calls | Cost |
|-------|-----------|------|
| Website Discovery | 50 Google CSE + 50 OpenAI | ~$0.75 |
| Leadership Extraction | 35 Firecrawl + 35 OpenAI | ~$0.53 |
| LinkedIn Discovery | 84 Google CSE + 84 OpenAI | ~$1.26 |
| **Total** | | **~$2.54** |

## ⏱️ Time Estimation

- **Website Discovery**: ~1 minute per care home
- **Leadership Extraction**: ~2 minutes per care home
- **Database Integration**: ~30 seconds per care home

**Total for 500 care homes**: ~2-3 hours

## 🔧 Configuration

### Rate Limiting

The pipeline includes built-in rate limiting:
- Google CSE: 1 second delay between requests
- Firecrawl: 2 seconds delay between requests
- OpenAI: No additional delays (handled by API)

### Error Handling

- Failed requests are logged but don't stop the pipeline
- Partial results are saved
- Database updates are transactional

## 📈 Monitoring

The pipeline provides real-time progress updates:

```
🚀 Starting Care Home Enrichment Pipeline
📊 Input file: ultimate_priority_high_value_carehomes_missing_decision_makers_and_websites_500.csv
🎯 Stages: website, leadership, database
============================================================

🌐 STAGE 1: WEBSITE DISCOVERY
==================================================

🔍 Processing 1/500: Sidney Avenue Lodge Residential Care Home
✅ Found website: https://www.greenfieldsresidential.co.uk

🔍 Processing 2/500: The Spires
❌ No website found

👥 STAGE 2: LEADERSHIP DATA EXTRACTION
==================================================

🔍 Processing 1/350: Sidney Avenue Lodge Residential Care Home
✅ Found 3 leadership contacts
```

## 🎯 Recommended Workflow

1. **Test with a small batch first**:
   ```bash
   python master_enrichment_pipeline.py critical_carehomes_for_enrichment/ultimate_priority_high_value_carehomes_missing_decision_makers_and_websites_500.csv --max-entries 10
   ```

2. **Review the results** and check the report

3. **Run the full pipeline**:
   ```bash
   python run_enrichment.py
   ```

4. **Monitor the progress** and check the generated files

## 🔍 Troubleshooting

### Common Issues

1. **API Key Errors**: Check your `.env` file
2. **Rate Limiting**: The pipeline handles this automatically
3. **Database Connection**: Make sure your database URL is correct
4. **CSV Not Found**: Run the SQL queries first to generate the CSV files

### Debug Mode

Add `--debug` to see more detailed output:

```bash
python master_enrichment_pipeline.py your_file.csv --debug
```

## 📞 Support

If you encounter issues:

1. Check the error messages in the console
2. Review the enrichment report JSON file
3. Verify your API keys and database connection
4. Try with a smaller batch first

## 🎉 Success!

When the pipeline completes successfully, you'll have:

- ✅ Updated CSV with website URLs and leadership data
- ✅ Enriched CSV with website URLs and leadership data
- ✅ Detailed report of success rates
- ✅ LinkedIn profiles for key decision makers
- ✅ No database updates performed

Your care home database will be significantly enriched with high-quality contact information! 