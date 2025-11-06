# Quick Start Guide

## Setup (5 minutes)

### 1. Install Dependencies ✓ DONE
```bash
cd image-dataset-collector
pip install -r requirements.txt
```

### 2. Get API Keys (Required)

#### Option A: Bing Image Search API (Recommended for bulk downloads)

**Free Tier:** 1,000 searches/month
**Paid Tier:** $5 per 1,000 searches

**Steps:**
1. Go to https://portal.azure.com/
2. Create account (free trial available)
3. Create resource: "Bing Search v7"
4. Go to "Keys and Endpoint"
5. Copy **Key 1**

#### Option B: Unsplash API (Recommended for quality)

**Free Tier:** 50 requests/hour

**Steps:**
1. Go to https://unsplash.com/developers
2. Create account
3. Click "Register as a Developer"
4. Create "New Application"
5. Accept terms
6. Copy **Access Key**

### 3. Configure Environment

```bash
# Copy template
cp .env.example .env

# Edit .env file and add your keys:
nano .env
```

**Add to .env:**
```bash
# Bing (for bulk downloads)
BING_API_KEY=your_bing_key_here

# Unsplash (for high quality)
UNSPLASH_ACCESS_KEY=your_unsplash_key_here
```

### 4. Validate Setup

```bash
python3 -m src.cli --validate-only
```

**Expected output:**
```
✓ Bing scraper initialized
✓ Unsplash scraper initialized
Ready to download:
  Cities: 8
  Categories: 4
  Sources: bing, unsplash
```

---

## Test Run (2 minutes)

### Quick Test: 10 Images from Tbilisi

```bash
python3 -m src.cli --cities Tbilisi --sources bing --limit 10
```

**What happens:**
1. Searches Bing for "Tbilisi architecture" images
2. Filters for ≥1920x1080 resolution
3. Downloads 10 images
4. Validates each image
5. Removes duplicates
6. Saves to `datasets/Tbilisi/architecture_old/`

**Expected output:**
```
================================================================================
Image Dataset Collector
================================================================================

1. Loading configurations...
   ✓ Loaded 8 cities
   ✓ Loaded 4 source configurations

2. Initializing scrapers...
   ✓ Bing scraper initialized

3. Initializing download manager...
   ✓ Output directory: /path/to/datasets

4. Starting downloads...
======================================================================
Processing: Tbilisi - architecture_old
======================================================================

1. Searching sources...
  Searching bing...
  ✓ bing: 10 images found

2. Downloading and validating images...
  Progress: 10/10

✓ Complete: 10/10 images downloaded
  bing: 10/10

...

✓ Download Complete!
Total images downloaded: 10
```

---

## Production Run

### Small Dataset (500 images per city)
```bash
python3 -m src.cli --cities all --sources bing --limit 125
# 8 cities × 4 categories × 125 limit = ~4,000 images
```

### Medium Dataset (2,000 images per city)
```bash
python3 -m src.cli --cities all --sources "bing,unsplash" --limit 250
# 8 cities × 4 categories × 2 sources × 250 = ~16,000 images
```

### Full Dataset (4,000 images per city)
```bash
python3 -m src.cli --cities all --sources "bing,unsplash" --limit 500
# 8 cities × 4 categories × 2 sources × 500 = ~32,000 images
```

---

## Output Structure

After running, you'll have:

```
datasets/
├── Tbilisi/
│   ├── architecture_old/
│   │   ├── bing_photo123_20250105_143022.jpg
│   │   ├── unsplash_xyz789_20250105_143045.jpg
│   │   ├── ... (hundreds more)
│   │   └── metadata.csv
│   ├── architecture_new/
│   │   ├── ...
│   │   └── metadata.csv
│   ├── sketches/
│   └── satellite/
├── Baku/
│   └── ... (same structure)
└── ... (6 more cities)
```

