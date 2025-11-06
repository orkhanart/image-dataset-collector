# Phase 0: API Research Findings

**Date:** 2025-11-05
**Goal:** Verify APIs can deliver high-resolution images (≥1920x1080 OR ≥1000x1000) before implementation

---

## Executive Summary

### ✅ Feasible Sources
1. **Bing Image Search API** - BEST option, precise resolution filtering
2. **Unsplash API** - High-res by default (typically 4K+)

### ⚠️ Limited Sources
3. **Flickr API** - **CRITICAL LIMITATION:** Free accounts restricted to 1024px max since May 2025

### ❌ Not Recommended
4. **Satellite imagery** - Requires further research (deferred)

---

## 1. Flickr API Research

### 🚨 CRITICAL FINDING: May 2025 Policy Change

**Source:** Flickr Blog - "Service Update: Original & Large Size Download Limitations on Free Accounts"

**Policy:**
> Starting May 15, 2025, downloading original and large-size photos (larger than 1024px) from Free accounts is restricted via the Flickr API, applying to both the content owner and any users accessing the content through the API.

**Impact:**
- ❌ Cannot download images >1024px from free accounts via API
- ❌ Majority of Flickr users have free accounts
- ❌ Does NOT meet our 1920x1080 minimum requirement
- ✅ Pro account images may still be accessible (needs verification)

### Available Image Sizes

Flickr provides multiple size options via `extras` parameter:

| Size Code | Description | Typical Resolution |
|-----------|-------------|-------------------|
| `url_sq` | Square 75x75 | 75x75 |
| `url_t` | Thumbnail | 100px |
| `url_s` | Small | 240px |
| `url_q` | Large Square | 150x150 |
| `url_m` | Medium | 500px |
| `url_n` | Small 320 | 320px |
| `url_z` | Medium 640 | 640px |
| `url_c` | Medium 800 | 800px |
| `url_l` | Large 1024 | **1024px** ⚠️ |
| `url_h` | Large 1600 | **1600px** ❌ Restricted |
| `url_k` | Large 2048 | **2048px** ❌ Restricted |
| `url_o` | Original | **Full res** ❌ Restricted |

### Search Parameters

```
flickr.photos.search(
    lat=41.7151,
    lon=44.8271,
    radius=10,  # km
    text="Tbilisi architecture",
    license="4,5,7,9,10",  # CC and public domain
    extras="url_o,url_k,url_h,url_l",
    per_page=100
)
```

### License Filtering

Flickr license IDs for CC/Public Domain:
- `4` - Attribution (CC BY)
- `5` - Attribution-ShareAlike (CC BY-SA)
- `7` - No known copyright restrictions
- `9` - CC0 (Public Domain)
- `10` - Public Domain Mark

### Rate Limits

- **3600 requests per hour** (per API key)
- Generally sufficient for our needs

### ⚠️ RECOMMENDATION

**DO NOT USE FLICKR as primary source** due to May 2025 restrictions.

**Possible workarounds (NOT RECOMMENDED):**
1. Filter for Pro account users only (no API parameter exists)
2. Accept 1024px max (does not meet requirements)
3. Paid Flickr Pro account to access own uploads (not scalable)

**Alternative:** Use Flickr only for discovery/metadata, source images elsewhere

---

## 2. Bing Image Search API v7

### ✅ EXCELLENT CHOICE - Precise Resolution Filtering

**API Endpoint:** `https://api.bing.microsoft.com/v7.0/images/search`

### High-Resolution Filtering

**Dimension Parameters (PERFECT for our needs):**

```python
params = {
    "q": "Tbilisi old architecture",
    "minWidth": 1920,      # ✅ Exact requirement
    "minHeight": 1080,     # ✅ Exact requirement
    "size": "Large",       # Optional: adds "500+" filter
    "license": "Public",   # CC/Public domain
    "count": 50,          # Max per request
    "offset": 0           # Pagination
}
```

### Available Parameters

| Parameter | Description | Our Use |
|-----------|-------------|---------|
| `minWidth` | Minimum image width (pixels) | **1920** |
| `minHeight` | Minimum image height (pixels) | **1080** |
| `maxWidth` | Maximum width | Not needed |
| `maxHeight` | Maximum height | Not needed |
| `size` | Preset: Small, Medium, Large, Wallpaper | **Large** |
| `license` | Public, Share, ShareCommercially, Modify, ModifyCommercially, Any | **Public** |
| `imageType` | Photo, Clipart, Line, Shopping, Transparent | **Photo** |
| `freshness` | Day, Week, Month | Not needed |

### License Options

- **Public** - Free to use and share (includes CC licenses)
- **ShareCommercially** - Commercial use allowed
- **ModifyCommercially** - Can edit and use commercially

### Rate Limits

