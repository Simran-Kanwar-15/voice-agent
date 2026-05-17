# Friday Coordinator Workflow

The master workflow for Friday operates as follows:

1. **Wake Word Detection**: Friday constantly listens and wakes on the phrase **"Hey Friday"**.
2. **Command Listening**: Once awake, it listens for a specific user command (e.g., "research [topic]", "open tab [url]", "play YouTube [video]").
3. **Command Routing**: The coordinator parses the intent and routes the command to the correct execution script.
4. **Response**: After the execution script completes, the coordinator returns a spoken or printed response to the user.

## Final Integration Constraints
- **Routing Overrides**: Hardcoded keyword matching is lightning fast but brittle; LLM routing (`coordinator.py` using Gemini) is highly resilient but requires a network call. The system supports both depending on whether `friday.py` or `coordinator.py` is invoked.
- **Microphone Locks**: When testing, developers must ensure multiple Python instances aren't actively fighting for the `PyAudio` lock, or speech will be silently ignored.
- **Python Buffering**: To see real-time console prints from background generator loops, the system must be executed with `python -u`.
