"""
Scraping Module

Responsibility:
Handles the deep-scraping of individual websites identified by the search engine.
It manages HTTP sessions, User-Agent rotation for stealth, and uses 
BeautifulSoup to extract specific metadata like pricing and category info.

Retry Strategy:
Uses an exponential backoff (2s, 4s, 8s) to handle transient network errors
or server-side rate limits before giving up on a specific URL.

User-Agent Rotation:
Utilizes the fake-useragent library to mimic different browsers and versions,
reducing the likelihood of being blocked by anti-scraping filters.

Output Schema:
Returns a dictionary mapped to config.EXCEL_COLUMNS:
- Title, Website Name, Short Description, URL, Category/Type, 
  Pricing or Features, Date Scraped.
"""

import time
import re
import logging
from datetime import datetime
from urllib.parse import urlparse
import requests
from bs4 import BeautifulSoup
from fake_useragent import UserAgent
from tqdm import tqdm

import config
import logger_setup
import utils

# Module-level logger initialization
logger = logger_setup.setup_logger("Scraper", config.LOG_FILE)

# Initialize User-Agent rotator with a robust fallback
try:
    ua = UserAgent()
except Exception:
    logger.debug("fake-useragent failed to initialize, using hardcoded fallback.")
    ua = None

def get_headers() -> dict:
    """
    Constructs a set of request headers with a randomly rotated User-Agent.
    
    Returns:
        dict: Headers for the requests library.
    """
    fallback_chrome = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
    
    return {
        "User-Agent": ua.random if ua else fallback_chrome,
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.5",
        "Accept-Encoding": "gzip, deflate, br",
        "Connection": "keep-alive",
        "Upgrade-Insecure-Requests": "1",
        "DNT": "1"
    }

def fetch_page(url: str) -> requests.Response | None:
    """
    Attempts to fetch a web page with retry logic and exponential backoff.
    
    Args:
        url (str): Target URL.
        
    Returns:
        requests.Response or None: The successful response object or None if failed.
    """
    for attempt in range(config.RETRY_ATTEMPTS):
        try:
            # Respect timeout from config
            response = requests.get(url, headers=get_headers(), timeout=config.TIMEOUT)
            
            if response.status_code == 200:
                return response
            elif response.status_code in [403, 429]:
                logger.warning(f"Blocked or rate limited (Status {response.status_code}): {url}")
                return None
            else:
                logger.debug(f"Attempt {attempt+1} - Received status {response.status_code} for {url}")
                
        except requests.exceptions.Timeout:
            logger.warning(f"Timeout: {url}")
        except Exception as e:
            logger.warning(f"Error fetching {url}: {e}")
            
        # Exponential backoff: 2, 4, 8...
        if attempt < config.RETRY_ATTEMPTS - 1:
            wait_time = 2 ** (attempt + 1)
            time.sleep(wait_time)
            
    return None

def extract_meta_description(soup: BeautifulSoup) -> str:
    """
    Attempts to find a summary for the page using meta tags or paragraph text.
    
    Args:
        soup (BeautifulSoup): The parsed HTML object.
        
    Returns:
        str: Cleaned description text.
    """
    desc = ""
    # 1. Standard meta description
    meta = soup.find("meta", attrs={"name": "description"})
    if meta:
        desc = meta.get("content", "")
        
    # 2. OpenGraph description (social media tags)
    if not desc:
        og_meta = soup.find("meta", attrs={"property": "og:description"})
        if og_meta:
            desc = og_meta.get("content", "")
            
    # 3. Fallback: Take first significant <p> tag
    if not desc:
        p_tag = soup.find("p")
        if p_tag:
            desc = p_tag.get_text()[:200]
            
    return utils.clean_text(desc)

def extract_pricing_info(soup: BeautifulSoup, text: str) -> str:
    """
    Heuristically searches for pricing-related information in the page text.
    
    Args:
        soup (BeautifulSoup): The parsed HTML object.
        text (str): The raw response text.
        
    Returns:
        str: Extracted pricing sentence or empty string.
    """
    pricing_keywords = [
        "free", "pricing", "per month", "per year", "/mo", "plan", 
        "enterprise", "trial", "subscribe", "$", "€", "£"
    ]
    
    # Split text into sentences/fragments
    fragments = re.split(r'[.\n\r]', text)
    
    for frag in fragments:
        if any(kw.lower() in frag.lower() for kw in pricing_keywords):
            cleaned_frag = utils.clean_text(frag)
            # Return first reasonable match
            if 10 < len(cleaned_frag) < 150:
                return cleaned_frag
                
    return ""

def scrape_page(result: dict) -> dict:
    """
    The main logic to scrape and parse a single search result.
    
    Args:
        result (dict): Search result with keys 'title', 'url', 'snippet'.
        
    Returns:
        dict: Complete record ready for Excel export.
    """
    url = result.get("url", "")
    
    # Prepare basic record structure (pre-filled with search result data as fallback)
    record = {
        "Title": result.get("title", ""),
        "Website Name": urlparse(url).netloc.replace("www.", ""),
        "Short Description": result.get("snippet", ""),
        "URL": url,
        "Category/Type": "General AI",
        "Pricing or Features": "Not extracted",
        "Date Scraped": datetime.now().strftime("%Y-%m-%d")
    }
    
    response = fetch_page(url)
    
    if response:
        try:
            # Use lxml for speed and robustness
            soup = BeautifulSoup(response.text, "lxml")
            
            # 1. Update Title from page tag if possible
            if soup.title and soup.title.string:
                record["Title"] = utils.clean_text(soup.title.string)
                
            # 2. Extract better description than the search snippet
            record["Short Description"] = extract_meta_description(soup)
            
            # 3. Extract pricing info
            record["Pricing or Features"] = extract_pricing_info(soup, response.text)
            
            # 4. Use utility to detect category based on gathered text
            combined_text = f"{record['Title']} {record['Short Description']}"
            record["Category/Type"] = utils.detect_category(combined_text)
            
            logger.info(f"Success: Scraped {url}")
        except Exception as e:
            logger.error(f"Parsing error for {url}: {e}")
            
    else:
        logger.debug(f"Partial success: Using search snippet fallback for {url}")
        
    return record

def scrape_all(search_results: list[dict]) -> list[dict]:
    """
    Loops through search results and scrapes each one with polite delays.
    
    Args:
        search_results (list[dict]): List of result dictionaries from search_engine.
        
    Returns:
        list[dict]: List of fully populated record dictionaries.
    """
    scraped_data = []
    
    for res in tqdm(search_results, desc="Scraping websites"):
        record = scrape_page(res)
        if record:
            scraped_data.append(record)
            
        # Rate limit politeness
        time.sleep(1)
        
    logger.info(f"Scraper finished. Processed {len(scraped_data)} records.")
    return scraped_data

if __name__ == "__main__":
    # Module test
    test_results = [
        {"title": "OpenAI", "url": "https://openai.com", "snippet": "Creator of ChatGPT."},
        {"title": "Github", "url": "https://github.com", "snippet": "Coding platform."}
    ]
    print("Testing Scraper module...")
    output = scrape_all(test_results)
    print(output)