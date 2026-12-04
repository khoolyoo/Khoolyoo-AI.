# Khoolyoo AI Android

This is the native Android app project (Kivy + embedded Python runtime), not the earlier Flask localhost page.

## What it does
- Runs as a standalone Android app after packaging; Pydroid 3 is not needed at runtime.
- Connects directly to FreeModel at `https://freemodel.in/v1`.
- Fetches the model list from `/models`.
- Sends chat requests to `/chat/completions`.
- Keeps chat context in memory and saves the current conversation in the app-private data folder.

## Build
The official Kivy Android route uses `python-for-android`; Buildozer automates the Android SDK/NDK setup and APK packaging. Buildozer is intended for Linux/macOS, not Pydroid 3 on Android. See:
- https://kivy.org/doc/stable/guide/android.html
- https://kivy.org/doc/stable/guide/packaging-android.html

This project includes `buildozer.spec`. It is source code, not a compiled APK yet. Note: `requests` is intentionally not in `requirements`; the app uses `urllib` only.

## API key
Enter your FreeModel key in the app at runtime. Do not put it in source code or share screenshots containing it. The current version keeps it in app memory only (you re-enter it after restarting).

## Important limitations in this first native build
- Responses are currently non-streaming.
- The history file is saved privately, but a history browser / multiple named chats is not implemented yet.
- The UI is a functional first native prototype; typography and Arabic shaping can be improved in a later pass.
