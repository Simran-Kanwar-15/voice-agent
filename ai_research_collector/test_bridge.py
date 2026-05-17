import requests
import time

def test_voice():
    url = "http://127.0.0.1:8000/voice-command"
    
    # Test a simple chat command
    print("Sending 'Hello Friday'...")
    payload = {"command": "Hello Friday"}
    try:
        r = requests.post(url, json=payload)
        print(f"Status: {r.status_code}, Response: {r.json()}")
    except Exception as e:
        print(f"Error: {e}")

    # Test a research command
    time.sleep(2)
    print("\nSending 'Research AI agents'...")
    payload = {"command": "Research AI agents"}
    try:
        r = requests.post(url, json=payload)
        print(f"Status: {r.status_code}, Response: {r.json()}")
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    test_voice()
