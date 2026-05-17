# Browser Control

## Mechanism
- Uses the native Python `webbrowser` module to open URLs directly in the system's default browser.
- Employs the `requests` library and `BeautifulSoup` to perform lightweight web scraping without relying on heavy frameworks like Selenium or paid APIs.

## Capabilities
- **`open_url(url)`**: Directly opens a specified website, auto-formatting the `http/https` scheme if missing.
- **`open_tab(url)`**: Natural language alias for `open_url`.
- **`open_youtube(query)`**: Programmatically constructs a YouTube search query, scrapes the page, and extracts the highest-ranking video link to play immediately.

## Edge Cases Handled
- **Malformed URLs**: Automatically prepends `https://` if the user just specifies a domain (e.g., `github.com`).
- **No Internet**: Detects connection issues via a rapid DNS ping (`8.8.8.8`) before attempting to open the browser or scrape.
- **Graceful YouTube Fallback**: If YouTube changes its internal layout, the script fails safely by opening the search results page so the user can still click a video themselves.

## Scraping Constraints & YouTube HTML Structure Notes
- **User-Agent Blocking**: YouTube strictly blocks automated requests that lack standard browser headers. We bypass this by injecting a standard Windows Desktop `User-Agent` string (`Mozilla/5.0...`).
- **SPA Architecture (Single Page Application)**: Modern YouTube does not render standard `<a href="/watch?v=...">` tags in its initial HTML payload for desktop browsers. Instead, the page structure is a JavaScript shell, and video metadata is injected via a massive JSON blob called `ytInitialData`.
- **Hybrid Extraction Strategy**: The script first attempts standard `BeautifulSoup` parsing for `/watch?v=` anchors (in case YouTube decides to serve basic HTML). If that fails, it uses Regular Expressions (`re.findall`) to parse the raw JavaScript payload for `"videoId":"..."` strings. This two-pronged approach guarantees high reliability despite YouTube's heavy JS reliance.
