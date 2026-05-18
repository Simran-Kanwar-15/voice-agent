# AI Research Collector v1.0

A professional-grade, production-ready web research automation tool. It autonomously searches for technical topics, deep-scrapes relevant websites for features and pricing, and generates a beautifully formatted, multi-sheet Excel report.

## Project Structure
```
ai_research_collector/
├── main.py              # Master orchestrator (entry point)
├── search_engine.py     # DuckDuckGo integration & query enrichment
├── scraper.py           # Multi-threaded scraping & metadata extraction
├── excel_exporter.py    # Professional openpyxl styling & stats
├── config.py            # Environment & constant management
├── utils.py             # Text cleaning & data helper functions
├── logger_setup.py      # Dual-output (Stream/File) logging system
├── requirements.txt     # Dependency manifest
├── .env.example         # Template for environment variables
└── output/              # Generated reports, logs, and raw data
```

## Features
- **Automated Intelligence**: Enriches search queries to find product-focused data.
- **Stealth Scraping**: Rotates User-Agents and implements exponential backoff retries.
- **Category Detection**: Automatically groups websites into niches like "AI Tools" or "Developer Tools".
- **Professional Reporting**: Generates Excel files with frozen headers, filters, and clickable links.
- **Error Resilience**: Gracefully handles network failures, timeouts, and bot-detection blocks.

## Installation & Setup

1. **Clone the project** or download the source folder.
2. **Install Dependencies**:
   ```bash
   pip install -r requirements.txt
   ```
3. **Configure Environment**:
   ```bash
   cp .env.example .env
   ```
   (Optional) Open `.env` to adjust `SEARCH_RESULTS_LIMIT` or `LOG_LEVEL`.

## How to Run

Launch the pipeline from your terminal:
```bash
python main.py
```

### Example Execution Flow
1. **Startup**: Displays the system banner and current configuration.
2. **Search**: Enriches your query and finds the top 10+ relevant links.
3. **Scrape**: Visits every link to extract meta-data, pricing, and category info.
4. **Export**: Saves a raw JSON backup and a formatted `.xlsx` report.

## Output Files
- **`output/research_report_YYYY-MM-DD.xlsx`**: The primary deliverable. Includes a Summary dashboard and a Data grid.
- **`output/raw_data.json`**: A machine-readable dump of all scraped records.
- **`output/scraper.log`**: Detailed execution history for auditing and debugging.

## How to Extend
- **New Search Engine**: Update `search_engine.py` to include Google or Bing API logic.
- **Better Scraping**: Add custom logic to `scraper.py` for specific domains like GitHub or Reddit.
- **Custom Categorization**: Add new categories and keywords to the `CATEGORY_KEYWORDS` dict in `config.py`.

## Environment Variables Reference
| Variable | Description |
|----------|-------------|
| `SEARCH_RESULTS_LIMIT` | Max results to process from DuckDuckGo. |
| `REQUEST_TIMEOUT` | Seconds to wait for a website to respond. |
| `RETRY_ATTEMPTS` | Number of retries for failed network requests. |
| `LOG_LEVEL` | Level of detail in logs (INFO/DEBUG). |

## Troubleshooting
- **Zero Results**: Ensure you have an active internet connection. If the issue persists, the `ddgs` library might need an update.
- **Blocked Requests**: Some sites have aggressive bot-detection. The scraper will automatically fallback to search snippets if a page is blocked.
- **Excel Formatting Issues**: Ensure `openpyxl` is correctly installed via the requirements file.

## Deployment

### Option 1: Render.com (Recommended)

1. **Push to GitHub** - Ensure all files are committed and pushed.
2. **Create Render Account** at https://render.com
3. **Create New Web Service**:
   - Connect your GitHub repo
   - Set root directory to `ai_research_collector`
   - Build command: `pip install -r requirements.txt`
   - Start command: `python api.py`
4. **Deploy** - Render will automatically detect Python and deploy.

Your app will be live at: `https://your-service-name.onrender.com`

**Note**: The web dashboard requires the backend to be running. Use the `/dashboard` endpoint to view the UI.

## Roadmap
- [ ] **Async Scraping**: Switch to `aiohttp` for 10x faster scraping performance.
- [ ] **AI Summarization**: Integrate LLMs to summarize scraped text into bullet points.
- [ ] **Scheduling**: Add support for cron-style scheduled research runs.
- [ ] **Streamlit UI**: Build a web dashboard for interactive research analysis.