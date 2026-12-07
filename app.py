import re
import streamlit as st
from groq import Groq
from youtube_transcript_api import YouTubeTranscriptApi

# ---------- Cell 1: Page setup and API key ----------
st.set_page_config(page_title="YouTube Summarizer", page_icon="🎬")
st.title("🎬 YouTube Video Summarizer")

st.sidebar.header("Configuration")
api_key = st.sidebar.text_input("Enter your Groq API key", type="password")
st.sidebar.caption("Get a free key at console.groq.com")

MODEL = "openai/gpt-oss-120b"       # free Groq model
MAX_CHARS = 15000                   # keep the transcript short for the free limits

# ---------- Cell 2: Memory for the app (session state) ----------
if "transcript" not in st.session_state:
    st.session_state.transcript = ""
if "summary" not in st.session_state:
    st.session_state.summary = ""
if "chat" not in st.session_state:
    st.session_state.chat = []


# ---------- Cell 3: Helper functions ----------
def get_video_id(url):
    """Find the 11-character video id inside a YouTube link."""
    match = re.search(r"(?:v=|youtu\.be/|shorts/|embed/)([A-Za-z0-9_-]{11})", url)
    return match.group(1) if match else None


def get_transcript(url):
    """Download the captions of a YouTube video as plain text."""
    video_id = get_video_id(url)
    if not video_id:
        raise ValueError("That does not look like a valid YouTube link.")
    fetched = YouTubeTranscriptApi().fetch(video_id)
    return " ".join(snippet.text for snippet in fetched)


def ask_groq(messages):
    """Send messages to Groq and return the reply text."""
    client = Groq(api_key=api_key)
    response = client.chat.completions.create(
        model=MODEL,
        messages=messages,
        temperature=0.3,
    )
    return response.choices[0].message.content


def summarize(transcript):
    """Ask Groq for Overview, Key Points and Conclusion."""
    prompt = (
        "Summarize this video transcript in exactly this format:\n\n"
        "## Overview\n(2-3 sentences)\n\n"
        "## Key Points\n(5-8 bullet points)\n\n"
        "## Conclusion\n(2-3 sentences)\n\n"
        "Transcript:\n" + transcript[:MAX_CHARS]
    )
    return ask_groq([{"role": "user", "content": prompt}])


# ---------- Cell 4: Input (link or pasted transcript) ----------
tab_link, tab_text = st.tabs(["YouTube link", "Paste transcript"])

with tab_link:
    url = st.text_input("Paste a YouTube link")
    go_link = st.button("Summarize link")

with tab_text:
    pasted = st.text_area("Paste the transcript here", height=200)
    go_text = st.button("Summarize transcript")

# ---------- Cell 5: Run the summary ----------
if go_link or go_text:
    if not api_key:
        st.error("Please enter your Groq API key in the sidebar first.")
    else:
        try:
            with st.spinner("Working on it..."):
                if go_link:
                    text = get_transcript(url)
                else:
                    text = pasted.strip()
                if not text:
                    st.error("No transcript found. Try pasting it instead.")
                else:
                    st.session_state.transcript = text
                    st.session_state.summary = summarize(text)
                    st.session_state.chat = []  # start a fresh chat
        except Exception as e:
            st.error(f"Something went wrong: {e}")
            st.info("Tip: if the link fails, paste the transcript instead.")

# ---------- Cell 6: Show the summary ----------
if st.session_state.summary:
    st.markdown(st.session_state.summary)
    st.divider()

    # ---------- Cell 7: Follow-up questions ----------
    st.subheader("💬 Ask about the video")

    for msg in st.session_state.chat:
        with st.chat_message(msg["role"]):
            st.write(msg["content"])

    question = st.chat_input("Ask a follow-up question")
    if question:
        st.session_state.chat.append({"role": "user", "content": question})
        with st.chat_message("user"):
            st.write(question)

        system = (
            "Answer questions using only this video transcript. "
            "If the answer is not in it, say so.\n\n"
            "Transcript:\n" + st.session_state.transcript[:MAX_CHARS]
        )
        messages = [{"role": "system", "content": system}] + st.session_state.chat

        try:
            with st.chat_message("assistant"):
                with st.spinner("Thinking..."):
                    answer = ask_groq(messages)
                st.write(answer)
            st.session_state.chat.append({"role": "assistant", "content": answer})
        except Exception as e:
            st.error(f"Something went wrong: {e}")
