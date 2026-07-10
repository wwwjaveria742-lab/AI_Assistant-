"""
tools.py
========
This file defines all the TOOLS our AI agent can use.

WHY THIS FILE EXISTS:
An LLM by itself only knows things up to its training cutoff date, and
can't access the internet, do reliable math, or check the current time.
"Tools" are just normal Python functions that we expose to the LLM so it
can call them when needed.

HOW LANGCHAIN TOOLS WORK:
We use the @tool decorator from LangChain. This does two things:
  1. Turns a normal Python function into something the LLM can "see" and call.
  2. Uses the function's docstring to describe to the LLM WHEN to use it.

IMPORTANT: The docstring of each tool function is NOT just documentation
for humans - the LLM literally reads it to decide whether this tool is
relevant to the user's question. Write docstrings as if you're explaining
to the LLM when to use this tool.
"""

import logging
from datetime import datetime

from langchain_core.tools import tool
from langchain_community.tools.tavily_search import TavilySearchResults
from langchain_community.utilities import WikipediaAPIWrapper

from src.config import TAVILY_API_KEY

logger = logging.getLogger(__name__)


# ---------------------------------------------------------
# TOOL 1: Internet Search (Tavily)
# ---------------------------------------------------------
_tavily_search = TavilySearchResults(
    max_results=4,
    api_key=TAVILY_API_KEY,
)


@tool
def search_internet(query: str) -> str:
    """
    Search the internet for current, real-time, or up-to-date information.

    Use this tool whenever the user asks about:
    - Current events, news, or anything happening recently
    - Facts that might have changed since your training data
    - Specific data you don't know or aren't 100% sure about
    - Anything explicitly asking to "search" or "look up"

    Args:
        query: The search query - be specific and concise.

    Returns:
        A string summary of the top search results, including sources.
    """
    try:
        logger.info(f"Searching internet for: {query}")
        results = _tavily_search.invoke(query)
        return str(results)
    except Exception as e:
        logger.error(f"Search failed: {e}")
        return f"Search failed due to an error: {e}. Please try rephrasing the query."


# ---------------------------------------------------------
# TOOL 2: Current Date & Time
# ---------------------------------------------------------
@tool
def get_current_time() -> str:
    """
    Get the current date and time.

    Use this tool whenever the user asks "what time is it", "what's today's
    date", or needs the current date/time for a calculation.

    Returns:
        The current date and time as a formatted string.
    """
    now = datetime.now()
    formatted = now.strftime("%A, %d %B %Y, %I:%M %p")
    logger.info(f"Current time requested: {formatted}")
    return f"The current date and time is: {formatted}"


# ---------------------------------------------------------
# TOOL 3: Calculator
# ---------------------------------------------------------
@tool
def calculator(expression: str) -> str:
    """
    Evaluate a mathematical expression and return the result.

    Use this tool for any arithmetic, percentages, or numeric calculations
    the user asks for (e.g., "23 * 47", "15% of 200").

    Args:
        expression: A mathematical expression as a string, e.g. "23 * 47".

    Returns:
        The calculated result, or an error message if the expression
        is invalid.
    """
    try:
        allowed_names = {"__builtins__": {}}
        result = eval(expression, allowed_names)
        logger.info(f"Calculated: {expression} = {result}")
        return f"The result of {expression} is {result}"
    except Exception as e:
        logger.error(f"Calculator error for '{expression}': {e}")
        return f"Could not calculate '{expression}'. Error: {e}"


# ---------------------------------------------------------
# TOOL 4: Wikipedia Lookup
# ---------------------------------------------------------
_wikipedia = WikipediaAPIWrapper(top_k_results=2, doc_content_chars_max=1500)


@tool
def search_wikipedia(query: str) -> str:
    """
    Search Wikipedia for encyclopedic, factual, or historical information.

    Use this tool for questions about well-established facts, historical
    events, biographies, scientific concepts, or general knowledge topics.

    Args:
        query: The topic to search for on Wikipedia.

    Returns:
        A summary of the relevant Wikipedia article(s).
    """
    try:
        logger.info(f"Searching Wikipedia for: {query}")
        result = _wikipedia.run(query)
        return result
    except Exception as e:
        logger.error(f"Wikipedia search failed: {e}")
        return f"Wikipedia search failed: {e}"


# ---------------------------------------------------------
# Collect all tools into one list
# ---------------------------------------------------------
all_tools = [
    search_internet,
    get_current_time,
    calculator,
    search_wikipedia,
]


# ---------------------------------------------------------
# Quick manual test
# ---------------------------------------------------------
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)

    print("Testing tools individually...\n")

    print("1. Testing calculator:")
    print(calculator.invoke({"expression": "23 * 47"}))
    print()

    print("2. Testing current time:")
    print(get_current_time.invoke({}))
    print()

    print("3. Testing Wikipedia:")
    print(search_wikipedia.invoke({"query": "Python programming language"})[:300], "...")
    print()

    print("4. Testing internet search:")
    print(search_internet.invoke({"query": "latest AI news today"})[:300], "...")