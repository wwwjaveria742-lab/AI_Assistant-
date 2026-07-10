"""
memory.py
=========
This file manages the AGENT'S CONVERSATION MEMORY - i.e. what it remembers
from earlier in the same chat session.

WHY THIS FILE EXISTS:
As explained in the docstring header comment at the top of this project's
architecture (Step 1), the LLM itself has NO built-in memory. Every request
is stateless. To make our assistant "remember" previous messages, WE must
store the conversation history ourselves and pass it back to the LLM
every time.

HOW WE'RE DOING IT:
We use LangGraph's built-in "checkpointing" system with MemorySaver.
This automatically tracks conversation history per "thread" (think of a
thread as one continuous chat session, like one browser tab of ChatGPT).

IMPORTANT LIMITATION (be upfront about this for your assignment):
MemorySaver keeps everything in RAM. This means:
  - Memory is remembered WHILE the app is running.
  - Memory is LOST when you restart the app (close and reopen Streamlit).
For a class project, this is perfectly fine and expected. For a real
production app, you'd swap MemorySaver for a database-backed saver
(e.g. SqliteSaver or PostgresSaver) - the beauty of LangGraph's design
is that swapping this out later requires changing only ONE line.
"""

import logging
from langgraph.checkpoint.memory import MemorySaver

from src.config import MAX_MEMORY_MESSAGES

logger = logging.getLogger(__name__)


def get_memory_saver() -> MemorySaver:
    """
    Creates and returns a MemorySaver instance for conversation memory.

    MemorySaver is LangGraph's simplest checkpoint system - it stores
    conversation state (all messages so far) in the computer's RAM,
    keyed by a "thread_id" (a unique identifier for each conversation).

    Returns:
        MemorySaver: An in-memory checkpoint saver for the agent.

    Example:
        >>> memory = get_memory_saver()
        >>> # Later, when building the agent, we pass this in:
        >>> agent = create_agent(llm, tools, checkpointer=memory)
    """
    logger.info("Initializing in-memory conversation storage (MemorySaver).")
    return MemorySaver()


def trim_messages_if_needed(messages: list, max_messages: int = MAX_MEMORY_MESSAGES) -> list:
    """
    Trims the conversation history to prevent it from growing unbounded.

    WHY THIS FUNCTION EXISTS:
    Every message we keep gets resent to the LLM on every turn (as
    explained in the file's header). A conversation that goes on for
    hours would keep growing the list of messages, which:
      1. Costs more (more tokens = more cost, even on free tiers there
         are limits).
      2. Slows down every response (more text for the LLM to read).
      3. Can eventually exceed the LLM's maximum context window entirely.

    This function keeps only the most RECENT `max_messages`, so old,
    less-relevant history gets dropped off first (like a sliding window).

    Args:
        messages: The full list of conversation messages so far.
        max_messages: The maximum number of messages to keep.

    Returns:
        A trimmed list containing at most `max_messages` messages,
        keeping the MOST RECENT ones.
    """
    if len(messages) <= max_messages:
        return messages

    logger.info(
        f"Trimming conversation history: {len(messages)} messages -> {max_messages}"
    )
    return messages[-max_messages:]


# ---------------------------------------------------------
# Quick manual test
# ---------------------------------------------------------
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)

    print("Testing memory module...\n")

    memory = get_memory_saver()
    print(f"MemorySaver created: {memory}\n")

    # Simulate a long conversation to test trimming
    fake_messages = [f"message_{i}" for i in range(30)]
    trimmed = trim_messages_if_needed(fake_messages, max_messages=5)
    print(f"Original messages: {len(fake_messages)}")
    print(f"Trimmed messages: {trimmed}")