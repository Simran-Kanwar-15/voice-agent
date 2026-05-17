import os
import threading
import pyttsx3
import json
import google.generativeai as genai
from dotenv import load_dotenv
from wake_word import listen_loop
from ai_research_agent import run_agent
from browser_control import open_url, open_youtube, open_local_app

# Load environment variables with absolute path to workspace .env
env_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".env"))
load_dotenv(dotenv_path=env_path, override=True)

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

if GEMINI_API_KEY:
    genai.configure(api_key=GEMINI_API_KEY)
    # Using the flash model for faster responses
    model = genai.GenerativeModel('gemini-2.5-flash')
else:
    model = None
    print("WARNING: GEMINI_API_KEY is not set in .env. Assistant will not be able to process commands.")

# Initialize thread-safe TTS queue
import queue
_tts_queue = queue.Queue()

def _tts_worker():
    # Initialize COM for Windows on this worker thread
    try:
        import pythoncom
        pythoncom.CoInitialize()
    except Exception as e:
        print(f"COM initialization note: {e}")
        
    try:
        engine = pyttsx3.init()
        engine.setProperty('rate', 175)
    except Exception as e:
        print(f"Error initializing TTS engine in worker thread: {e}")
        engine = None

    while True:
        text = _tts_queue.get()
        if text is None:  # Shutdown signal
            break
        print(f"\n[Friday]: {text}")
        if engine:
            try:
                # SAPI5 requires clean loop states; since we are only running on this thread,
                # we don't have multi-threaded state conflicts, but we handle errors gracefully.
                if hasattr(engine, '_inLoop') and engine._inLoop:
                    try:
                        engine.endLoop()
                    except:
                        pass
                engine.say(text)
                engine.runAndWait()
            except Exception as e:
                print(f"TTS Worker Speech Error: {e}")
                # Try to re-initialize on error
                try:
                    engine = pyttsx3.init()
                    engine.setProperty('rate', 175)
                except:
                    engine = None
        _tts_queue.task_done()

# Start the dedicated TTS background thread
_tts_thread = threading.Thread(target=_tts_worker, daemon=True)
_tts_thread.start()

def speak(text):
    """Speaks the text aloud and prints it to the terminal with thread safety."""
    _tts_queue.put(text)

