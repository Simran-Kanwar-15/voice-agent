# Wake Word Detection

## Detection Mechanism
- Friday uses the `SpeechRecognition` library to detect the wake word.
- This approach operates locally using the `recognize_google()` web API under the hood, so **no API key is needed**.

## Post-Wake Action
- Once the phrase **"Hey Friday"** is heard, the system triggers the `on_wake()` callback, prints "Friday is listening...", and uses `pyttsx3` to speak "Yes, how can I help?".
- It then transitions to an active listening state for up to 8 seconds to capture the command.

## Edge Cases Handled
- **Background Noise**: Requires dynamic ambient noise adjustment before listening.
- **False Triggers**: Must strictly match "hey friday" (case-insensitive).
- **Silence Timeout**: If the wake word is triggered but no command follows within 8 seconds (`sr.WaitTimeoutError`), it handles the timeout gracefully and returns to passive listening mode.
- **Network / Speech Errors**: Handles `sr.UnknownValueError` (unintelligible speech) and `sr.RequestError` (no internet connectivity).
- **Graceful Exit**: Handles `KeyboardInterrupt` for clean shutdown.

## Constraints & Quirks Discovered
- **PyAudio Installation**: `pyaudio` relies on C-extensions. On Windows, it usually installs cleanly via precompiled wheels, but on Linux/macOS, it requires installing system libraries (e.g., `sudo apt-get install portaudio19-dev python3-pyaudio`) before `pip install pyaudio` will work.
- **Network Dependency**: Because we use `recognize_google()` for wake-word detection (to avoid API keys), there is a strict dependency on an active internet connection even for the passive wake-word phase. A truly offline wake-word would require a different engine like `pocketsphinx` or `vosk`.
- **pyttsx3 Quirks**: On Linux systems, `pyttsx3` may require the `espeak` library to be installed on the host OS.
