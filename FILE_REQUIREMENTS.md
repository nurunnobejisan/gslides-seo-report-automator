# SEO Report File Requirements Checklist (v2.9.0)

Central source of truth: `backend/ingestion/file_requirements.py`  
API endpoint: `GET /api/requirements`

## Required Files (5)
1. **Organic Traffic** (`organic_traffic.xlsx`) — GA4 / SEMrush
2. **Search Performance** (`gsc_performance.xlsx`) — Google Search Console
3. **Keyword Rankings** (`keyword_rankings.xlsx`) — SEMrush / Ahrefs / SE Ranking
4. **Backlink Overview** (`backlink_overview.xlsx`) — Ahrefs / SEMrush / Moz
5. **Technical Site Audit** (`technical_audit.xlsx`) — Screaming Frog / SEMrush / GSC

## Optional / Conditional Files
- **Organic Revenue** (`organic_revenue.xlsx`)
- **AI Visibility Overview** (`ai_visibility.xlsx`)
- **Share of Voice** (`share_of_voice.xlsx`)
- **Content Optimization Log** (`content_optimization.xlsx`)
- **Google Business Profile** (`google_business_profile.xlsx`)

> Optional files never lower the required completion percentage.