**metadata.csv contains:**
- Image URLs, filenames, resolutions
- Download dates, licenses, authors
- File sizes, perceptual hashes

---

## Troubleshooting

### "No valid scrapers available"
**Problem:** API keys not found
**Solution:**
```bash
# Check .env file exists
ls -la .env

# Check keys are set
cat .env | grep API_KEY

# Make sure no extra quotes or spaces
BING_API_KEY=abc123     ✓ Correct
BING_API_KEY="abc123"   ✗ Wrong (remove quotes)
```

### "Rate limited"
**Problem:** Exceeded API quota
**Solution:**
- Bing free tier: Wait for monthly reset OR upgrade to paid tier
- Unsplash: Wait 1 hour OR use `--sources bing` only

### "No images found"
**Problem:** Search query not matching
**Solution:**
- Check city names in `config/cities.yaml`
- Try different keywords in `config/search_terms.yaml`
- Test with `--limit 1` first

### Images too small
**Problem:** Not meeting resolution requirements
**Solution:**
- Images are auto-rejected if <1920x1080
- Check `metadata.csv` for actual resolutions downloaded
- Adjust `min_width`/`min_height` in `config/sources.yaml` if needed

---

## Advanced Usage

### Custom Configuration

**Edit cities.yaml:**
```yaml
cities:
  - name: MyCity
    country: MyCountry
    coordinates:
      lat: 40.0
      lon: 50.0
    search_terms:
      en: ["MyCity"]
      local: []
```

**Edit search_terms.yaml:**
```yaml
categories:
  architecture_old:
    keywords:
      - "your custom keywords"
```

### Specific Use Cases

**1. Only modern architecture from specific cities:**
```bash
python3 -m src.cli \
  --cities "Tbilisi,Baku,Yerevan" \
  --categories architecture_new \
  --limit 200
```

**2. High-quality sketches only:**
```bash
python3 -m src.cli \
  --categories sketches \
  --sources unsplash \
  --limit 100
```

**3. Custom output directory:**
```bash
python3 -m src.cli \
  --cities Almaty \
  --output-dir /Volumes/External/datasets \
  --limit 500
```

---

## Expected Performance

### Timing (approximate)
- **10 images:** ~30 seconds
- **100 images:** ~3-5 minutes
- **1,000 images:** ~30-60 minutes
- **10,000 images:** ~8-12 hours
- **32,000 images:** ~24-48 hours

### Factors affecting speed:
- Network connection
- API rate limits
- Image sizes
- Number of duplicates found

---

## Cost Calculator

### Bing API Costs

| Images | Free Tier | S1 Tier Cost |
|--------|-----------|--------------|
| 100 | ✓ Free | $0.50 |
| 1,000 | ✓ Free | $5 |
| 5,000 | ✗ Exceeds | $25 |
| 10,000 | ✗ Exceeds | $50 |
| 32,000 | ✗ Exceeds | $160 |

**Unsplash:** Always free (50/hour limit)

---

## Monitoring Progress

### During Download

Watch console output:
```
Processing: Tbilisi - architecture_old
  ✓ bing: 125 images found
  ✓ unsplash: 50 images found
  Progress: 100/175
  ✓ Complete: 98/175 images downloaded
```

### After Download

Check dataset folder:
```bash
# Count images per city
find datasets -name "*.jpg" | wc -l

# Check metadata
cat datasets/Tbilisi/architecture_old/metadata.csv
```

---

## Next Steps

1. ✓ Install dependencies
2. ⚠️ **Get API keys** (you need to do this)
3. ⚠️ **Add keys to .env**
4. ✓ Run validation
5. ⚠️ **Start downloading!**

---

## Support

- Check [README.md](README.md) for detailed documentation
- Review [docs/research_findings.md](docs/research_findings.md) for API details
- See [PROJECT_COMPLETE.md](PROJECT_COMPLETE.md) for project overview

**Ready to collect your dataset!** 🚀
