"""
agent.py
========
This is the CORE file that combines everything together:
    LLM (llm.py) + Tools (tools.py) + Memory (memory.py) + Prompt (prompts.py)
into one working AI Agent.

WHY THIS FILE EXISTS:
Every other file we've built so far does ONE job in isolation. This file's
job is to WIRE THEM TOGETHER using LangGraph's create_react_agent function,
which implements the full "ReAct" loop (Reasoning + Acting) described back
in Step 1:
    question -> LLM reasons -> (optionally calls a tool) -> LLM responds

HOW LANGGRAPH'S create_react_agent WORKS (conceptually):
You give it an LLM and a list of tools. It builds an internal "graph"
(a flowchart of steps) that:
  1. Sends your message + conversation history + system prompt to the LLM.
  2. Checks if the LLM's response includes a "tool call" request.
  3. If yes: runs the actual tool, feeds the result back to the LLM, repeat.
  4. If no: returns the LLM's response as the final answer.
This entire loop can repeat MULTIPLE times in a single turn - for example,
the agent might search the web, then also check Wikipedia, before giving
you one final combined answer.
"""

import logging
from langgraph.prebuilt import create_react_agent
from langchain_core.messages import HumanMessage

from src.llm import get_llm
from src.tools import all_tools
from src.memory import get_memory_saver
from src.prompts import SYSTEM_PROMPT

logger = logging.getLogger(__name__)


def build_agent():
    """
    Builds and returns the complete AI agent, wired up with the LLM,
    tools, memory, and system prompt.

    Returns:
        A compiled LangGraph agent, ready to be invoked with messages.

    Example:
        >>> agent = build_agent()
        >>> config = {"configurable": {"thread_id": "session_1"}}
        >>> result = agent.invoke(
        ...     {"messages": [HumanMessage(content="What's the weather in Paris?")]},
        ...     config=config,
        ... )
        >>> print(result["messages"][-1].content)
    """
    logger.info("Building the AI agent...")

    llm = get_llm()
    memory = get_memory_saver()

    agent = create_react_agent(
        model=llm,
        tools=all_tools,
        state_modifier=SYSTEM_PROMPT,
        checkpointer=memory,
    )

    logger.info(f"Agent built successfully with {len(all_tools)} tools.")
    return agent


def ask_agent(agent, user_message: str, thread_id: str = "default_session") -> str:
    """
    Sends a message to the agent and returns its final text response.

    WHY THIS HELPER FUNCTION EXISTS:
    Calling agent.invoke() directly requires constructing message objects
    and a config dict every time (as seen in build_agent()'s docstring
    example above). This function wraps that boilerplate so other files
    (main.py, the Streamlit UI) can just call ask_agent(agent, "hello")
    without needing to know LangGraph's internal message format.

    Args:
        agent: The compiled agent returned by build_agent().
        user_message: The user's question/message as plain text.
        thread_id: A unique ID for this conversation. Using the SAME
                   thread_id across multiple calls is what makes the
                   agent "remember" previous messages in that thread.

    Returns:
        The agent's final text response as a plain string.
    """
    # WHY max_retries = 2:
    # Occasionally, the LLM generates a MALFORMED tool call (e.g. writing
    # the function call out as plain text instead of using the proper
    # structured format). This is a known, occasional quirk of tool-calling
    # LLMs - NOT a bug in our code. The API rejects it with a 400 error
    # ("tool_use_failed"). Simply retrying the SAME request almost always
    # works, because the LLM will likely generate a correctly-formatted
    # tool call on the next attempt. This is standard practice for any
    # production app that talks to an LLM API.
    max_retries = 2
    last_error = None

    for attempt in range(1, max_retries + 1):
        try:
            logger.info(f"[Thread: {thread_id}] User: {user_message} (attempt {attempt})")

            config = {"configurable": {"thread_id": thread_id}}

            result = agent.invoke(
                {"messages": [HumanMessage(content=user_message)]},
                config=config,
            )

            # WHY we grab messages[-1]:
            # result["messages"] contains the ENTIRE conversation so far
            # (including tool calls and their results as separate message
            # objects). The actual final answer to show the user is always
            # the LAST message in that list.
            final_response = result["messages"][-1].content

            logger.info(f"[Thread: {thread_id}] Assistant: {final_response[:100]}...")
            return final_response

        except Exception as e:
            last_error = e
            error_text = str(e)

            # Detect the specific "malformed tool call" error so we know
            # a retry is likely to help, and log it distinctly from other
            # unrelated errors (e.g. network issues, invalid API key).
            if "tool_use_failed" in error_text or "tool call validation failed" in error_text:
                logger.warning(
                    f"[Thread: {thread_id}] Malformed tool call on attempt "
                    f"{attempt}/{max_retries}. Retrying..."
                )
                continue  # try again
            else:
                # A different kind of error (e.g. network/auth) - retrying
                # won't help, so stop immediately instead of wasting time.
                logger.error(f"Agent invocation failed (non-retryable): {e}")
                break

    # If we reach here, all retries were used up (or a non-retryable
    # error occurred). Return a friendly message instead of crashing -
    # if this were the Streamlit UI, an unhandled exception would show
    # the user a scary red error page.
    logger.error(f"Agent invocation failed after {max_retries} attempt(s): {last_error}")
    return (
        "Sorry, I ran into a temporary issue processing that request. "
        "Please try rephrasing your question or asking again."
    )


# ---------------------------------------------------------
# Quick manual test - a mini conversation to prove memory works
# ---------------------------------------------------------
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)

    print("Building agent...\n")
    agent = build_agent()

    thread_id = "test_thread_1"

    print("=" * 60)
    print("Turn 1:")
    response1 = ask_agent(agent, "What is 12 multiplied by 8?", thread_id)
    print(f"Assistant: {response1}\n")

    print("=" * 60)
    print("Turn 2 (tests MEMORY - 'that number' refers to the previous answer):")
    response2 = ask_agent(agent, "Now add 10 to that number.", thread_id)
    print(f"Assistant: {response2}\n")

    print("=" * 60)
    print("Turn 3 (tests SEARCH TOOL):")
    response3 = ask_agent(agent, "What's a major AI news story from today?", thread_id)
    print(f"Assistant: {response3}\n")