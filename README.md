# Image Dataset Collector

A Python-based multi-source image dataset collector for training GANs and LoRA models. Collects thousands of high-resolution images (Full HD+) from multiple cities across 4 categories.

## Project Goal

Collect high-quality image datasets for 8 cities:
- Tbilisi, Georgia
- Baku, Azerbaijan
- Tashkent, Uzbekistan
- Almaty, Kazakhstan
- Yerevan, Armenia
- Salalah, Oman
- Kabul, Afghanistan
- Damascus, Syria

## Image Categories

1. **Old Architecture** - Historical buildings, soviet architecture, heritage sites
2. **New Architecture** - Modern buildings, contemporary cityscape
3. **Sketches** - Architectural drawings, illustrations, urban sketches
4. **Satellite** - Aerial and satellite imagery

## Quality Requirements

- **Minimum Resolution:** 1920x1080 (Full HD) OR both dimensions ≥1000px
- **Preferred:** 2K, 4K for better model training
- **Format:** JPG, PNG (lossless preferred)
- **License:** Creative Commons or Public Domain only

## Features

- Multi-source scraping (Flickr, Bing, Unsplash, Satellite)
- High-resolution filtering (1920x1080 minimum)
- Automatic deduplication using perceptual hashing
- Image validation and quality checks
- Rate limiting and retry logic
- Resume capability for interrupted downloads
- Metadata tracking (resolution, license, author)
- Progress bars and detailed logging

## Project Structure

```
image-dataset-collector/
├── config/
│   ├── cities.yaml          # City coordinates and search terms
│   ├── sources.yaml         # API configurations
│   └── search_terms.yaml    # Category keywords
├── src/
│   ├── models.py           # Pydantic data models
│   ├── config_loader.py    # Configuration management
│   ├── scrapers/           # Source-specific scrapers
│   ├── utils/              # Image validation, deduplication
│   ├── download_manager.py # Orchestration
│   └── cli.py              # Command-line interface
├── tests/                  # Unit and integration tests
├── datasets/               # Downloaded images (gitignored)
└── docs/                   # Documentation
```

## Installation

1. **Clone the repository**
   ```bash
   cd image-dataset-collector
   ```

2. **Create virtual environment** (recommended)
   ```bash
   python3 -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Set up API keys**
   ```bash
   cp .env.example .env
   # Edit .env and add your API keys
   ```

## API Keys Setup

### Flickr API
1. Go to https://www.flickr.com/services/apps/create/
2. Create a new app (non-commercial)
3. Copy API Key and API Secret to `.env`

### Bing Image Search API
1. Go to https://portal.azure.com/
2. Create Bing Search v7 resource
3. Copy API key to `.env`
4. Note: Free tier has 1000 requests/month limit

### Unsplash API
1. Go to https://unsplash.com/developers
2. Register as a developer
3. Create a new application
4. Copy Access Key to `.env`
5. Note: Free tier has 50 requests/hour limit

### Sentinel Hub (Satellite - Optional)
1. Go to https://www.sentinel-hub.com/
2. Create account and application
3. Copy API key to `.env`

## Quick Start

1. **Test configuration**
   ```bash
   python3 test_config.py
   ```
   This verifies your config files and API keys are set up correctly.

2. **Test Bing scraper** (download sample images)
   ```bash
   # Install dependencies first
   pip install python-dotenv

   # Run Bing test (downloads 10 images from Tbilisi)
   python3 test_bing_scraper.py
   ```

   This will:
   - Validate your Bing API key
   - Search for 10 architecture images from Tbilisi
   - Download one test image
   - Verify resolution meets requirements (≥1920x1080)
   - Save to `test_output/` directory

3. **Run full collection** ✨ NOW AVAILABLE
   ```bash
   # Download 100 images from Tbilisi using Bing
   python3 -m src.cli --cities Tbilisi --sources bing --limit 100

   # Download from all cities, all sources
   python3 -m src.cli --cities all --sources all --limit 100

   # Download only old architecture from Baku and Tbilisi
   python3 -m src.cli --cities "Baku,Tbilisi" --categories architecture_old --limit 50

   # Validate configuration only (no download)
   python3 -m src.cli --validate-only
   ```

## Usage

### Command-Line Interface

```bash
python3 -m src.cli [OPTIONS]
```

**Options:**
- `--cities TEXT` - Comma-separated city names or "all" (default: all)
- `--sources TEXT` - Sources: bing, unsplash, or "all" (default: bing)
- `--categories TEXT` - Categories or "all" (default: all)
  - `architecture_old` - Historical buildings
  - `architecture_new` - Modern buildings
  - `sketches` - Architectural drawings
  - `satellite` - Aerial imagery (not implemented)
- `--limit INTEGER` - Max images per source per category (default: 100)
- `--output-dir PATH` - Output directory (default: ./datasets)
- `--config-dir PATH` - Config directory (default: ./config)
- `--validate-only` - Only validate, don't download

**Examples:**
```bash
# Quick test: 10 images from one city
python3 -m src.cli --cities Tbilisi --limit 10

