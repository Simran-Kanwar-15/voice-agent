import sys
import webbrowser
import requests
import re
from bs4 import BeautifulSoup
import urllib.parse
import os
import subprocess

def check_internet():
    """Simple check to see if the device has internet access."""
    try:
        requests.head('https://8.8.8.8', timeout=3)
        return True
    except requests.RequestException:
        return False

def format_url(url: str) -> str:
    """Ensures URL has a proper scheme."""
    if not url.startswith(('http://', 'https://')):
        return f"https://{url}"
    return url

def open_url(url: str) -> str:
    """
    Opens a URL in the system default browser.
    """
    if not check_internet():
        return "It seems you don't have an active internet connection."

    url = format_url(url)
    print(f"Opening {url} in browser...")
    
    try:
        if os.name == 'nt':  # Windows
            os.startfile(url)
        else:
            webbrowser.open(url)
    except Exception as e:
        print(f"Browser open error: {e}")
        webbrowser.open(url)
    
    return f"Opened {url}."

def open_tab(url: str) -> str:
    """
    Alias for open_url for natural language flexibility.
    """
    return open_url(url)

def open_youtube(query: str) -> str:
    """
    Scrapes YouTube search results to find and play the first video for a given query.
    Falls back to the search results page if structure changes or scraping fails.
    """
    if not check_internet():
        return "It seems you don't have an active internet connection."
        
    encoded_query = urllib.parse.quote(query)
    search_url = f"https://www.youtube.com/results?search_query={encoded_query}"
    
    # Required to avoid YouTube's automated request blocks
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
    }
    
    print(f"Searching YouTube for: {query}...")
    
    try:
        response = requests.get(search_url, headers=headers, timeout=10)
        
        if response.status_code != 200:
            print("YouTube returned a non-200 status code. Falling back to search page.")
            webbrowser.open(search_url)
            return "I opened the YouTube search results."
            
        soup = BeautifulSoup(response.text, 'html.parser')
        
        # Strategy 1: Look for standard /watch?v= href tags
        watch_link = None
        for a_tag in soup.find_all('a', href=True):
            href = a_tag['href']
            # Avoid extracting channel links or playlist indices, ensure it's a raw video
            if '/watch?v=' in href and 'list=' not in href:
                watch_link = href
                break
                
        if watch_link:
            full_url = f"https://www.youtube.com{watch_link}" if watch_link.startswith('/') else watch_link
            print(f"Playing YouTube: {full_url}")
            try:
                if os.name == 'nt':
                    os.startfile(full_url)
                else:
                    webbrowser.open(full_url)
            except Exception as e:
                webbrowser.open(full_url)
            return "Playing your requested video on YouTube."
            
        # Strategy 2: Fallback for YouTube's SPA architecture (JSON injection)
        # Because modern YouTube serves a JS shell, standard hrefs might be missing.
        video_ids = re.findall(r'"videoId":"([a-zA-Z0-9_-]{11})"', response.text)
        if video_ids:
            watch_url = f"https://www.youtube.com/watch?v={video_ids[0]}"
            print(f"Playing YouTube: {watch_url}")
            try:
                if os.name == 'nt':
                    os.startfile(watch_url)
                else:
                    webbrowser.open(watch_url)
            except:
                webbrowser.open(watch_url)
            return "Playing your requested video on YouTube."
        
        # Strategy 3: Graceful Failure
        print("Could not parse YouTube HTML structure. Falling back to search page.")
        try:
            if os.name == 'nt':
                os.startfile(search_url)
            else:
                webbrowser.open(search_url)
        except:
            webbrowser.open(search_url)
        return "I opened the YouTube search results for you."
            
    except requests.RequestException as e:
        print(f"Network error during YouTube scrape: {e}")
        # Even if scrape fails, opening the search URL in the browser might work locally
        try:
            if os.name == 'nt':
                os.startfile(search_url)
            else:
                webbrowser.open(search_url)
        except:
            webbrowser.open(search_url)
        return "There was a network error, but I opened the search tab anyway."

def open_local_app(app_name: str) -> str:
    """
    Launches a local desktop application on Windows.
    Falls back to opening as a website in the default browser if no local app is mapped.
    """
    app_name_clean = app_name.lower().strip()
    
    # Map common natural language names to their Windows executable commands
    app_map = {
        "chrome": "start chrome",
        "google chrome": "start chrome",
        "vs code": "start code",
        "vscode": "start code",
        "visual studio code": "start code",
        "notepad": "start notepad",
        "calculator": "start calc",
        "calc": "start calc",
        "explorer": "start explorer",
        "file explorer": "start explorer",
        "cmd": "start cmd",
        "powershell": "start powershell",
        "terminal": "start cmd"
    }
    
    if app_name_clean in app_map:
        print(f"Launching local application: {app_name_clean}...")
        try:
            if os.name == 'nt':
                subprocess.Popen(f"cmd /c {app_map[app_name_clean]}", shell=True)
            else:
                subprocess.Popen([app_map[app_name_clean].replace("start ", "")], shell=True)
            return f"I opened {app_name} for you."
        except Exception as e:
            print(f"Local app launch error for {app_name}: {e}")
            # Fall back to opening as a web search / web page
            webbrowser.open(f"https://{app_name_clean.replace(' ', '')}.com")
            return f"I had trouble launching {app_name} locally, so I opened its website."
            
    # Intelligent fallback for popular sites if they say "open spotify" or "open music"
    web_mapping = {
        "music": "https://spotify.com",
        "spotify": "https://spotify.com",
        "youtube": "https://youtube.com",
        "google": "https://google.com",
        "github": "https://github.com"
    }
    
    if app_name_clean in web_mapping:
        url = web_mapping[app_name_clean]
        print(f"Opening web fallback for {app_name_clean}: {url}")
        open_url(url)
        return f"I opened {app_name} in your web browser."
        
    # General fallback
    url_candidate = app_name_clean.replace(" ", "")
    if "." not in url_candidate:
        url_candidate += ".com"
    print(f"No local app found. Opening website fallback: {url_candidate}")
    open_url(url_candidate)
    return f"I opened {app_name} in your browser."

if __name__ == "__main__":
    # Allow quick testing via command line arguments
    if len(sys.argv) > 1:
        test_query = " ".join(sys.argv[1:])
    else:
        test_query = "lofi beats"
        
    print(f"Testing YouTube search with query: '{test_query}'\n")
    open_youtube(test_query)
