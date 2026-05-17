import os
import requests
from bs4 import BeautifulSoup
from dotenv import load_dotenv

# Load environment variables (automatically finds nearest .env)
load_dotenv(override=True)

def research_topic(query):
    """
    Researches a topic using ScrapingDog API's Google Search endpoint,
    then scrapes the top result's body text for a summary.
    """
    if not query:
        return "I need a clearer topic to research."
        
    api_key = os.getenv("SCRAPINGDOG_API_KEY")
    if not api_key:
        return "ScrapingDog API key is missing. Please check your .env file."
        
    print(f"Researching: {query}")
    
    # Step 1: Perform Google Search via ScrapingDog
    search_endpoint = "https://api.scrapingdog.com/google"
    search_params = {
        "api_key": api_key,
        "query": query,
        "results": 5,
        "country": "us"
    }
    
    try:
        search_response = requests.get(search_endpoint, params=search_params, timeout=15)
        
        if search_response.status_code == 401:
            return "ScrapingDog API key is invalid."
        elif search_response.status_code != 200:
            return f"Search API failed with status {search_response.status_code}."
            
        search_data = search_response.json()
        organic_results = search_data.get("organic_data", search_data.get("organic_results", []))
        
        if not organic_results:
            return f"I couldn't find any search results for {query}."
            
        # Parse and extract title, snippet, and link for each result
        parsed_results = []
        for res in organic_results:
            title = res.get("title", "")
            snippet = res.get("snippet", "")
            link = res.get("link", "")
            if link:
                parsed_results.append({"title": title, "snippet": snippet, "link": link})
                
        if not parsed_results:
            return f"I found results for {query}, but they didn't contain readable links."
            
        # Get the top result
        top_result = parsed_results[0]
        top_link = top_result["link"]
        top_snippet = top_result["snippet"]
        
        print(f"Top result found: {top_result['title']} ({top_link})")
        print("Scraping top result for deeper content...")
        
        # Step 2: Scrape the Top Result URL
        scrape_endpoint = "https://api.scrapingdog.com/scrape"
        scrape_params = {
            "api_key": api_key,
            "url": top_link,
            "dynamic": "false"
        }
        
        scrape_response = requests.get(scrape_endpoint, params=scrape_params, timeout=20)
        
        if scrape_response.status_code != 200:
            # Fallback to snippet if scraping fails
            return f"Here is what I found about {query}: {top_snippet}"
            
        # Step 3: Parse HTML and extract <p> tags
        try:
            soup = BeautifulSoup(scrape_response.text, 'html.parser')
            paragraphs = soup.find_all('p')
            
            # Extract text and join
            text_blocks = [p.get_text(strip=True) for p in paragraphs if p.get_text(strip=True)]
            full_text = " ".join(text_blocks)
            
            if not full_text:
                return f"Here is what I found about {query}: {top_snippet}"
                
            # Truncate to max 500 words
            words = full_text.split()
            if len(words) > 500:
                summary = " ".join(words[:500]) + "..."
            else:
                summary = full_text
                
            return f"Here is what I found about {query}: {summary}"
            
        except Exception as parse_err:
            print(f"[Error] HTML Parsing failed: {parse_err}")
            return f"Here is what I found about {query}: {top_snippet}"
            
    except requests.RequestException as e:
        return "There was a network error while trying to research the topic."
    except ValueError as e:
        return "Failed to parse the API response data."
