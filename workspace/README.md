# Friday AI Agent (formerly Exquisite)

Friday is an autonomous, voice-activated AI assistant built on the PCE (Plan, Coordinate, Execute) architecture. She can perform complex deep-web research using AI extraction, navigate to URLs, and play YouTube videos entirely via natural voice commands.

## Installation

1. Ensure you have Python 3.9+ installed.
2. Install the necessary system dependencies (on Linux, you may need `portaudio19-dev` and `espeak`).
3. Install the Python packages:
   ```bash
   pip install -r requirements.txt
   ```
4. Fill in your environment variables:
   Copy `.env.example` to a new file named `.env` and fill in your ScrapingDog API Key.

## Usage

Run the master entry point script from your terminal:
```bash
python -u friday.py
```
*(We recommend the `-u` flag to ensure terminal output is unbuffered and prints in real-time.)*

Wait for Friday to calibrate to the ambient background noise. Once the console prints "Ready", simply speak her name:
**"Hey Friday"**

After she replies "Yes, how can I help?", you can use the following commands:

### Example Voice Commands:
- **Researching**: "Tell me about the latest AI breakthroughs" or "Research quantum computing"
- **Web Browsing**: "Open linkedin.com" or "Navigate to github.com"
- **YouTube**: "Play lofi beats on YouTube"
- **Ambiguous Search**: "Search for python tutorials" (She will ask you if you mean web or YouTube)
- **Shutdown**: "Exit", "Stop", or "Quit"
