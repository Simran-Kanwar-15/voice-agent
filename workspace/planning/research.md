# Research Module

## Mechanism
- Friday researches a topic by utilizing the **ScrapingDog API** through a two-step process:
  1. **Search**: Uses the `/google` endpoint to fetch the top 5 organic search results for a given query (country="us").
  2. **Deep Scrape**: Uses the `/scrape` endpoint to fetch the raw HTML of the #1 search result to extract deeper context.
- The raw HTML is parsed locally using `BeautifulSoup` to extract `<p>` tags and generate a summary text.

## Input & Output
- **Input**: A search query string extracted from the user's spoken command.
- **Output**: A formatted string: "Here is what I found about [query]: [summary]" containing up to 500 words of text.

## Edge Cases Handled
- **Missing API Key**: Immediately warns the user if `SCRAPINGDOG_API_KEY` is not found in the `.env` file.
- **No Results**: Returns a graceful error message indicating no search results could be found.
- **HTML Parse Failure**: Falls back to the search result's `snippet` if the deep scrape fails or if no `<p>` tags are found on the destination page.
- **Network/API Error**: Handles request timeouts and HTTP non-200 status codes safely.

## Constraints Discovered
- **API Latency**: Scraping two endpoints sequentially adds significant latency to the voice response. The deep scrape can take 5-10 seconds depending on the target site's server speed.
- **Dynamic Content (`dynamic=false`)**: While `dynamic=false` speeds up the API call by skipping JS rendering, Single Page Applications (SPAs) or heavily React-reliant sites might return empty `<p>` tags, triggering our snippet fallback.
- **Paywalls & Bot Detection**: Even with proxy rotations, deep scraping might still hit paywalls or advanced captchas on certain premium news sites. The script safely falls back to the Google search snippet in these cases.
