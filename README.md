# 🤖 Live AI Assistant

A ChatGPT-like AI assistant with **real-time internet access**, **tool calling**, and **conversation memory**, built with LangChain, LangGraph, Groq, and Streamlit.

Built as an academic project to demonstrate the architecture and implementation of a modern AI agent from the ground up.

---

## 📖 Project Overview

This assistant goes beyond a standard chatbot by combining a Large Language Model (LLM) with **tools** it can call when it needs information beyond its own knowledge — live web search, Wikipedia lookups, a calculator, and the current date/time. It also **remembers** the conversation so far, enabling natural follow-up questions.

### Core Features

| Feature | Description |
|---|---|
| 💬 Chat Interface | ChatGPT-like dark-themed UI built with Streamlit |
| 🌐 Internet Search | Live web search via the Tavily API |
| 📖 Wikipedia Lookup | Factual/encyclopedic lookups |
| 🧮 Calculator | Accurate arithmetic via a dedicated tool (not LLM guessing) |
| 🕐 Current Date/Time | Real-time date/time awareness |
| 🧠 Memory | Remembers context within a conversation session |
| 🛠️ Tool Calling | LLM autonomously decides when to use which tool |
| ⚠️ Error Handling | Automatic retry logic for transient tool-call failures |
| ✍️ Typing Animation | ChatGPT-style word-by-word response reveal |
| 🗑️ Clear Chat | Resets both visible history and underlying memory |

### Tech Stack

- **Backend:** Python 3.11
- **LLM Framework:** LangChain + LangGraph
- **LLM Provider:** Groq (`openai/gpt-oss-120b`)
- **Web Search:** Tavily Search API
- **Encyclopedic Search:** Wikipedia API
- **Memory:** LangGraph `MemorySaver` (in-memory checkpointing)
- **Frontend:** Streamlit

---

## 📁 Folder Structure