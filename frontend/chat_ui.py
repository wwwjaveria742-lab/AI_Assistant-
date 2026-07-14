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

============================================================
UPDATE LOG (ChatGPT Voice Mode upgrade)
============================================================
This update adds:
  - Reading the user's message aloud IMMEDIATELY when sent
  - Reading the assistant's response aloud after it's generated
  - Sidebar voice controls: enable/disable, speed, pitch, volume
  - A "Stop Speaking" button
  - A ChatGPT-style input row: text box + mic toggle + send button
  - A "Listening..." recording indicator when the mic is active
  - Smoother typing animation (no flicker)
  - Modernized dark theme CSS (rounded corners, hover effects,
    animated send button)
All existing backend logic (agent, tools, memory, search) is UNCHANGED -
only this file was modified. See the bottom of this project's chat
history / README for a full explanation of every change.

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
    Injects custom CSS to create a modern, dark, ChatGPT-like visual theme.

    WHY WE USE st.markdown WITH CSS:
    Streamlit's built-in theming is limited. To get a truly custom look
    (rounded chat bubbles, custom colors, hover effects, animations), we
    inject raw CSS using st.markdown with unsafe_allow_html=True. This is
    a common, accepted Streamlit pattern for deeper customization.

    WHAT'S NEW IN THIS VERSION:
    - Rounded corners everywhere (inputs, buttons, message bubbles)
    - Hover effects on buttons (subtle lift + color brighten)
    - A pulsing red animation class for the "recording" state
    - Smoother, more spaced-out layout
    """
    st.markdown(
        """
        <style>
        /* Overall app background - dark theme */
        .stApp {
            background-color: #0e1117;
            color: #f0f0f0;
        }

        /* Force high-contrast text color everywhere inside the app */
        .stApp, .stApp p, .stApp span, .stApp li, .stApp label,
        .stMarkdown, .stMarkdown p, .stMarkdown li {
            color: #f0f0f0 !important;
        }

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

        /* Chat message bubbles - rounded, slightly spaced, smooth */
        .stChatMessage {
            background-color: #1c2128;
            border-radius: 16px;
            padding: 14px;
            margin-bottom: 10px;
            transition: background-color 0.2s ease;
        }
        .stChatMessage p, .stChatMessage li, .stChatMessage span {
            color: #f0f0f0 !important;
        }

        /* Text input (used in our custom ChatGPT-style row) */
        .stTextInput input {
            background-color: #1c2128 !important;
            color: #f0f0f0 !important;
            border-radius: 24px !important;
            border: 1px solid #30363d !important;
            padding: 10px 16px !important;
        }
        .stTextInput input:focus {
            border: 1px solid #2ea043 !important;
            box-shadow: 0 0 0 1px #2ea043 !important;
        }
        .stTextInput input::placeholder {
            color: #9aa0a6 !important;
        }

        /* General buttons - rounded, hover lift effect */
        .stButton button {
            width: 100%;
            border-radius: 20px;
            background-color: #238636;
            color: #ffffff !important;
            border: none;
            transition: transform 0.12s ease, background-color 0.12s ease;
        }
        .stButton button:hover {
            background-color: #2ea043;
            transform: translateY(-1px);
        }
        .stButton button:active {
            transform: translateY(0px);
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

        /* Captions - readable, slightly muted */
        .stApp [data-testid="stCaptionContainer"] {
            color: #b0b6bd !important;
        }

        /* "Listening..." pulsing indicator for voice recording */
        .listening-indicator {
            display: inline-flex;
            align-items: center;
            gap: 8px;
            color: #ff4d4d !important;
            font-weight: 600;
            animation: pulse-fade 1.2s ease-in-out infinite;
        }
        .listening-dot {
            width: 10px;
            height: 10px;
            border-radius: 50%;
            background-color: #ff4d4d;
            display: inline-block;
        }
        @keyframes pulse-fade {
            0%   { opacity: 1;   }
            50%  { opacity: 0.4; }
            100% { opacity: 1;   }
        }

        /* Smooth scroll for the whole page */
        html {
            scroll-behavior: smooth;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def initialize_session_state():
    """
    Sets up st.session_state variables the FIRST time the app loads.

    WHY THIS CHECK MATTERS:
    Streamlit re-runs the whole script on every interaction. Without the
    `if "x" not in st.session_state` checks, we'd accidentally WIPE the
    chat history and rebuild the agent (slow + loses memory!) on every
    single message. This pattern ensures these expensive/stateful things
    are created ONCE per browser session.

    NEW IN THIS VERSION:
    - read_aloud: whether voice output is enabled at all
    - speech_rate / speech_pitch / speech_volume: sidebar sliders
    - mic_mode: whether the mic recorder row is currently showing
    - last_audio_hash: prevents re-transcribing the same recording twice
    - stop_speaking_signal: a one-shot flag to inject a "cancel speech" script
    """
    if "agent" not in st.session_state:
        with st.spinner("Initializing AI assistant (loading model, tools, memory)..."):
            st.session_state.agent = build_agent()

    if "messages" not in st.session_state:
        st.session_state.messages = []

    if "thread_id" not in st.session_state:
        import uuid
        st.session_state.thread_id = str(uuid.uuid4())

    # --- Voice-related defaults ---
    st.session_state.setdefault("read_aloud", True)
    st.session_state.setdefault("speech_rate", 1.0)
    st.session_state.setdefault("speech_pitch", 1.0)
    st.session_state.setdefault("speech_volume", 1.0)
    st.session_state.setdefault("mic_mode", False)
    st.session_state.setdefault("last_audio_hash", None)
    st.session_state.setdefault("stop_speaking_signal", False)


def render_sidebar():
    """
    Renders the sidebar: app title, feature indicators, voice controls,
    and the clear-chat button.

    NEW IN THIS VERSION - "Voice Settings" section now includes:
    - Enable Voice checkbox (Feature 3)
    - Speed / Pitch / Volume sliders (Feature 2)
    - Stop Speaking button (Feature 4)
    """
    with st.sidebar:
        st.title(f"🤖 {APP_NAME}")
        st.caption("Chat with internet access, memory, tool calling, and voice.")

        st.markdown("### Active Features")
        st.markdown(
            '<span class="indicator-badge badge-active">🌐 Internet Search</span>'
            '<span class="indicator-badge badge-active">🧠 Memory</span>'
            '<span class="indicator-badge badge-active">🛠️ Tool Calling</span>',
            unsafe_allow_html=True,
        )

        st.divider()

        # ------------------------------------------------------------
        # VOICE SETTINGS (Features 2, 3, 4)
        # ------------------------------------------------------------
        st.markdown("### 🔊 Voice Settings")

        # Feature 3: Enable/disable voice entirely.
        # WHY a checkbox instead of always-on: some users prefer silence
        # (quiet room, headphones off, etc.) - this gives full control.
        st.session_state.read_aloud = st.checkbox(
            "☑ Enable Voice",
            value=st.session_state.read_aloud,
            help="When enabled, your messages and the assistant's replies are read aloud.",
        )

        # Feature 2: Adjustable speed, pitch, volume.
        # These values are passed directly into the browser's
        # SpeechSynthesisUtterance object (see speak_text() below).
        st.session_state.speech_rate = st.slider(
            "Speed", min_value=0.5, max_value=2.0, value=st.session_state.speech_rate, step=0.1
        )
        st.session_state.speech_pitch = st.slider(
            "Pitch", min_value=0.0, max_value=2.0, value=st.session_state.speech_pitch, step=0.1
        )
        st.session_state.speech_volume = st.slider(
            "Volume", min_value=0.0, max_value=1.0, value=st.session_state.speech_volume, step=0.1
        )

        # Feature 4: Stop Speaking button.
        # WHY session_state.stop_speaking_signal:
        # Clicking this button triggers a normal Streamlit rerun. We set a
        # flag here, and then check it once at the top of run_chat_app()
        # to inject a tiny JS snippet that calls speechSynthesis.cancel().
        # This immediately silences any voice currently speaking.
        if st.button("⏹ Stop Speaking"):
            st.session_state.stop_speaking_signal = True

        st.divider()

        if st.button("🗑️ Clear Chat"):
            # WHY we reset both messages AND thread_id:
            # Clearing st.session_state.messages only resets what's VISUALLY
            # shown on screen. But the agent's memory is stored separately,
            # keyed by thread_id. If we don't ALSO generate a new thread_id,
            # the agent would still silently remember the "cleared" conversation.
            import uuid
            st.session_state.messages = []
            st.session_state.thread_id = str(uuid.uuid4())
            st.rerun()

        st.divider()
        st.markdown("### About")
        st.caption(
            "This assistant can search the web, check Wikipedia, do "
            "calculations, remembers context within this conversation, "
            "and can speak its messages aloud."
        )


def render_chat_history():
    """
    Displays all past messages in the conversation using Streamlit's
    built-in chat bubble components.
    """
    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])


