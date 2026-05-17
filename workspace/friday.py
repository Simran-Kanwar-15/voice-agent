import os
import sys
import datetime
import pyttsx3
from dotenv import load_dotenv

# Ensure we can import execution modules
sys.path.append(os.path.join(os.path.dirname(__file__), 'execution'))
from execution import wake_word, ai_research_agent, browser_control

# Load env variables overriding system cache
load_dotenv(override=True)

# Init TTS
engine = pyttsx3.init()
engine.setProperty('rate', 170)

def speak(text):
    print(f"\n[Friday]: {text}")
    engine.say(text)
    engine.runAndWait()

def log_error_to_history(module, error_msg, attempted_fix, insight):
    date_str = datetime.datetime.now().strftime("%Y-%m-%d")
    log_line = f"- **{date_str}** | {module} | ERROR: {error_msg} | Fix: {attempted_fix} | Insight: {insight}\n"
    history_path = os.path.join(os.path.dirname(__file__), 'history.md')
    with open(history_path, 'a', encoding='utf-8') as f:
        f.write(log_line)

def route_command(command: str) -> bool:
    """Routes command based on keywords. Returns False to exit, True to continue."""
    cmd_lower = command.lower()
    
    if any(k in cmd_lower for k in ["stop", "exit", "quit", "goodbye"]):
        speak("Goodbye")
        print("\nFriday shutting down.")
        return False
        
    elif any(k in cmd_lower for k in ["research", "find", "what is", "tell me about"]):
        # Extract query
        query = command
        for k in ["research", "find out about", "find", "what is", "tell me about"]:
            if command.startswith(k):
                query = command.replace(k, "", 1).strip()
                break
        speak(f"Researching {query}...")
        result = ai_research_agent.run_agent(query)
        speak(result)
        
    elif any(k in cmd_lower for k in ["play", "youtube", "watch"]):
        query = command
        for k in ["play", "on youtube", "youtube", "watch"]:
            query = query.replace(k, "").strip()
        speak(f"Playing {query} on YouTube...")
        result = browser_control.open_youtube(query)
        speak(result)
        
    elif any(k in cmd_lower for k in ["open", "go to", "navigate"]):
        url = command
        for k in ["open", "go to", "navigate to", "navigate"]:
            url = url.replace(k, "").strip()
        url = url.replace(" dot ", ".").replace(" ", "")
        
        # Auto-append .com if the user just says "open facebook" instead of "open facebook.com"
        if "." not in url and url != "":
            url += ".com"
            
        speak(f"Opening {url}...")
        result = browser_control.open_url(url)
        speak(result)
        
    elif "search" in cmd_lower:
        speak("Search the web or YouTube?")
        
        # Inline active listening for clarification
        import speech_recognition as sr
        recognizer = sr.Recognizer()
        with sr.Microphone() as source:
            try:
                audio = recognizer.listen(source, timeout=5, phrase_time_limit=5)
                reply = recognizer.recognize_google(audio).lower()
                print(f"[User Reply]: {reply}")
                
                query = cmd_lower.replace("search", "").strip()
                if "youtube" in reply:
                    speak(f"Searching YouTube for {query}...")
                    res = browser_control.open_youtube(query)
                    speak(res)
                else:
                    speak(f"Searching the web for {query}...")
                    res = ai_research_agent.run_agent(query)
                    speak(res)
            except sr.WaitTimeoutError:
                speak("I didn't hear a reply. Cancelling search.")
            except Exception:
                speak("I couldn't understand that. Cancelling search.")
                
    else:
        speak("I didn't catch that. Try: research [topic], play [video], or open [site]")
        
    return True

def main():
    print(r"""
  _____   _____  _____  ____   ___  __   __ 
 |   __| |  __ \|_   _||  _ \ / _ \ \ \ / / 
 |  |__  | |__) | | |  | | \ | |_| | \ V /  
 |   __| |  _  /  | |  | | | |  _  |  | |   
 |  |    | | \ \ _| |_ | |_/ | | | |  | |   
 |__|    |_|  \_\_____||____/|_| |_|  |_|   
    """)
    
    speak("System initialized. I am online.")
    
    try:
        for command in wake_word.listen_loop():
            print(f"\n[User Command]: {command}")
            try:
                running = route_command(command)
                if not running:
                    break
            except Exception as e:
                print(f"[Error]: {e}")
                log_error_to_history(
                    module="Router",
                    error_msg=str(e),
                    attempted_fix="Caught exception in main loop, resuming.",
                    insight="Keyword router encountered an unexpected error processing a user command."
                )
                speak("I ran into an issue, trying again")
                continue
                
    except KeyboardInterrupt:
        speak("Goodbye")
        print("\nFriday shutting down.")
        sys.exit(0)

if __name__ == "__main__":
    main()