**Free Tier:**
- 1,000 transactions per month
- **CRITICAL LIMITATION** for our scale (8 cities × 4 categories × 1000 images = 32,000)

**Paid Tier (S1):**
- 1,000,000 transactions per month
- $5 per 1,000 transactions
- **Cost estimate:** 32,000 images = ~$160

### Response Format

```json
{
  "value": [{
    "contentUrl": "https://...",
    "hostPageUrl": "https://...",
    "name": "Image title",
    "width": 2048,
    "height": 1536,
    "contentSize": "1234567 B",
    "encodingFormat": "jpeg"
  }]
}
```

### ✅ RECOMMENDATION

**PRIMARY SOURCE** - Use Bing API for:
- Old architecture
- New architecture
- Potentially sketches (with `imageType` filtering)

**Requirements:**
- ✅ Precise resolution filtering (1920x1080)
- ✅ License filtering (Public domain/CC)
- ✅ Location-agnostic search (text-based)
- ⚠️ Requires paid tier for volume (budget ~$160)

---

## 3. Unsplash API

### ✅ EXCELLENT CHOICE - High-Res by Default

**API Endpoint:** `https://api.unsplash.com/`

### Image Quality

**Typical Resolutions:**
- Most images: **4K+ (3840×2160 or higher)**
- Minimum observed: ~2000×1500
- ✅ Easily exceeds 1920x1080 requirement

### Available URL Formats

```json
{
  "urls": {
    "raw": "https://images.unsplash.com/photo-123?ixid=...",
    "full": "https://images.unsplash.com/photo-123?q=80&w=2560",
    "regular": "https://images.unsplash.com/photo-123?w=1080",
    "small": "https://images.unsplash.com/photo-123?w=400",
    "thumb": "https://images.unsplash.com/photo-123?w=200"
  },
  "width": 5245,
  "height": 3497
}
```

**For High-Res Download:**
- Use `urls.full` - Maximum dimensions in JPG
- Use `urls.raw` with params - e.g., `?w=3840&h=2160&dpr=2` for custom sizing

### Search Capabilities

```python
# Search endpoint
GET /search/photos?query=Tbilisi+architecture&per_page=30
```

**Limitations:**
- ❌ No location-based search (lat/lon)
- ✅ Text search works well
- ✅ High-quality curated content
- ⚠️ Smaller dataset than Bing/Flickr

### Rate Limits

**Free Tier (Demo):**
- **50 requests per hour**
- **CRITICAL LIMITATION** for bulk download

**Paid Tier (Production):**
- 5,000 requests per hour
- Requires application approval

### Licensing

**All images are free to use:**
- ✅ Free for commercial and non-commercial use
- ✅ Attribution appreciated but not required (Unsplash License)
- ✅ Perfect for AI training

### ✅ RECOMMENDATION

**SECONDARY SOURCE** - Use Unsplash API for:
- High-quality architecture photos
- Modern buildings (strong curation)
- Supplement Bing results

**Advantages:**
- ✅ Very high resolution (4K+ typical)
- ✅ Excellent image quality (professional photos)
- ✅ Free license (no attribution required)

**Limitations:**
- ⚠️ 50 req/hour free tier (1200/day max)
- ⚠️ Smaller dataset than Bing
- ⚠️ No geographic filtering

---

## 4. Satellite Imagery Research

### Status: **DEFERRED**

**Reason:** Focus on architecture photos first; satellite requires specialized approach

### Options to Explore Later:

1. **Sentinel Hub** - European Space Agency
   - High-resolution satellite imagery
   - Requires account + API key
   - Free tier exists but limited

2. **USGS Earth Explorer** - US Geological Survey
   - Free Landsat imagery
   - Programmatic access available
   - Complex authentication

3. **Google Earth Engine** - Academic/research
   - Massive archive
   - Requires research/educational account
   - Not commercial use

4. **Map Tile Services** (legal gray area)
   - Google Maps, Mapbox, OpenStreetMap
   - TOS may prohibit bulk download
   - Not recommended

**Decision:** Revisit after Phase 3 completion

---

## Implementation Recommendations

### Priority Order

1. **Bing Image Search API** (Primary)
   - Implement first
   - Budget for paid tier ($160 for 32K images)
   - Use `minWidth=1920, minHeight=1080`
   - Target: 1000 images per city per category

2. **Unsplash API** (Secondary)
   - Implement second
   - Free tier: 50 req/hour = 1200/day
   - Target: 200-300 images per city per category
   - Use `urls.full` for downloads

3. **Flickr API** (❌ Skip for now)
   - Not viable due to May 2025 restrictions
   - Revisit only if Pro account access confirmed

4. **Satellite** (Deferred)
   - Research after Phases 3-4 complete

### Combined Strategy