def type_out_response(text: str, delay: float = 0.012):
    """
    Displays text with a smooth typing/streaming animation effect.

    WHY THIS FUNCTION EXISTS:
    True token-by-token streaming from LangGraph requires a more advanced
    setup. For this project, we get the FULL response first (fast, since
    Groq is very quick), then reveal it gradually - giving the same
    satisfying "typing" visual effect users expect from ChatGPT.

    FEATURE 9 IMPROVEMENT - reduced flicker:
    Instead of re-rendering the cursor character on EVERY word (which can
    look jumpy), we batch small groups of words together and use a
    slightly smaller delay, producing a smoother, more natural reveal
    that more closely matches how ChatGPT's UI feels.

    Args:
        text: The full response text to reveal gradually.
        delay: Seconds to pause between each chunk (smaller = faster).
    """
    import time

    placeholder = st.empty()
    words = text.split(" ")
    displayed = ""

    # WHY we group words into small chunks instead of one-at-a-time:
    # Revealing 2-3 words per update (instead of 1) reduces the number
    # of re-renders Streamlit has to do, which is what caused the
    # "flickering" feeling in the previous version.
    chunk_size = 2 if len(words) <= 80 else 4

    for i in range(0, len(words), chunk_size):
        chunk = words[i:i + chunk_size]
        displayed += " ".join(chunk) + " "
        placeholder.markdown(displayed + "▌")
        time.sleep(delay * chunk_size)

    # Final render without the trailing cursor character
    placeholder.markdown(displayed)


