# Critical Care Homes for Enrichment

This folder contains targeted CSV files of care homes that need enrichment based on the analysis from `carehome-contact-analysis.md`.

## 📊 Files Overview

### 1. `all_carehomes_needing_enrichment_8630.csv` - 8,630 care homes
**Purpose**: All care homes needing any type of enrichment (decision makers, websites, emails, local contacts)

**Criteria**:
- Missing decision makers (contact_names_data is NULL, empty, or 'null')
- Missing websites (website is NULL or empty)
- Individual carehomes missing emails (care_group_id IS NULL AND email issues)
- Care group homes needing local contact discovery (care_group_id IS NOT NULL AND email issues)

**Use case**: Complete database enrichment pipeline

### 2. `high_value_targets_missing_decision_makers_and_websites_117.csv` - 117 care homes
**Purpose**: High-value targets missing BOTH decision makers AND websites

**Criteria**:
- Missing decision makers AND missing websites
- Good scores (overall_score >= 60) OR high revenue (annual_revenue >= 1,000,000)
- Ordered by overall_score, annual_revenue, beds

**Use case**: Focused enrichment for high-value targets

### 3. `ultimate_priority_high_value_carehomes_missing_decision_makers_and_websites_500.csv` - 500 care homes
**Purpose**: ULTIMATE PRIORITY targets with highest ROI potential

**Criteria**:
- Missing decision makers AND missing websites
- High value targets: good scores (overall_score >= 70) OR high revenue (annual_revenue >= 2,000,000) OR good CQC ratings OR high occupancy (>= 80%)
- Must have phone contact for validation
- Ordered by overall_score, annual_revenue, CQC rating, occupancy rate

**Use case**: **RECOMMENDED for enrichment pipeline** - highest value targets

## 🗄️ SQL Queries Used

### Query 1: All Care Homes Needing Enrichment (8,630 care homes)

```sql
COPY (
SELECT 
    ch.id,
    ch.name,
    ch.address,
    ch.postcode,
    ch.phone,
    ch.email,
    ch.website,
    ch.provider_name,
    ch.company_name,
    ch.care_group_id,
    CASE 
        WHEN ch.care_group_id IS NOT NULL THEN 'CARE_GROUP'
        ELSE 'INDIVIDUAL'
    END as ownership_type,
    CASE 
        WHEN ch.website IS NOT NULL AND ch.website != '' THEN true
        ELSE false
    END as has_website,
    CASE 
        WHEN ch.email IS NOT NULL AND ch.email != '' AND ch.email != 'No emails found' THEN true
        ELSE false
    END as has_email,
    CASE 
        WHEN ch.phone IS NOT NULL AND ch.phone != '' THEN true
        ELSE false
    END as has_phone,
    CASE 
        WHEN ch.contact_names_data IS NOT NULL AND ch.contact_names_data != '[]' AND ch.contact_names_data != 'null' THEN true
        ELSE false
    END as has_decision_makers,
    'PRIORITY_1' as priority,
    'DECISION_MAKER_DISCOVERY' as category
FROM care_homes ch
WHERE 
    -- Missing decision makers (8,749 carehomes from analysis)
    (ch.contact_names_data IS NULL OR ch.contact_names_data = '[]' OR ch.contact_names_data = 'null')
    OR
    -- Missing websites (6,373 carehomes from analysis)
    (ch.website IS NULL OR ch.website = '')
    OR
    -- Individual carehomes missing emails (1,962 carehomes from analysis)
    (ch.care_group_id IS NULL AND (ch.email IS NULL OR ch.email = '' OR ch.email = 'No emails found'))
    OR
    -- Care group homes that need local contact discovery (11,217 carehomes from analysis)
    (ch.care_group_id IS NOT NULL AND (ch.email IS NULL OR ch.email = '' OR ch.email = 'No emails found'))
ORDER BY 
    CASE 
        WHEN ch.contact_names_data IS NULL OR ch.contact_names_data = '[]' OR ch.contact_names_data = 'null' THEN 1
        ELSE 2
    END,
    ch.overall_score DESC NULLS LAST
) TO STDOUT WITH CSV HEADER;
```

### Query 2: High Value Targets Missing Decision Makers and Websites (117 care homes)

