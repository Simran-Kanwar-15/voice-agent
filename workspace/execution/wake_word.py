"""
Wake Word Execution Module for Friday.

Dependencies:
- SpeechRecognition (`pip install SpeechRecognition`)
- PyAudio (`pip install pyaudio`)
- pyttsx3 (`pip install pyttsx3`)

How to run standalone:
    python wake_word.py

What it returns:
    The `listen_loop()` function is a generator that yields the user's spoken command (string) 
    after the wake word has been successfully triggered. If run standalone, it will print the command.
"""

import speech_recognition as sr
import pyttsx3
import sys
import time

# Initialize Text-to-Speech Engine
engine = pyttsx3.init()
engine.setProperty('rate', 170)

def speak(text):
    """Speaks the provided text using pyttsx3."""
    engine.say(text)
    engine.runAndWait()

def on_wake():
    """Callback function executed immediately after the wake word is detected."""
    print("Friday is listening...")
    speak("Yes, how can I help?")

def listen_loop():
    """
    Runs in a continuous loop listening for 'hey friday'.
    Yields the command spoken after the wake word.
    """
    recognizer = sr.Recognizer()
    
    with sr.Microphone() as source:
        # Calibrate for ambient noise once on startup
        print("Calibrating for ambient noise... Please wait.")
        recognizer.adjust_for_ambient_noise(source, duration=2)
        print(f"Energy threshold calibrated to: {recognizer.energy_threshold}")
        print("Ready. Say 'Hey Friday' to wake me up.")
        
        while True:
            try:
                # 1. Listen for Wake Word (passive loop)
                audio_wake = recognizer.listen(source, timeout=None, phrase_time_limit=3)
                
                try:
                    wake_text = recognizer.recognize_google(audio_wake).lower()
                    print(f"[Debug] I heard: '{wake_text}'")
                    
                    if "friday" in wake_text:
                        on_wake()
                        
                        # 2. Listen for Command (active mode)
                        try:
                            # 8 second timeout for the next command as specified
                            audio_cmd = recognizer.listen(source, timeout=8, phrase_time_limit=10)
                            command = recognizer.recognize_google(audio_cmd).lower()
                            yield command
                        except sr.WaitTimeoutError:
                            print("[Timeout] No command heard after wake word.")
                        except sr.UnknownValueError:
                            print("[Error] I couldn't understand the command.")
                        except sr.RequestError as e:
                            print(f"[Network Error] Google Speech API request failed: {e}")
                            
                except sr.UnknownValueError:
                    # Normal behavior for passive listening if it hears background noise
                    pass
                except sr.RequestError as e:
                    print(f"[Network Error] Could not connect to Google Speech API: {e}")
                    print("Pausing for 5 seconds to wait for network recovery...")
                    time.sleep(5)
                    
            except KeyboardInterrupt:
                print("\n[Shutting down] Keyboard interrupt received. Exiting...")
                sys.exit(0)
            except Exception as e:
                print(f"[Unexpected Error] {e}")

if __name__ == "__main__":
    # Example standalone usage
    for user_command in listen_loop():
        print(f"User command received: {user_command}")
        if user_command in ["exit", "stop", "quit"]:
            break