def speak_text(text: str):
    """
    Reads the given text aloud using the browser's BUILT-IN text-to-speech
    engine (the Web Speech API), via a tiny injected JavaScript snippet.

    WHY WE USE THE BROWSER'S BUILT-IN SPEECH ENGINE (not a Python library
    or paid API):
    - No new API key or account needed - it's already part of every
      modern browser (Chrome, Edge, Brave, Opera - Feature 12).
    - Completely free - the speech happens on the USER'S device.
    - No extra Python packages required.

    HOW IT WORKS:
    st.components.v1.html() lets us inject raw HTML/JavaScript into the
    page. We use JavaScript's `speechSynthesis.speak()` function to read
    the text out loud.

    FEATURE 2 - Adjustable speed/pitch/volume:
    We read the current values from st.session_state and pass them into
    the SpeechSynthesisUtterance object.

    FEATURE 5 - Never overlap voices:
    We call speechSynthesis.cancel() right before speaking anything new,
    so a new message always interrupts/replaces any voice still playing.

    FEATURE 13 - Error handling:
    The JS checks `if ('speechSynthesis' in window)` first. If the
    browser doesn't support speech synthesis at all (rare, but possible
    on some older/mobile browsers), we simply skip speaking instead of
    throwing a JavaScript error the user would never see anyway.

    Args:
        text: The text to be read aloud.
    """
    if not text:
        return

    # WHY we escape quotes and newlines:
    # The text gets embedded directly inside a JavaScript string. If it
    # contains a quote character or newline without escaping, it would
    # break the JavaScript code (a classic injection bug).
    safe_text = (
        text.replace("\\", "\\\\")
        .replace('"', '\\"')
        .replace("\n", " ")
    )

    rate = st.session_state.get("speech_rate", 1.0)
    pitch = st.session_state.get("speech_pitch", 1.0)
    volume = st.session_state.get("speech_volume", 1.0)

    components.html(
        f"""
        <script>
        if ('speechSynthesis' in window) {{
            try {{
                const utterance = new SpeechSynthesisUtterance("{safe_text}");
                utterance.rate = {rate};
                utterance.pitch = {pitch};
                utterance.volume = {volume};

                // Try to pick a natural-sounding English voice if one
                // is available (Feature 2: "Natural English voice").
                const voices = window.speechSynthesis.getVoices();
                const englishVoice = voices.find(v => v.lang && v.lang.startsWith('en'));
                if (englishVoice) {{
                    utterance.voice = englishVoice;
                }}

                window.speechSynthesis.cancel();  // never overlap voices
                window.speechSynthesis.speak(utterance);
            }} catch (err) {{
                console.warn("Speech synthesis failed:", err);
            }}
        }} else {{
            console.warn("Speech synthesis is not supported in this browser.");
        }}
        </script>
        """,
        height=0,
    )


def render_stop_speaking_script():
    """
    If the "Stop Speaking" button was just clicked (Feature 4), inject a
    tiny JS snippet that immediately cancels any currently playing speech.

    WHY THIS IS ITS OWN FUNCTION:
    We check the one-shot `stop_speaking_signal` flag ONCE per app run,
    right at the top of the page render, so the cancel command fires
    before anything else tries to speak again.
    """
    if st.session_state.get("stop_speaking_signal"):
        components.html(
            """
            <script>
            if ('speechSynthesis' in window) {
                window.speechSynthesis.cancel();
            }
            </script>
            """,
            height=0,
        )
        # Reset the flag so this doesn't fire again on the next rerun.
        st.session_state.stop_speaking_signal = False