```sql
COPY (
SELECT 
    ch.id,
    ch.name,
    ch.address,
    ch.postcode,
    ch.phone,
    ch.email,
    ch.website,
    ch.provider_name,
    ch.company_name,
    ch.care_group_id,
    CASE 
        WHEN ch.care_group_id IS NOT NULL THEN 'CARE_GROUP'
        ELSE 'INDIVIDUAL'
    END as ownership_type,
    CASE 
        WHEN ch.website IS NOT NULL AND ch.website != '' THEN true
        ELSE false
    END as has_website,
    CASE 
        WHEN ch.email IS NOT NULL AND ch.email != '' AND ch.email != 'No emails found' THEN true
        ELSE false
    END as has_email,
    CASE 
        WHEN ch.phone IS NOT NULL AND ch.phone != '' THEN true
        ELSE false
    END as has_phone,
    CASE 
        WHEN ch.contact_names_data IS NOT NULL AND ch.contact_names_data != '[]' AND ch.contact_names_data != 'null' THEN true
        ELSE false
    END as has_decision_makers,
    'PRIORITY_1' as priority,
    'DECISION_MAKER_DISCOVERY' as category,
    ch.overall_score,
    ch.annual_revenue,
    ch.beds
FROM care_homes ch
WHERE 
    -- HIGHEST PRIORITY: Missing decision makers AND missing websites (most critical)
    (ch.contact_names_data IS NULL OR ch.contact_names_data = '[]' OR ch.contact_names_data = 'null')
    AND
    (ch.website IS NULL OR ch.website = '')
    AND
    -- Only care homes with good scores or revenue (high value targets)
    (ch.overall_score >= 60 OR ch.annual_revenue >= 1000000)
ORDER BY 
    ch.overall_score DESC NULLS LAST,
    ch.annual_revenue DESC NULLS LAST,
    ch.beds DESC NULLS LAST
LIMIT 2000
) TO STDOUT WITH CSV HEADER;
```

### Query 3: Ultimate Priority High Value Care Homes (500 care homes)

```sql
COPY (
SELECT 
    ch.id,
    ch.name,
    ch.address,
    ch.postcode,
    ch.phone,
    ch.email,
    ch.website,
    ch.provider_name,
    ch.company_name,
    ch.care_group_id,
    CASE 
        WHEN ch.care_group_id IS NOT NULL THEN 'CARE_GROUP'
        ELSE 'INDIVIDUAL'
    END as ownership_type,
    CASE 
        WHEN ch.website IS NOT NULL AND ch.website != '' THEN true
        ELSE false
    END as has_website,
    CASE 
        WHEN ch.email IS NOT NULL AND ch.email != '' AND ch.email != 'No emails found' THEN true
        ELSE false
    END as has_email,
    CASE 
        WHEN ch.phone IS NOT NULL AND ch.phone != '' THEN true
        ELSE false
    END as has_phone,
    CASE 
        WHEN ch.contact_names_data IS NOT NULL AND ch.contact_names_data != '[]' AND ch.contact_names_data != 'null' THEN true
        ELSE false
    END as has_decision_makers,
    'PRIORITY_1' as priority,
    'DECISION_MAKER_DISCOVERY' as category,
    ch.overall_score,
    ch.annual_revenue,
    ch.beds,
    ch.cqc_rating,
    ch.occupancy_rate
FROM care_homes ch
WHERE 
    -- ULTIMATE PRIORITY: Missing decision makers AND missing websites
    (ch.contact_names_data IS NULL OR ch.contact_names_data = '[]' OR ch.contact_names_data = 'null')
    AND
    (ch.website IS NULL OR ch.website = '')
    AND
    -- High value targets: good scores, revenue, or CQC ratings
    (
        ch.overall_score >= 70 
        OR ch.annual_revenue >= 2000000 
        OR ch.cqc_rating IN ('Outstanding', 'Good')
        OR ch.occupancy_rate >= 80
    )
    AND
    -- Must have some contact info to work with
    (ch.phone IS NOT NULL AND ch.phone != '')
ORDER BY 
    ch.overall_score DESC NULLS LAST,
    ch.annual_revenue DESC NULLS LAST,
    ch.cqc_rating DESC NULLS LAST,
    ch.occupancy_rate DESC NULLS LAST
LIMIT 500
) TO STDOUT WITH CSV HEADER;
```

## 🎯 Database Connection

**Database Name**: `databasefinalboss`

## 📈 Analysis Summary

Based on the `carehome-contact-analysis.md`:

- **Total carehomes in database**: 14,755
- **Missing decision makers**: 8,749 (59.29%)
- **Missing websites**: 6,373 (43.19%)
- **Individual carehomes missing emails**: 1,962 (13.30%)
- **Care group homes needing local contacts**: 11,217 (76.02%)

## 🚀 Recommended Usage

**Use `ultimate_priority_high_value_carehomes_missing_decision_makers_and_websites_500.csv` for your enrichment pipeline** because:

1. **500 care homes** - manageable size for testing and processing
2. **High-value targets** - good scores, revenue, or CQC ratings
3. **Missing both decision makers AND websites** - biggest impact
4. **Have phone contact** - can validate and reach out
5. **Highest ROI** - these will give you the most valuable data

## 🔄 How to Recreate These Files

To recreate these files in the future:

1. Connect to the database using the connection string above
2. Run the SQL queries provided above
3. Save the output to CSV files with the same naming convention
4. Update this README if criteria change

## 📋 File Structure

```
critical_carehomes_for_enrichment/
├── README.md
├── all_carehomes_needing_enrichment_8630.csv
├── high_value_targets_missing_decision_makers_and_websites_117.csv
└── ultimate_priority_high_value_carehomes_missing_decision_makers_and_websites_500.csv
``` 