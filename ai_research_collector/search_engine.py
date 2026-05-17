"""
Search Engine Module

Responsibility:
Interfaces with DuckDuckGo using the `duckduckgo-search` library to retrieve
organic search results. This approach allows for automated searching without
requiring a dedicated API key or dealing with complex search engine APIs.

Features:
- Query Enrichment: Automatically tunes the query for high-quality AI tool research.
- Rate Limit Resilience: Detects DuckDuckGo rate limits and performs a delayed retry.
- Progress Visualization: Uses tqdm to provide visual feedback during the search process.
- Result Sanitization: Ensures a consistent dictionary format for other modules.

Output Format:
Returns a list of dictionaries, each containing:
- 'title': The title of the search result.
- 'url': The destination link.
- 'snippet': A short summary of the result content.
"""

import time
import logging
from ddgs import DDGS
from tqdm import tqdm
import config
import logger_setup
import utils

# Initialize module-level logger
logger = logger_setup.setup_logger("SearchEngine", config.LOG_FILE)

def enrich_query(raw_query: str) -> str:
    """
    Appends specific technical keywords to the user's query to narrow search
    results toward product pages, features, and pricing of AI tools.
    
    Args:
        raw_query (str): The original search term provided by the user.
        
    Returns:
        str: A more targeted search query.
    """
    enrichment_suffix = "AI tools site features pricing"
    enriched_query = f"{raw_query} {enrichment_suffix}"
    
    logger.info(f"Original query: '{raw_query}' | Enriched to: '{enriched_query}'")
    return enriched_query

def search_duckduckgo(query: str, max_results: int = None) -> list[dict]:
    """
    Executes a search query against DuckDuckGo. Handles rate limits and basic
    network errors gracefully.
    
    Args:
        query (str): The final query string to search for.
        max_results (int, optional): The limit on results. Defaults to config.SEARCH_LIMIT.
        
    Returns:
        list[dict]: A list of raw result dictionaries.
    """
    if max_results is None:
        max_results = config.SEARCH_LIMIT
        
    results = []
    
    # Progress bar to keep user informed during potentially slow network operations
    with tqdm(total=max_results, desc="Searching DuckDuckGo", unit="result") as pbar:
        try:
            with DDGS() as ddgs:
                # Perform search call
                search_results = ddgs.text(query, max_results=max_results)
                
                # Extract relevant fields into our standardized format
                for r in search_results:
                    results.append({
                        "title": r.get("title", "No Title Found"),
                        "url": r.get("href", r.get("url", "")),
                        "snippet": r.get("body", r.get("snippet", ""))
                    })
                    pbar.update(1)
                    
        except Exception as e:
            # Check for rate limit specifically in the exception message
            if "Ratelimit" in str(e):
                logger.warning("DuckDuckGo Rate limit hit. Waiting 10 seconds before retrying...")
                time.sleep(10)
                
                # Attempt one final retry
                try:
                    with DDGS() as ddgs:
                        search_results = ddgs.text(query, max_results=max_results)
                        for r in search_results:
                            results.append({
                                "title": r.get("title", "No Title Found"),
                                "url": r.get("href", r.get("url", "")),
                                "snippet": r.get("body", r.get("snippet", ""))
                            })
                            pbar.update(1)
                except Exception as retry_err:
                    logger.error(f"DuckDuckGo search failed after retry: {retry_err}")
            else:
                logger.error(f"Search engine error: {e}")

    print(f"\n[SearchEngine] Successfully retrieved {len(results)} raw results.")
    return results

def get_search_results(query: str) -> list[dict]:
    """
    The main orchestration function for the search module. 
    Enriches the query, fetches results, and removes duplicates.
    
    Args:
        query (str): The raw topic to research.
        
    Returns:
        list[dict]: A deduplicated list of search results ready for scraping.
    """
    # 1. Targeted query enrichment
    final_query = enrich_query(query)
    
    # 2. Execute search
    raw_results = search_duckduckgo(final_query)
    
    # 3. Use utils to deduplicate by URL (case-insensitive)
    unique_results = utils.remove_duplicate_urls(raw_results)
    
    logger.info(f"Search pipeline complete. Total unique results for '{query}': {len(unique_results)}")
    return unique_results

if __name__ == "__main__":
    # Standalone testing block
    print("--- DuckDuckGo Search Engine Test ---")
    test_topic = input("Enter a topic to test search (e.g., 'Writing Assistants'): ")
    
    final_results = get_search_results(test_topic)
    
    print(f"\nDisplaying top {len(final_results)} results:")
    for index, res in enumerate(final_results, 1):
        print(f"[{index}] {res['title']}")
        print(f"    URL: {res['url']}")
        print(f"    Snippet: {res['snippet'][:100]}...\n")