def render_input_row():
    """
    Renders a ChatGPT-style input row: [ text box ][ 🎤 ][ ➤ ]

    WHY A CUSTOM ROW INSTEAD OF st.chat_input:
    Streamlit's built-in st.chat_input is a single, fixed widget that
    cannot have extra buttons (like a mic icon) placed inside it - that
    would require building a custom React component from scratch, which
    is a much larger undertaking. Using st.columns(), we can place a
    text input, a microphone toggle button, and a send button side by
    side in one row, closely matching the ChatGPT look and feel.

    FEATURE 6 - Mic button beside Send button:
    Clicking the 🎤 button toggles "recording mode" on/off. While active,
    the actual audio recorder widget (st.audio_input) appears just below
    the row, and a pulsing "Listening..." indicator is shown (Feature 7).

    Returns:
        The finalized user input (string) if the user sent a message
        this run (via text or voice), otherwise None.
    """
    final_input = None

    with st.form(key="chat_form", clear_on_submit=True, border=False):
        col_text, col_mic, col_send = st.columns([8, 1, 1])

        with col_text:
            typed_message = st.text_input(
                "Message",
                placeholder="Type a message...",
                label_visibility="collapsed",
                key="typed_message_input",
            )

        with col_mic:
            # Feature 6: mic toggle button beside Send.
            mic_clicked = st.form_submit_button("🎤")

        with col_send:
            # Feature 8: an animated send button (hover/press effects
            # come from the CSS in apply_custom_theme()).
            send_clicked = st.form_submit_button("➤")

    # --- Handle mic toggle (Feature 6 + 7) ---
    if mic_clicked:
        st.session_state.mic_mode = not st.session_state.mic_mode

    if st.session_state.mic_mode:
        # Feature 7: Live recording animation / "Listening..." indicator.
        st.markdown(
            '<div class="listening-indicator">'
            '<span class="listening-dot"></span> Listening... '
            "click the microphone box below to record, then click it "
            "again to stop.</div>",
            unsafe_allow_html=True,
        )

        # WHY we still rely on st.audio_input here:
        # Streamlit has no native "single click, instantly start/stop
        # background recording" widget without a custom component. This
        # is the closest reliable, built-in equivalent: a compact
        # recorder that appears only while "mic mode" is active.
        try:
            audio_value = st.audio_input(
                "Voice recorder", label_visibility="collapsed"
            )
        except Exception as e:
            # Feature 13: friendly error if the browser blocks/lacks mic access.
            st.warning(
                "🎙️ Couldn't access your microphone. Please check your "
                "browser's microphone permissions and try again."
            )
            audio_value = None

        if audio_value is not None:
            audio_bytes = audio_value.getvalue()
            audio_hash = hash(audio_bytes)

            # WHY we track processed audio with a hash in session_state:
            # Streamlit re-runs the whole script on every interaction.
            # Without this check, the SAME recording would get
            # re-transcribed and re-sent on every rerun.
            if st.session_state.get("last_audio_hash") != audio_hash:
                st.session_state.last_audio_hash = audio_hash

                with st.spinner("Transcribing your voice..."):
                    transcribed_text = transcribe_audio(audio_bytes, filename="voice.wav")

                if transcribed_text:
                    final_input = transcribed_text
                    # Automatically exit "recording mode" once we have a result.
                    st.session_state.mic_mode = False
                else:
                    st.warning(
                        "Sorry, I couldn't understand that recording. "
                        "Please try again or type your message instead."
                    )

    # --- Handle typed message + Send button ---
    if send_clicked and typed_message.strip():
        final_input = typed_message.strip()

    return final_input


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

    NEW IN THIS VERSION (Features 1 + 2):
    - The user's message is spoken aloud IMMEDIATELY after being shown,
      BEFORE the agent starts "thinking" - matching ChatGPT Voice Mode.
    - The assistant's response is spoken aloud right after it's displayed.
    Both respect the "Enable Voice" checkbox in the sidebar.
    """
    final_input = render_input_row()

    if final_input:
        # 1. Show the user's message immediately
        st.session_state.messages.append({"role": "user", "content": final_input})
        with st.chat_message("user"):
            st.markdown(final_input)

        # Feature 1: read the user's message aloud BEFORE the AI responds.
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

        # Feature 2: read the assistant's response aloud.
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

    # Feature 4: check if "Stop Speaking" was just clicked, and if so,
    # inject the cancel-speech script before anything else renders.
    render_stop_speaking_script()

    render_sidebar()

    st.title(f"🤖 {APP_NAME}")
    st.caption("Ask me anything - I can search the internet for current information!")

    render_chat_history()
    handle_user_input()