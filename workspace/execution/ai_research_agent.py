import os
import requests
import time
import pyttsx3
import json
from datetime import datetime
from dotenv import load_dotenv

# Load environment variables (override existing cached env vars)
load_dotenv(override=True)

# Setup TTS Engine
engine = pyttsx3.init()
engine.setProperty('rate', 170)

def speak_result(text: str):
    """Speaks the final summary aloud and prints it to the terminal."""
    print(f"\n[Friday AI Agent]:\n{text}")
    engine.say(text)
    engine.runAndWait()

def log_agent_step(step_description: str):
    """Logs each agent action to scratch/agent_log.txt with a timestamp."""
    log_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'scratch')
    os.makedirs(log_dir, exist_ok=True)
    
    log_file = os.path.join(log_dir, 'agent_log.txt')
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    with open(log_file, 'a', encoding='utf-8') as f:
        f.write(f"[{timestamp}] {step_description}\n")
    print(f"[{timestamp}] {step_description}")

def scrape_with_ai(url: str, query: str, api_key: str, retries=1) -> str:
    """Uses ScrapingDog's AI endpoint to extract an answer for the query from the URL."""
    endpoint = "https://api.scrapingdog.com/scrape"
    params = {
        "api_key": api_key,
        "url": url,
        "ai_query": f"Extract information related to: {query}",
        "dynamic": "true"  # Required for JS-heavy news sites
    }
    
    log_agent_step(f"Executing AI scrape on {url}...")
    
    try:
        response = requests.get(endpoint, params=params, timeout=90)
        
        # Rate limit handling
        if response.status_code == 429 and retries > 0:
            log_agent_step("Rate limit (429) hit. Waiting 5 seconds before retrying...")
            time.sleep(5)
            return scrape_with_ai(url, query, api_key, retries=retries-1)
            
        if response.status_code == 200:
            # Depending on ScrapingDog's AI query behavior, it may return JSON with 'ai_data' or plain text
            try:
                data = response.json()
                ai_answer = data.get("ai_data", data.get("ai_response", data.get("text", "")))
            except ValueError:
                # Fallback to pure text if JSON parsing fails
                ai_answer = response.text
                
            return str(ai_answer).strip()
        else:
            log_agent_step(f"AI scrape failed with status code {response.status_code}.")
            return ""
            
    except requests.RequestException as e:
        log_agent_step(f"Network error during AI scrape: {e}")
        return ""

def run_agent(query: str, depth: int = 2) -> str:
    """
    Autonomous AI Research Agent.
    1. Fetches top 5 search results.
    2. Uses ScrapingDog's AI extraction on top `depth` URLs.
    3. Synthesizes a consolidated final answer.
    """
    log_agent_step(f"--- Starting Autonomous AI Research Session for: '{query}' ---")
    
    api_key = os.getenv("SCRAPINGDOG_API_KEY")
    if not api_key:
        error_msg = "ScrapingDog API key is missing. Please check your .env file."
        log_agent_step(error_msg)
        return error_msg
        
    # Step 1: Fetch top search results
    log_agent_step("Step 1: Fetching top search results...")
    search_params = {
        "api_key": api_key,
        "query": query,
        "results": 5,
        "country": "us"
    }
    
    try:
        search_response = requests.get("https://api.scrapingdog.com/google", params=search_params, timeout=15)
        if search_response.status_code == 401:
            err = "ScrapingDog API key is unauthorized or expired. Please update SCRAPINGDOG_API_KEY in your .env file."
            log_agent_step(err)
            return err
        elif search_response.status_code != 200:
            err = f"Failed to fetch search results. Status: {search_response.status_code}"
            log_agent_step(err)
            return err
            
        search_data = search_response.json()
        organic_results = search_data.get("organic_data", search_data.get("organic_results", []))
        
        if not organic_results:
            log_agent_step("No search results found.")
            return f"I couldn't find any results for '{query}'."
            
        links = [res.get("link") for res in organic_results if res.get("link")]
        top_links = links[:depth]
        log_agent_step(f"Found {len(links)} links. Proceeding with top {len(top_links)} URLs for deep AI extraction.")
        
    except Exception as e:
        log_agent_step(f"Error during Google Search phase: {e}")
        return "An error occurred while finding sources."
        
    # Steps 2 & 3: Deep AI Scrape on top `depth` results
    collected_answers = []
    source_links_used = []
    
    for url in top_links:
        log_agent_step(f"Step 2: Processing {url}...")
        answer = scrape_with_ai(url, query, api_key)
        # Avoid empty or blocked proxy responses
        if answer and len(answer) > 20 and "Access Denied" not in answer:
            collected_answers.append(answer)
            source_links_used.append(url)
            
    # Step 4: Synthesize Final Answer
    log_agent_step("Step 4: Synthesizing final multi-source answer...")
    if not collected_answers:
        msg = "I scanned the top sources but could not extract a meaningful answer. The sites may have blocked the AI agent."
        log_agent_step(msg)
        return msg
        
    # Combine answers, splitting into sentences and deduplicating naive repetitions
    seen_sentences = set()
    synthesized_text = []
    
    for answer_block in collected_answers:
        # Simple sentence tokenization based on periods
        sentences = [s.strip() for s in answer_block.replace('?', '.').replace('!', '.').split('.') if len(s.strip()) > 10]
        for sentence in sentences:
            if sentence.lower() not in seen_sentences:
                seen_sentences.add(sentence.lower())
                synthesized_text.append(sentence + ".")
                
    # Group sentences into paragraphs for clean formatting (e.g., 4 sentences per paragraph)
    paragraphs = []
    for i in range(0, len(synthesized_text), 4):
        paragraphs.append(" ".join(synthesized_text[i:i+4]))
        
    final_summary = "\n\n".join(paragraphs)
    
    # Step 5: Return Clean Summary with Sources
    sources_formatted = "\n".join([f"- {url}" for url in source_links_used])
    final_output = f"Here is what I found about '{query}':\n\n{final_summary}\n\nSources used:\n{sources_formatted}"
    
    log_agent_step("Research session complete.")
    return final_output

if __name__ == "__main__":
    import sys
    test_query = " ".join(sys.argv[1:]) if len(sys.argv) > 1 else "What are the latest AI breakthroughs?"
    result = run_agent(test_query, depth=2)
    speak_result(result)
