"""
chat_ui.py
==========
This file builds the STREAMLIT chat interface - the visual, ChatGPT-like
web app the user actually interacts with.

WHY THIS FILE EXISTS:
This is the ONLY file in our project that deals with visual presentation
(colors, layout, buttons). It imports and uses our agent (from src/agent.py)
but knows NOTHING about how the agent works internally - it just calls
ask_agent() and displays the result. This separation means we could swap
Streamlit for a different UI framework later without touching src/ at all.

HOW STREAMLIT WORKS (quick primer for beginners):
Streamlit re-runs this ENTIRE script from top to bottom every time the
user interacts with something (types a message, clicks a button). This
is very different from typical web frameworks! To "remember" things
between these re-runs (like chat history), we use st.session_state -
a special dictionary that Streamlit preserves across re-runs.

HOW TO RUN THIS:
    streamlit run app.py
(app.py is the actual launcher - it just calls this file)
"""

import streamlit as st
import streamlit.components.v1 as components
from src.agent import build_agent, ask_agent
from src.config import APP_NAME
from src.voice import transcribe_audio


def apply_custom_theme():
    """
    Injects custom CSS to create a dark, ChatGPT-like visual theme.

    WHY WE USE st.markdown WITH CSS:
    Streamlit's built-in theming is limited. To get a truly custom look
    (rounded chat bubbles, custom colors, etc.), we inject raw CSS using
    st.markdown with unsafe_allow_html=True. This is a common, accepted
    Streamlit pattern for deeper customization.

    WHY !important AND EXPLICIT TEXT COLORS ARE USED HEAVILY HERE:
    Streamlit's default text color can be too close to a dark background,
    making text hard to read. We explicitly force a high-contrast light
    color (#f0f0f0) on all text elements to guarantee readability.
    """
    st.markdown(
        """
        <style>
        /* Overall app background - dark theme */
        .stApp {
            background-color: #0e1117;
            color: #f0f0f0;
        }

        /* Force high-contrast text color everywhere inside the app,
           including markdown, paragraphs, headers, and list items. */
        .stApp, .stApp p, .stApp span, .stApp li, .stApp label,
        .stMarkdown, .stMarkdown p, .stMarkdown li {
            color: #f0f0f0 !important;
        }

        /* Headings brighter/white for emphasis */
        .stApp h1, .stApp h2, .stApp h3, .stApp h4 {
            color: #ffffff !important;
        }

        /* Sidebar styling */
        section[data-testid="stSidebar"] {
            background-color: #161b22;
            border-right: 1px solid #30363d;
        }
        section[data-testid="stSidebar"] * {
            color: #f0f0f0 !important;
        }

        /* Chat message bubbles */
        .stChatMessage {
            background-color: #1c2128;
            border-radius: 12px;
            padding: 12px;
            margin-bottom: 8px;
        }
        .stChatMessage p, .stChatMessage li, .stChatMessage span {
            color: #f0f0f0 !important;
        }

        /* Chat input box */
        .stChatInputContainer textarea {
            background-color: #1c2128 !important;
            color: #f0f0f0 !important;
            border-radius: 10px;
        }
        .stChatInputContainer textarea::placeholder {
            color: #9aa0a6 !important;
        }

        /* Sidebar buttons */
        .stButton button {
            width: 100%;
            border-radius: 8px;
            background-color: #238636;
            color: #ffffff !important;
            border: none;
        }
        .stButton button:hover {
            background-color: #2ea043;
        }

        /* Small indicator badges in sidebar */
        .indicator-badge {
            display: inline-block;
            padding: 4px 10px;
            border-radius: 12px;
            font-size: 0.8em;
            margin: 4px 4px 4px 0;
            color: #d1f7dc !important;
        }
        .badge-active {
            background-color: #1f6f43;
        }

        /* Captions (st.caption text) - keep readable, slightly muted */
        .stApp [data-testid="stCaptionContainer"] {
            color: #b0b6bd !important;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def initialize_session_state():
    """
    Sets up st.session_state variables the FIRST time the app loads.

    WHY THIS CHECK MATTERS:
    Streamlit re-runs the whole script on every interaction (as explained
    in the file header). Without the `if "x" not in st.session_state`
    checks, we'd accidentally WIPE the chat history and rebuild the agent
    (slow + loses memory!) on every single message. This pattern ensures
    these expensive/stateful things are created ONCE per browser session.
    """
    if "agent" not in st.session_state:
        with st.spinner("Initializing AI assistant (loading model, tools, memory)..."):
            st.session_state.agent = build_agent()

    if "messages" not in st.session_state:
        # Each message is a dict: {"role": "user"/"assistant", "content": "..."}
        st.session_state.messages = []

    if "thread_id" not in st.session_state:
        # A unique conversation ID for THIS browser session's memory.
        # Using Python's built-in uuid ensures each user/tab gets separate
        # memory, so multiple people using the app don't share history.
        import uuid
        st.session_state.thread_id = str(uuid.uuid4())


def render_sidebar():
    """
    Renders the sidebar: app title, feature indicators, and clear-chat button.
    """
    with st.sidebar:
        st.title(f"🤖 {APP_NAME}")
        st.caption("Chat with internet access, memory, and tool calling.")

        st.markdown("### Active Features")
        st.markdown(
            '<span class="indicator-badge badge-active">🌐 Internet Search</span>'
            '<span class="indicator-badge badge-active">🧠 Memory</span>'
            '<span class="indicator-badge badge-active">🛠️ Tool Calling</span>',
            unsafe_allow_html=True,
        )

        st.divider()

        # WHY a toggle instead of always speaking automatically:
        # Not every user wants audio (e.g. in a quiet room, or on mobile
        # with the volume up). Giving explicit control avoids a jarring
        # or annoying experience, and respects the user's preference.
        st.markdown("### Voice Settings")
        st.session_state.read_aloud = st.toggle(
            "🔊 Read messages aloud",
            value=st.session_state.get("read_aloud", False),
        )

        st.divider()

        if st.button("🗑️ Clear Chat"):
            # WHY we reset both messages AND thread_id:
            # Clearing st.session_state.messages only resets what's VISUALLY
            # shown on screen. But the agent's memory (from Step 9) is
            # stored separately, keyed by thread_id. If we don't ALSO
            # generate a new thread_id, the agent would still silently
            # remember the "cleared" conversation internally.
            import uuid
            st.session_state.messages = []
            st.session_state.thread_id = str(uuid.uuid4())
            st.rerun()

        st.divider()
        st.markdown("### About")
        st.caption(
            "This assistant can search the web, check Wikipedia, do "
            "calculations, and remembers context within this conversation."
        )


def render_chat_history():
    """
    Displays all past messages in the conversation using Streamlit's
    built-in chat bubble components.
    """
    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])


def type_out_response(text: str, delay: float = 0.015):
    """
    Displays text with a typing/streaming animation effect, word by word.

    WHY THIS FUNCTION EXISTS:
    True token-by-token streaming from LangGraph requires a more advanced
    setup (using .stream() instead of .invoke(), and handling partial
    message events as they arrive). For this project, we use a simpler
    and widely-used technique: get the FULL response first (fast, since
    Groq is very quick), then reveal it gradually on screen. This gives
    the same satisfying "typing" visual effect users expect from ChatGPT,
    with much simpler code.

    Args:
        text: The full response text to reveal gradually.
        delay: Seconds to pause between each word (smaller = faster typing).
    """
    import time

    placeholder = st.empty()
    words = text.split(" ")
    displayed = ""

    for i, word in enumerate(words):
        displayed += word + " "
        # WHY we don't animate every single word for very long responses:
        # For long answers, animating every word can feel slow. We speed
        # up automatically for longer responses so it never feels sluggish.
        if len(words) > 80:
            if i % 3 == 0:  # update every 3 words for long responses
                placeholder.markdown(displayed + "▌")
        else:
            placeholder.markdown(displayed + "▌")
            time.sleep(delay)

    # Final render without the trailing cursor character
    placeholder.markdown(displayed)


def speak_text(text: str):
    """
    Reads the given text aloud using the browser's BUILT-IN text-to-speech
    engine (the Web Speech API), via a tiny injected JavaScript snippet.

    WHY WE USE THE BROWSER'S BUILT-IN SPEECH ENGINE (not a Python library
    or paid API):
    - No new API key or account needed - it's already part of every
      modern browser (Chrome, Edge, Safari).
    - Completely free - the speech happens on the USER'S device, not
      through a server call, so there's no cost or latency.
    - No extra Python packages required.

    HOW IT WORKS:
    st.components.v1.html() lets us inject raw HTML/JavaScript into the
    page. We use JavaScript's `speechSynthesis.speak()` function, which
    is built into the browser, to read the text out loud.

    Args:
        text: The text to be read aloud.
    """
    # WHY we escape quotes and newlines:
    # The text gets embedded directly inside a JavaScript string. If it
    # contains a quote character or newline without escaping, it would
    # break the JavaScript code (a classic injection bug). Replacing
    # these characters keeps the generated JS valid no matter what
    # text the LLM produces.
    safe_text = (
        text.replace("\\", "\\\\")
        .replace('"', '\\"')
        .replace("\n", " ")
    )

    components.html(
        f"""
        <script>
        const utterance = new SpeechSynthesisUtterance("{safe_text}");
        utterance.rate = 1.0;
        utterance.pitch = 1.0;
        window.speechSynthesis.cancel();  // stop any previous speech first
        window.speechSynthesis.speak(utterance);
        </script>
        """,
        height=0,  # invisible - this component has no visible UI
    )


def handle_user_input():
    """
    Captures new input (typed OR spoken), displays it, gets the agent's
    response (with a loading spinner), and displays that too with a
    typing effect.

    WHY VOICE AND TEXT SHARE ONE FUNCTION:
    Once voice is transcribed into text, it becomes IDENTICAL to typed
    input - both just flow into the same ask_agent() call. This is why
    we didn't need to change agent.py, tools.py, or memory.py at all to
    add voice support - good separation of concerns pays off again here.
    """
    # --- Voice input ---
    # st.audio_input renders a microphone recorder widget built into
    # Streamlit (no extra JS/library needed). It returns None until the
    # user records something.
    audio_value = st.audio_input("🎤 Or record a voice message")

    final_input = None

    if audio_value is not None:
        # WHY we track processed audio with a hash in session_state:
        # Streamlit re-runs the whole script on every interaction. Without
        # this check, the SAME recording would get re-transcribed and
        # re-sent to the agent on every rerun, causing duplicate messages.
        audio_bytes = audio_value.getvalue()
        audio_hash = hash(audio_bytes)

        if st.session_state.get("last_audio_hash") != audio_hash:
            st.session_state.last_audio_hash = audio_hash

            with st.spinner("Transcribing your voice..."):
                transcribed_text = transcribe_audio(audio_bytes, filename="voice.wav")

            if transcribed_text:
                final_input = transcribed_text
            else:
                st.warning("Sorry, I couldn't understand that. Please try again or type instead.")

    # --- Text input ---
    text_input = st.chat_input("Ask me anything...")
    if text_input:
        final_input = text_input

    # --- Process whichever input we got (voice OR text) ---
    if final_input:
        # 1. Show the user's message immediately
        st.session_state.messages.append({"role": "user", "content": final_input})
        with st.chat_message("user"):
            st.markdown(final_input)
        if st.session_state.get("read_aloud"):
            speak_text(final_input)

        # 2. Get and show the assistant's response, with a loading indicator
        #    followed by a typing animation reveal.
        with st.chat_message("assistant"):
            with st.spinner("Thinking... (may search the web or use tools)"):
                response = ask_agent(
                    st.session_state.agent,
                    final_input,
                    thread_id=st.session_state.thread_id,
                )
            type_out_response(response)
        if st.session_state.get("read_aloud"):
            speak_text(response)

        # 3. Save the assistant's response to history
        st.session_state.messages.append({"role": "assistant", "content": response})


def run_chat_app():
    """
    The main function that assembles the whole Streamlit page.
    This is the single function app.py will call.
    """
    st.set_page_config(
        page_title=APP_NAME,
        page_icon="🤖",
        layout="centered",
    )

    apply_custom_theme()
    initialize_session_state()
    render_sidebar()

    st.title(f"🤖 {APP_NAME}")
    st.caption("Ask me anything - I can search the internet for current information!")

    render_chat_history()
    handle_user_input()