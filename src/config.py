"""
config.py
=========
This file is the CENTRAL place where our app's settings live.

WHY THIS FILE EXISTS:
Instead of every file (llm.py, tools.py, agent.py...) separately reading
the .env file, they all import from HERE. This means:
  1. If we ever rename an environment variable, we only change it in ONE place.
  2. We can add validation/error-checking in ONE place.
  3. Anyone reading this file gets a full picture of what settings the app needs.

This is a common professional pattern called "centralized configuration".
"""

import os
from dotenv import load_dotenv

# ---------------------------------------------------------
# STEP 1: Load the .env file into the environment
# ---------------------------------------------------------
# load_dotenv() reads the .env file in your project root and makes its
# key=value pairs available via os.getenv(). It does nothing if .env
# is missing, so we check for missing keys ourselves below.
load_dotenv()


# ---------------------------------------------------------
# STEP 2: Read the actual keys from the environment
# ---------------------------------------------------------
GROQ_API_KEY: str | None = os.getenv("GROQ_API_KEY")
TAVILY_API_KEY: str | None = os.getenv("TAVILY_API_KEY")


# ---------------------------------------------------------
# STEP 3: Validate that the keys actually exist
# ---------------------------------------------------------
# WHY: If someone forgets to fill in .env, the app would fail LATER with a
# confusing error deep inside some library. It's much better to fail EARLY,
# right here at startup, with a clear message telling them exactly what's wrong.

if not GROQ_API_KEY:
    raise ValueError(
        "GROQ_API_KEY is missing! "
        "Please add it to your .env file. "
        "Get a free key at https://console.groq.com"
    )

if not TAVILY_API_KEY:
    raise ValueError(
        "TAVILY_API_KEY is missing! "
        "Please add it to your .env file. "
        "Get a free key at https://tavily.com"
    )


# ---------------------------------------------------------
# STEP 4: Other app-wide constants/settings
# ---------------------------------------------------------
# Keeping these here (instead of hardcoding them inside agent.py or llm.py)
# means we can tweak the model or behavior in ONE place later.

# The exact Groq model our LLM will use.
# We use "openai/gpt-oss-120b" instead of a plain "versatile" chat model
# because it has noticeably more RELIABLE tool/function calling - the
# "versatile" models occasionally generate malformed tool-call syntax
# (see src/agent.py's retry logic for how we handle this if it still
# happens occasionally - it's a known quirk across ALL LLM tool-calling,
# not unique to any one model).
GROQ_MODEL_NAME: str = "openai/gpt-oss-120b"

# Controls "creativity" of the LLM's responses.
# 0.0 = very deterministic/factual, 1.0 = very random/creative.
# For an assistant that answers factual questions, we want it fairly low.
LLM_TEMPERATURE: float = 0.3

# Maximum number of past messages to keep in memory (Step 9 will use this).
MAX_MEMORY_MESSAGES: int = 20

# App display name (used in the Streamlit UI title, Step 13).
APP_NAME: str = "Live AI Assistant"