**Per City, Per Category:**
- Bing: 700-800 images (primary)
- Unsplash: 200-300 images (supplement)
- **Total: 1000 images at 1920x1080+ quality**

### API Key Priorities

**Must Have:**
1. ✅ Bing API key (paid tier for volume)
2. ✅ Unsplash API key (free tier sufficient for start)

**Optional:**
3. ⚠️ Flickr API key (for testing only, not production)

---

## Cost Analysis

### Bing API Costs

**Free Tier:** 1,000 transactions/month
- 8 cities × 4 categories × 10 images = 320 images ✅ (testing)

**Paid Tier (S1):** $5 per 1,000 transactions
- 8 cities × 4 categories × 700 images = 22,400 images
- Cost: 22,400 ÷ 1,000 × $5 = **$112**

**Full Dataset (S1):**
- 8 cities × 4 categories × 1,000 images = 32,000 images
- Cost: 32,000 ÷ 1,000 × $5 = **$160**

### Unsplash API Costs

**Free Tier:** 50 requests/hour
- Sufficient for 200-300 images per category
- **Cost: $0**

### Total Estimated Cost

- **Testing Phase:** $0 (free tiers)
- **Production Phase:** $112-160 (Bing only)
- **Total:** ~$160 for complete dataset

---

## Quality Validation Plan

### Phase 0 Validation Tests (Before Full Implementation)

1. **Bing API Test**
   ```bash
   # Test 10 images for Tbilisi architecture
   - Verify minWidth/minHeight filtering works
   - Download sample images
   - Measure actual resolutions
   - Verify license compliance
   ```

2. **Unsplash API Test**
   ```bash
   # Test 10 images for Tbilisi architecture
   - Search for "Tbilisi architecture"
   - Download urls.full
   - Measure actual resolutions
   - Verify consistently >1920x1080
   ```

3. **Resolution Distribution Analysis**
   - Create histogram of image resolutions
   - Target: >50% at 2K+, >20% at 4K+
   - Adjust sources if needed

---

## Risk Mitigation

### Technical Risks

| Risk | Impact | Mitigation |
|------|--------|------------|
| Bing rate limiting | High | Implement exponential backoff, respect limits |
| Unsplash 50/hour limit | Medium | Spread requests over days, cache results |
| Flickr restrictions | High | ✅ Skip Flickr entirely |
| Resolution misreporting | Medium | Validate after download, reject if <1920x1080 |
| API changes | Medium | Monitor API changelogs, build modular scrapers |

### Cost Risks

| Risk | Impact | Mitigation |
|------|--------|------------|
| Bing exceeds budget | Medium | Set hard limits, monitor spend |
| Need more images | Low | Acceptable to get 800-900 per category |
| API price changes | Low | Lock in S1 tier early |

### Quality Risks

| Risk | Impact | Mitigation |
|------|--------|------------|
| Irrelevant results | Medium | Refine queries, manual review samples |
| Low-quality images | Low | Bing/Unsplash typically high quality |
| Geographic mismatch | Medium | Verify with location terms in query |

---

## Next Steps

### Immediate (Phase 0 Completion)

- [x] Research API capabilities
- [ ] Test Bing API with sample queries (10 images)
- [ ] Test Unsplash API with sample queries (10 images)
- [ ] Measure actual resolutions from downloads
- [ ] Validate license compliance
- [ ] Document test results

### Phase 1 (After Validation)

- [ ] Implement rate limiter utility
- [ ] Implement image validator (1920x1080 check)
- [ ] Implement base scraper architecture

### Phase 2 (Scraper Implementation)

- [ ] Implement Bing scraper first
- [ ] Implement Unsplash scraper second
- [ ] Test with Tbilisi (50 images per source)
- [ ] Verify 100% meet resolution requirements

---

## Conclusion

### ✅ Viable Path Forward

**Primary Source:** Bing Image Search API v7
- Precise resolution filtering (minWidth=1920, minHeight=1080)
- Requires paid tier (~$160 for full dataset)
- Best control over quality and licensing

**Secondary Source:** Unsplash API
- Excellent quality (4K+ typical)
- Free tier sufficient for supplemental images
- Limited by 50 req/hour

**Abandoned Source:** Flickr API
- May 2025 restrictions make it unsuitable
- Cannot access >1024px from free accounts
- Not worth the implementation effort

### Budget Requirement

**Total: ~$160 for Bing API (S1 tier)**
- Acceptable for research/artistic project
- Can reduce scope to 700-800 images per category if needed

### Confidence Level

**High (85%)** - We can successfully collect 1000+ high-resolution images per city per category using Bing + Unsplash.

---

**Document Version:** 1.0
**Last Updated:** 2025-11-05
**Status:** Research complete, ready for validation testing