def parse_and_route(command):
    """
    Checks for high-speed local keyword commands first to execute instantly (0-latency).
    Falls back to Gemini API to parse complex or conversational commands.
    Returns (continue_bool, intent, data)
    """
    import re
    cmd_lower = command.lower().strip()
    
    # Clean any wake word prefixes dynamically (supports commas, spaces, punctuation!)
    # Matches "hey friday", "hey, friday", "friday,", etc. at the start of string
    cmd_clean = re.sub(r'^(hey[,.?!]*\s+)?friday[,.?!]*\s*', '', cmd_lower, flags=re.IGNORECASE)
    
    # Strip any remaining leading/trailing spaces or punctuation (crucial for URL mapping!)
    cmd_clean = cmd_clean.strip().rstrip(",.?! ").lstrip(",.?! ")
    
    # --- 1. HIGH-SPEED LOCAL KEYWORD PARSER (0-Latency Siri mode) ---
    
    # Direct play command
    if cmd_clean.startswith(("play ", "play on youtube ")):
        query = cmd_clean.replace("play on youtube ", "", 1).replace("play ", "", 1).strip()
        speak(f"Playing {query} on YouTube...")
        result = open_youtube(query)
        speak(result)
        return True, "play_youtube", query
        
    # Direct research command (Ultra-robust intent classification)
    is_research = False
    if "research" in cmd_clean:
        is_research = True
    elif cmd_clean.startswith((
        "do research", "do a research", "find out about", "tell me about", 
        "tell me the", "tell me tje", "tell me", "search for", "find out", 
        "find best", "search best", "do a research of", "do research on"
    )):
        is_research = True
    elif any(kw in cmd_clean for kw in ["best ai", "top ai", "generation image", "generating images", "best tools", "beast ai"]):
        is_research = True

    if is_research:
        query = cmd_clean
        # Strip common research command prefixes to get the pure search query
        for prefix in [
            "do a research of ", "do research of ", "do research on ", "do a research on ",
            "research of ", "research on ", "research ", "find out about ", "tell me about ",
            "tell me tje ", "tell me the ", "tell me ", "search for ", "find out ", "find ", "search "
        ]:
            if query.startswith(prefix):
                query = query.replace(prefix, "", 1).strip()
                break
        speak(f"Initiating research mission for {query}...")
        return True, "research", query
        
    # Direct open app / website command
    elif cmd_clean.startswith(("open ", "go to ", "navigate to ")):
        target = cmd_clean
        for prefix in ["open ", "go to ", "navigate to "]:
            if target.startswith(prefix):
                target = target.replace(prefix, "", 1).strip()
                break
        
        # Open local app or fallback to website instantly
        speak(f"Opening {target}...")
        result = open_local_app(target)
        speak(result)
        intent_type = "open_url" if ("browser" in result or "website" in result) else "open_app"
        return True, intent_type, target
        
    # Direct stop/exit commands
    elif any(k in cmd_clean for k in ["stop", "exit", "quit", "goodbye"]):
        speak("Shutting down the Friday system. Goodbye.")
        return False, "exit", None

    # --- 2. COMPLEX COMMANDS (FALLBACK TO GEMINI BRAIN) ---
    if not model:
        speak("I am missing my Gemini API key, so I cannot process your command.")
        return True, "error", "Missing API key"

    prompt = f"""
    You are the brain of a voice assistant named Friday.
    The user said: "{command}"
    
    Decide what the user wants to do. You must return exactly one of the following JSON formats:
    
    1. If they want to research a topic or ask for factual information from the web:
    {{"intent": "research", "query": "the concise search query"}}
    
    2. If they want to open a specific website URL:
    {{"intent": "open_url", "url": "the website url, e.g. github.com"}}
    
    3. If they want to play a youtube video:
    {{"intent": "play_youtube", "query": "the video to search for"}}
    
    4. If they want to open or launch a local desktop application or tool (e.g. Chrome, VS Code, Notepad, Calculator, Command Prompt, etc.):
    {{"intent": "open_app", "app_name": "the application name, e.g. chrome, vscode, notepad, calculator"}}
    
    5. If they want to stop, exit, sleep, or say goodbye:
    {{"intent": "exit"}}
    
    6. If it's just a general question or conversational chat:
    {{"intent": "chat", "response": "Your conversational response here as Friday"}}
    
    Return ONLY valid JSON without Markdown formatting.
    """
    
    try:
        response = model.generate_content(prompt)
        text = response.text.strip()
        
        # Clean up markdown JSON wrappers if Gemini returns them
        if text.startswith("```json"):
            text = text[7:-3].strip()
        elif text.startswith("```"):
            text = text[3:-3].strip()
            
        data = json.loads(text)
        intent = data.get("intent")
        
        if intent == "research":
            topic = data.get("query", "")
            speak(f"Initiating research mission for {topic}...")
            return True, "research", topic
        elif intent == "open_url":
            url = data.get("url", "")
            result = open_url(url)
            speak(result)
            return True, "open_url", url
        elif intent == "play_youtube":
            query = data.get("query", "")
            speak(f"Searching YouTube for {query}...")
            result = open_youtube(query)
            speak(result)
            return True, "play_youtube", query
        elif intent == "open_app":
            app_name = data.get("app_name", "")
            speak(f"Opening {app_name}...")
            result = open_local_app(app_name)
            speak(result)
            return True, "open_app", app_name
        elif intent == "exit":
            speak("Shutting down the Friday system. Goodbye.")
            return False, "exit", None
        elif intent == "chat":
            resp = data.get("response", "I'm not sure how to respond to that.")
            speak(resp)
            return True, "chat", resp
        else:
            speak("I didn't quite understand what to do with that.")
            return True, "chat", "I didn't quite understand what to do with that."
            
    except Exception as e:
        print(f"Gemini API Error: {e}")
        speak("I encountered an error while trying to process your command using my brain.")
        return True, "error", str(e)

def main():
    speak("Friday system initialized and listening.")
    
    # listen_loop automatically waits for the wake word, speaks "Yes?", and yields the command
    for command in listen_loop():
        print(f"[User Command]: {command}")
        result = parse_and_route(command)
        running = result[0] if isinstance(result, tuple) else result
        if not running:
            break
                 
if __name__ == "__main__":
    main()
