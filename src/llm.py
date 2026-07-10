"""
llm.py
======
This file creates and returns the LLM (Large Language Model) connection.

WHY THIS FILE EXISTS:
The rest of our app (agent.py, tools.py, etc.) should never need to know
WHICH LLM provider we're using, or HOW to authenticate with it. They just
call get_llm() and get back a ready-to-use LLM object.

This is the "single responsibility principle": this file's ONLY job is
setting up the LLM connection - nothing about tools, memory, or UI.

BENEFIT: If you ever want to switch from Groq to OpenAI or another provider,
you only change THIS file. Nothing else in the project needs to change,
because everything else just calls get_llm() without caring about the details.
"""

import logging
from langchain_groq import ChatGroq

from src.config import GROQ_API_KEY, GROQ_MODEL_NAME, LLM_TEMPERATURE

# ---------------------------------------------------------
# Set up logging for this file
# ---------------------------------------------------------
# WHY: print() statements are fine for quick debugging, but "logging" is the
# professional standard. It lets us control HOW MUCH detail we see (debug,
# info, warning, error) and can be redirected to a file later without
# changing our code. Every serious Python project uses logging instead of print().
logger = logging.getLogger(__name__)


def get_llm() -> ChatGroq:
    """
    Creates and returns a configured ChatGroq LLM instance.

    Returns:
        ChatGroq: A ready-to-use LLM object that can generate text,
                  and (importantly for us) call tools.

    Raises:
        Exception: If the connection to Groq cannot be established
                   (e.g., invalid API key, network issue).

    Example:
        >>> llm = get_llm()
        >>> response = llm.invoke("What is the capital of France?")
        >>> print(response.content)
    """
    try:
        logger.info(f"Initializing Groq LLM with model: {GROQ_MODEL_NAME}")

        llm = ChatGroq(
            api_key=GROQ_API_KEY,
            model=GROQ_MODEL_NAME,
            temperature=LLM_TEMPERATURE,
        )

        logger.info("Groq LLM initialized successfully.")
        return llm

    except Exception as e:
        # WHY we catch and re-raise with more context:
        # If ChatGroq() fails deep inside the library, the raw error can be
        # cryptic. We log a clear message here so YOU (the developer) know
        # exactly what went wrong and where, before the error bubbles up.
        logger.error(f"Failed to initialize Groq LLM: {e}")
        raise


# ---------------------------------------------------------
# Quick manual test (only runs if you execute this file directly)
# ---------------------------------------------------------
# WHY: This lets us test JUST this file, in isolation, without needing
# the rest of the app (tools, memory, UI) built yet. Very useful for
# debugging - if something's wrong with the LLM connection specifically,
# you can catch it here before it gets buried under other code.
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)

    print("Testing LLM connection...\n")
    llm = get_llm()

    test_question = "In one sentence, what is LangChain?"
    print(f"Question: {test_question}\n")

    response = llm.invoke(test_question)
    print(f"Answer: {response.content}")