# Full collection: all cities, both sources
python3 -m src.cli --cities all --sources "bing,unsplash" --limit 500

# Specific category only
python3 -m src.cli --categories architecture_old --limit 200

# Custom output directory
python3 -m src.cli --output-dir /path/to/datasets --limit 100
```

## Configuration

### Cities (config/cities.yaml)
Add or modify cities with:
- Name and country
- Coordinates (lat/lon)
- Search terms (English and local language)
- Bounding box for satellite imagery

### Sources (config/sources.yaml)
Configure each source:
- Enable/disable
- API key environment variables
- Rate limits
- Minimum resolution requirements
- Source-specific settings

### Search Terms (config/search_terms.yaml)
Define keywords for each category:
- Keywords to search for
- Exclude terms
- Time range filters

## Development Status

### ✅ Completed - FULLY FUNCTIONAL APP
- [x] Project structure
- [x] Configuration system (YAML)
- [x] Data models (Pydantic)
- [x] Config loader with validation
- [x] All 8 cities configured
- [x] Phase 0: API Research (see [docs/research_findings.md](docs/research_findings.md))
- [x] Image utilities (validation, deduplication, rate limiter, file manager)
- [x] Base scraper architecture
- [x] **Bing scraper** - Primary source ✨
- [x] **Unsplash scraper** - Secondary source ✨
- [x] **Download Manager** - Full orchestration ✨
- [x] **CLI Interface** - Complete command-line tool ✨
- [x] Security hardening (all critical issues fixed)
- [x] Test scripts (config test, Bing test)
- [x] Comprehensive documentation

### 🎯 Optional Enhancements
- [ ] Logging infrastructure (console output works)
- [ ] Resume capability from interruptions (dedup state saves)
- [ ] Progress bars with tqdm
- [ ] Satellite imagery scraper
- [ ] Web UI (future)

## Testing

**Configuration tests:**
```bash
python3 test_config.py
```

**Bing scraper test:**
```bash
# Set BING_API_KEY in .env first
python3 test_bing_scraper.py
```

**Unit tests** (coming soon):
```bash
pytest tests/
```

## License

This project is for educational and research purposes. All downloaded images must comply with their respective licenses (Creative Commons or Public Domain only).

## Contributing

This is a personal research project. Contributions, suggestions, and feedback are welcome!

## Roadmap

See [IMPLEMENTATION_PLAN.md](../IMPLEMENTATION_PLAN.md) for detailed development plan and progress tracking.

## Notes

- **Phase 0 (Critical):** Before full implementation, we must verify all APIs support high-resolution image download
- **Storage:** Expect 100s of GB for full dataset (1000s of images × 8 cities × 4 categories)
- **API Costs:** Most APIs have free tiers, but may require paid plans for high volume
- **Rate Limiting:** Built-in rate limiting to respect API limits and avoid bans

## Contact

For questions or issues, please check the implementation plan or create an issue.
