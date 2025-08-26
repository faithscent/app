
import os
import io
import tempfile
import streamlit as st
from yt_dlp import YoutubeDL

# --- st.set_page_config must be the first Streamlit command ---


# --- Custom CSS for color and style ---
st.markdown(
    """
    <style>
    body, .stApp {
        background: linear-gradient(135deg, #f8fafc 0%, #e0e7ff 100%) !important;
    }
    .main-header {
        background: linear-gradient(90deg, #6366f1 0%, #06b6d4 100%);
        color: white;
        border-radius: 18px;
        padding: 2rem 1.5rem 1.2rem 1.5rem;
        margin-bottom: 1.5rem;
        box-shadow: 0 4px 24px 0 rgba(99,102,241,0.10);
        text-align: center;
    }
    .main-header h1 {
        font-size: 2.6rem;
        font-weight: 800;
        margin-bottom: 0.2em;
        letter-spacing: -1px;
    }
    .main-header p {
        font-size: 1.2rem;
        font-weight: 400;
        margin-bottom: 0;
        color: #e0e7ff;
    }
    .stButton>button {
        background: linear-gradient(90deg, #6366f1 0%, #06b6d4 100%);
        color: white;
        font-weight: 700;
        border: none;
        border-radius: 8px;
        padding: 0.7em 2em;
        font-size: 1.1em;
        box-shadow: 0 2px 8px 0 rgba(99,102,241,0.10);
        transition: background 0.2s;
    }
    .stButton>button:hover {
        background: linear-gradient(90deg, #06b6d4 0%, #6366f1 100%);
        color: #fff;
    }
    .stTextInput>div>div>input, .stTextArea textarea {
        background: #f1f5f9;
        border-radius: 8px;
        border: 1px solid #c7d2fe;
        font-size: 1.1em;
    }
    .stSelectbox>div>div>div>div {
        background: #f1f5f9;
        border-radius: 8px;
        border: 1px solid #c7d2fe;
    }
    .stDownloadButton>button {
        background: #06b6d4;
        color: white;
        font-weight: 700;
        border-radius: 8px;
        padding: 0.7em 2em;
        font-size: 1.1em;
        border: none;
        margin-top: 1em;
    }
    .stDownloadButton>button:hover {
        background: #6366f1;
        color: #fff;
    }
    .stVideo {
        border-radius: 12px;
        box-shadow: 0 2px 12px 0 rgba(99,102,241,0.10);
        margin-bottom: 1em;
    }
    </style>
    """,
    unsafe_allow_html=True,
)



# --- Modern Header ---
st.markdown(
    """
    <div class="main-header">
        <h1>Instagram Video Downloader <span style='font-size:1.2em;'>🎬</span></h1>
        <p>Download Instagram Reels, Posts, Stories & more in HD. Paste your link below.<br>
        <span style='font-size:0.95em; color:#c7d2fe;'>Please respect creators’ rights and Instagram’s Terms.</span></p>
    </div>
    """,
    unsafe_allow_html=True,
)


url = st.text_input("Instagram URL", placeholder="https://www.instagram.com/reel/...", help="Paste the Instagram Reel, Post, or Story link here.")
cookie_str = st.text_area(
    "Optional: Instagram cookies (for private content)",
    placeholder="Paste raw 'Cookie:' header value here if needed",
    help="Only needed for private or age-restricted posts that you can legally access.",
)


col1, col2 = st.columns([1,1])
with col1:
    format_preference = st.selectbox("Format", ["mp4 (best)"], index=0)
with col2:
    quality = st.selectbox("Quality preference", ["best", "worst"], index=0)


download_btn = st.button("Fetch & Download", use_container_width=True)

def get_ytdlp_opts(tmp_dir: str):
    # Build headers/cookies if provided
    headers = {}
    if cookie_str.strip():
        headers["Cookie"] = cookie_str.strip()

    outtmpl = os.path.join(tmp_dir, "%(title).70s-%(id)s.%(ext)s")
    ytdlp_opts = {
        "outtmpl": outtmpl,
        "merge_output_format": "mp4",
        "quiet": True,
        "nocheckcertificate": True,
        "restrictfilenames": True,
        "noprogress": True,
        "format": f"{quality}[ext=mp4]/mp4/best",  # prefer mp4
        "http_headers": headers,
    }
    return ytdlp_opts

if download_btn:
    if not url.strip():
        st.error("Please paste a valid Instagram URL.")
    else:
        with st.spinner("Fetching…"):
            try:
                with tempfile.TemporaryDirectory() as tmp:
                    ydl_opts = get_ytdlp_opts(tmp)
                    with YoutubeDL(ydl_opts) as ydl:
                        info = ydl.extract_info(url, download=True)
                        # yt-dlp returns either a single dict or a playlist-like structure
                        if "_type" in info and info["_type"] == "playlist":
                            # Take first entry if multiple
                            info = info["entries"][0]

                        # Determine the actual output filename yt-dlp wrote
                        # Try common candidates:
                        base = info.get("title", "video")
                        vid_id = info.get("id", "vid")
                        # Scan tmp for a file ending with that id
                        chosen_path = None
                        for root, _, files in os.walk(tmp):
                            for f in files:
                                if vid_id in f and f.lower().endswith((".mp4", ".m4v", ".mov")):
                                    chosen_path = os.path.join(root, f)
                                    break
                            if chosen_path:
                                break

                        if not chosen_path:
                            # Fallback: just take the largest mp4
                            mp4s = [
                                os.path.join(tmp, f) for f in os.listdir(tmp)
                                if f.lower().endswith((".mp4", ".m4v", ".mov"))
                            ]
                            if not mp4s:
                                raise RuntimeError("No output video file was produced.")
                            chosen_path = max(mp4s, key=lambda p: os.path.getsize(p))

                        # Load into memory for Streamlit download
                        with open(chosen_path, "rb") as f:
                            video_bytes = f.read()

                        st.success("Done! Preview below 👇")
                        st.video(video_bytes)

                        safe_title = info.get("title") or "instagram_video"
                        filename = f"{safe_title[:60].strip().replace(' ', '_')}.mp4"

                        st.download_button(
                            label="Download MP4",
                            data=video_bytes,
                            file_name=filename,
                            mime="video/mp4",
                        )
            except Exception as e:
                st.error(f"Failed to fetch/download. Details: {e}")
                with st.expander("Show debug info"):
                    st.exception(e)


st.markdown(
    """
    <hr style="margin-top:2em; margin-bottom:1em; border: none; border-top: 2px solid #c7d2fe;">
    <div style="text-align:center;">
        <b>Notes</b><br>
        <span style="color:#6366f1;">Works best for public Reels/Posts. For private or age-gated content you can access, paste cookies (your own account).</span><br>
        <span style="color:#06b6d4;">Use responsibly and comply with Instagram’s Terms and content owners’ rights.</span>
    </div>
    <div style="text-align:center; margin-top:1.5em;">
        <a href="https://snapvideo.app/en" target="_blank" style="color:#6366f1; text-decoration:none; font-weight:600;">Inspired by SnapVideo</a>
    </div>
    """,
    unsafe_allow_html=True,
)
