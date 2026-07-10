"""
app.py
======
This is the LAUNCHER file for the Streamlit web app - the actual entry
point you run to start the visual chat interface.

WHY THIS FILE EXISTS (and why it's so short):
Notice how tiny this file is! That's intentional and a sign of GOOD
architecture. All the real UI logic lives in frontend/chat_ui.py, and
all the AI logic lives in src/. This file's ONLY job is to import the
UI-building function and call it - like a light switch that turns on
a fully pre-wired room.

WHY WE NEED THIS SEPARATE FROM frontend/chat_ui.py:
Streamlit specifically looks for a script to run via `streamlit run <file>`.
By convention, we keep that launcher script at the project ROOT (app.py)
while the actual UI-building code lives inside the frontend/ package.
This mirrors the same pattern as main.py (Step 12) being a thin launcher
for the terminal version.

HOW TO RUN THIS:
    streamlit run app.py
This will open your default web browser automatically to the app
(usually at http://localhost:8501).
"""

from frontend.chat_ui import run_chat_app

if __name__ == "__main__":
    run_chat_app()