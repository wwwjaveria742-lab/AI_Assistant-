"""
main.py
=======
A simple TERMINAL (command-line) chat interface for our AI agent.

WHY THIS FILE EXISTS:
Before building the full Streamlit UI (which adds visual complexity),
it's valuable to have a lightweight way to chat with the agent directly
in the terminal. This is useful for:
  1. Quick testing/debugging without waiting for a web UI to load.
  2. Proving the backend (src/) works completely independently of any
     specific frontend - a good architecture should let you swap the UI
     without touching the agent logic at all.

HOW TO RUN THIS:
    python main.py
Then type your questions and press Enter. Type 'exit' or 'quit' to stop.
"""

import logging
from src.agent import build_agent, ask_agent

# Only show WARNING and above in the terminal, to keep the chat clean.
# (Change to logging.INFO if you want to see detailed tool-call logs.)
logging.basicConfig(level=logging.WARNING)


def run_terminal_chat():
    """
    Runs an interactive terminal chat loop with the AI agent.
    """
    print("=" * 60)
    print("  Live AI Assistant (Terminal Mode)")
    print("  Type your question and press Enter.")
    print("  Type 'exit' or 'quit' to stop.")
    print("=" * 60)
    print()

    print("Initializing agent (loading LLM, tools, memory)...")
    agent = build_agent()
    print("Ready! Ask me anything.\n")

    # A fixed thread_id keeps this ONE terminal session remembering
    # context across multiple questions, as explained in Step 9/10.
    thread_id = "terminal_session"

    while True:
        user_input = input("You: ").strip()

        if not user_input:
            # WHY: pressing Enter with no text shouldn't crash or confuse
            # the agent - just skip and ask again.
            continue

        if user_input.lower() in ("exit", "quit"):
            print("\nGoodbye!")
            break

        print("Assistant is thinking...")
        response = ask_agent(agent, user_input, thread_id=thread_id)
        print(f"Assistant: {response}\n")


if __name__ == "__main__":
    run_terminal_chat()