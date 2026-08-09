import io
import zipfile

import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st

import helper
import preprocessor

# ---------------------------------------------------------------------------
# Page config & matplotlib defaults
# ---------------------------------------------------------------------------
st.set_page_config(page_title="WhatsApp Chat Analysis", layout="wide", initial_sidebar_state="collapsed")

plt.rcParams["figure.figsize"] = (12, 6)
plt.rcParams["font.size"] = 12
plt.rcParams["savefig.dpi"] = 300

# ---------------------------------------------------------------------------
# WhatsApp brand palette (mobile-first, Messenger-style dark)
# ---------------------------------------------------------------------------
WA_GREEN = "#00A884"      # WhatsApp header green
WA_GREEN_DARK = "#025144"
WA_GREEN_BTN = "#00A884"
WA_BG = "#0B141A"         # dark chat background
WA_PANEL = "#111B21"      # panel background
WA_CARD = "#1F2C34"       # card background
WA_CHAT_IN = "#202C33"    # incoming bubble
WA_CHAT_OUT = "#005C4B"   # outgoing bubble (green)
WA_TEXT = "#E9EDEF"
WA_MUTED = "#8696A0"
WA_BORDER = "#2A3942"
WA_TICK = "#53BDEB"

# ---------------------------------------------------------------------------
# Custom CSS – WhatsApp message dark theme (mobile-first)
# ---------------------------------------------------------------------------
st.markdown(
    f"""
<style>
    /* ── Global background ── */
    .stApp {{
        background-color: {WA_BG};
        background-image:
            radial-gradient(rgba(255,255,255,0.02) 1px, transparent 1px);
        background-size: 22px 22px;
    }}
    .block-container {{
        padding-top: 1.2rem;
        padding-bottom: 2rem;
        max-width: 900px;
    }}

    /* ── Hide default Streamlit header chrome on landing ── */
    header[data-testid="stHeader"] {{
        background: transparent;
    }}

    /* ── WhatsApp app header ── */
    .wa-header {{
        background: linear-gradient(135deg, {WA_GREEN} 0%, {WA_GREEN_DARK} 100%);
        border-radius: 16px;
        padding: 20px 22px;
        display: flex;
        align-items: center;
        gap: 14px;
        margin-bottom: 18px;
        box-shadow: 0 8px 24px rgba(0, 0, 0, 0.35);
    }}
    .wa-header .wa-logo {{
        width: 52px;
        height: 52px;
        border-radius: 50%;
        background: #fff;
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 28px;
        box-shadow: 0 4px 10px rgba(0,0,0,0.25);
        flex-shrink: 0;
    }}
    .wa-header .wa-title {{
        color: #fff;
        font-size: 1.45rem;
        font-weight: 800;
        letter-spacing: -0.3px;
        line-height: 1.2;
    }}
    .wa-header .wa-subtitle {{
        color: rgba(255,255,255,0.85);
        font-size: 0.82rem;
        margin-top: 2px;
    }}

    /* ── Mobile-first app bar (top green strip) ── */
    .wa-appbar {{
        background: {WA_GREEN};
        color: #fff;
        padding: 12px 16px;
        border-radius: 12px 12px 0 0;
        font-size: 0.95rem;
        font-weight: 600;
        display: flex;
        align-items: center;
        gap: 10px;
        margin-bottom: 0;
    }}

    /* ── Chat panel ── */
    .wa-chat-panel {{
        background: {WA_PANEL};
        border: 1px solid {WA_BORDER};
        border-radius: 0 0 14px 14px;
        padding: 18px;
        margin-bottom: 20px;
    }}

    /* ── Step cards (how to export) ── */
    .wa-step {{
        background: {WA_CARD};
        border: 1px solid {WA_BORDER};
        border-radius: 12px;
        padding: 14px 16px;
        margin-bottom: 10px;
        display: flex;
        align-items: flex-start;
        gap: 12px;
    }}
    .wa-step-num {{
        background: {WA_GREEN};
        color: #fff;
        width: 26px;
        height: 26px;
        border-radius: 50%;
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 0.8rem;
        font-weight: 700;
        flex-shrink: 0;
        margin-top: 1px;
    }}
    .wa-step-text {{
        color: {WA_TEXT};
        font-size: 0.92rem;
        line-height: 1.5;
    }}
    .wa-step-text strong {{ color: #fff; }}

    /* ── Upload dropzone wrapper ── */
    .wa-upload {{
        background: {WA_CARD};
        border: 2px dashed {WA_BORDER};
        border-radius: 14px;
        padding: 10px;
        margin: 16px 0 8px 0;
        transition: border-color 0.25s ease;
    }}
    .wa-upload:hover {{ border-color: {WA_GREEN}; }}
    .upload-container {{
        border: 2px dashed #3a4b54;
        border-radius: 14px;
    }}
    div[data-testid="stFileUploader"] {{
        background: {WA_CARD};
        border: 2px dashed #3a4b54;
        border-radius: 14px;
        padding: 20px 16px;
    }}
    div[data-testid="stFileUploader"]:hover {{
        border-color: {WA_GREEN};
    }}
    div[data-testid="stFileUploader"] section {{
        background: transparent;
        border: none;
        padding: 0;
    }}
    div[data-testid="stFileUploader"] button {{
        background: {WA_GREEN} !important;
        color: #fff !important;
        border: none !important;
        border-radius: 8px !important;
        font-weight: 600 !important;
    }}

    /* ── Landing helper / hint text ── */
    .wa-hint {{
        text-align: center;
        color: {WA_MUTED};
        font-size: 0.9rem;
        margin-top: 14px;
    }}
    .wa-hint .bounce {{
        display: inline-block;
        animation: wa-bounce 1.4s infinite;
    }}
    @keyframes wa-bounce {{
        0%, 100% {{ transform: translateY(0); }}
        50% {{ transform: translateY(6px); }}
    }}
    .wa-file-info {{
        text-align: center;
        color: {WA_MUTED};
        font-size: 0.75rem;
        letter-spacing: 0.4px;
        margin-top: 8px;
        text-transform: uppercase;
    }}

    /* ── Chat-bubble style notice ── */
    .wa-bubble-in {{
        background: {WA_CHAT_IN};
        color: {WA_TEXT};
        border-radius: 12px 12px 12px 2px;
        padding: 12px 16px;
        max-width: 88%;
        margin: 8px 0;
        font-size: 0.92rem;
        line-height: 1.55;
        box-shadow: 0 1px 1px rgba(0,0,0,0.25);
        border: 1px solid {WA_BORDER};
    }}
    .wa-bubble-in .wa-time {{
        display: block;
        text-align: right;
        color: {WA_MUTED};
        font-size: 0.68rem;
        margin-top: 6px;
        font-weight: 500;
    }}

    /* ── Metric cards (WhatsApp tiles) ── */
    .metric-card {{
        background: {WA_CARD};
        border: 1px solid {WA_BORDER};
        border-radius: 14px;
        padding: 18px 14px;
        text-align: center;
        color: {WA_TEXT};
        transition: border-color 0.25s ease, transform 0.2s ease;
        margin-bottom: 12px;
    }}
    .metric-card:hover {{
        border-color: {WA_GREEN};
        transform: translateY(-2px);
    }}
    .metric-card .emoji {{
        font-size: 1.5rem;
        display: block;
        margin-bottom: 6px;
    }}
    .metric-card .value {{
        font-size: 1.9rem;
        font-weight: 800;
        color: #fff;
        letter-spacing: -0.4px;
    }}
    .metric-card .label {{
        font-size: 0.72rem;
        color: {WA_MUTED};
        text-transform: uppercase;
        letter-spacing: 1.2px;
        margin-top: 4px;
        font-weight: 600;
    }}

    /* ── Insight chips ── */
    .insight-row {{
        display: flex;
        flex-wrap: wrap;
        gap: 10px;
        margin: 14px 0;
    }}
    .insight-chip {{
        background: {WA_CARD};
        border: 1px solid {WA_BORDER};
        border-radius: 12px;
        padding: 12px 14px;
        flex: 1 1 150px;
        min-width: 130px;
        text-align: center;
        transition: border-color 0.2s;
    }}
    .insight-chip:hover {{ border-color: {WA_GREEN}; }}
    .insight-chip .chip-emoji {{ font-size: 1.3rem; display: block; margin-bottom: 3px; }}
    .insight-chip .chip-value {{ font-size: 1.1rem; font-weight: 700; color: #fff; }}
    .insight-chip .chip-label {{
        font-size: 0.66rem;
        color: {WA_MUTED};
        text-transform: uppercase;
        letter-spacing: 0.6px;
        font-weight: 600;
    }}

    /* ── Summary banner (chat bubble) ── */
    .summary-banner {{
        background: {WA_CHAT_IN};
        border: 1px solid {WA_BORDER};
        border-left: 3px solid {WA_GREEN};
        border-radius: 4px 12px 12px 12px;
        padding: 16px 20px;
        margin: 14px 0;
        font-size: 0.95rem;
        line-height: 1.7;
        color: {WA_TEXT};
    }}
    .summary-banner strong {{ color: #fff; }}
    .summary-banner .highlight {{ color: {WA_GREEN}; font-weight: 700; }}

    /* ── Section headers ── */
    .section-header {{
        font-size: 1.1rem;
        font-weight: 700;
        margin-top: 26px;
        margin-bottom: 12px;
        padding-bottom: 8px;
        border-bottom: 2px solid {WA_BORDER};
        color: #fff;
        letter-spacing: 0.2px;
    }}

    /* ── Tabs (WhatsApp style) ── */
    .stTabs [data-baseweb="tab-list"] {{
        gap: 6px;
        background: {WA_PANEL};
        border: 1px solid {WA_BORDER};
        border-radius: 12px;
        padding: 6px;
    }}
    .stTabs [data-baseweb="tab"] {{
        border-radius: 8px;
        padding: 8px 18px;
        font-weight: 600;
        font-size: 0.9rem;
        color: {WA_MUTED};
        background: transparent;
        transition: all 0.2s;
    }}
    .stTabs [aria-selected="true"] {{
        background: {WA_GREEN} !important;
        color: #fff !important;
        border-radius: 8px !important;
    }}

    /* ── Buttons ── */
    .stButton > button {{
        background: {WA_GREEN} !important;
        color: #fff !important;
        border: none !important;
        border-radius: 10px !important;
        padding: 12px 30px !important;
        font-weight: 700 !important;
        font-size: 0.95rem !important;
        transition: opacity 0.2s, transform 0.15s !important;
        box-shadow: 0 4px 12px rgba(0, 168, 132, 0.3) !important;
    }}
    .stButton > button:hover {{
        opacity: 0.9 !important;
        transform: translateY(-1px);
    }}
    div[data-testid="stDownloadButton"] button {{
        background: {WA_CARD} !important;
        color: {WA_TEXT} !important;
        border: 1px solid {WA_BORDER} !important;
        border-radius: 10px !important;
        font-weight: 600 !important;
    }}
    div[data-testid="stDownloadButton"] button:hover {{
        border-color: {WA_GREEN} !important;
        color: #fff !important;
    }}

    /* ── Selectbox / inputs ── */
    div[data-baseweb="select"] > div {{
        background: {WA_CARD} !important;
        border-color: {WA_BORDER} !important;
        border-radius: 10px !important;
    }}
    div[data-baseweb="select"] li {{
        background: {WA_CARD} !important;
    }}
    div[data-testid="stTextInput"] input {{
        background: {WA_CARD} !important;
        color: {WA_TEXT} !important;
        border: 1px solid {WA_BORDER} !important;
        border-radius: 10px !important;
    }}

    /* ── DataFrames ── */
    div[data-testid="stDataFrame"] {{
        border: 1px solid {WA_BORDER};
        border-radius: 12px;
        overflow: hidden;
    }}
    div[data-testid="stDataFrame"] div[role="table"], 
    div[data-testid="stDataFrame"] div[data-testid="stDataFrameResizable"] {{
        background: {WA_CARD} !important;
    }}
    .stDataFrame thead th {{
        background: {WA_PANEL} !important;
        color: {WA_GREEN} !important;
        font-weight: 700 !important;
    }}

    /* ── Expander ── */
    details {{
        background: {WA_CARD};
        border: 1px solid {WA_BORDER};
        border-radius: 12px;
        padding: 4px 8px;
        margin-bottom: 10px;
    }}

    /* ── Spinner & captions ── */
    .stSpinner > div {{
        border-top-color: {WA_GREEN} !important;
    }}
    .stCaption, .stCaption * {{ color: {WA_MUTED} !important; }}

    /* ── Metric styling inside Streamlit native elements ── */
    [data-testid="stMetric"] {{
        background: {WA_CARD};
        border: 1px solid {WA_BORDER};
        border-radius: 14px;
        padding: 14px;
    }}
    [data-testid="stMetricValue"] {{
        color: #fff;
        font-weight: 800;
    }}

    /* ── Scrollbar (desktop nicety) ── */
    ::-webkit-scrollbar {{ width: 8px; height: 8px; }}
    ::-webkit-scrollbar-track {{ background: {WA_BG}; }}
    ::-webkit-scrollbar-thumb {{ background: {WA_BORDER}; border-radius: 4px; }}
    ::-webkit-scrollbar-thumb:hover {{ background: {WA_MUTED}; }}

    /* ── Word-rank table (emoji + number) ── */
    .wa-word-table {{
        width: 100%;
        border-collapse: separate;
        border-spacing: 0 6px;
        margin: 10px 0;
    }}
    .wa-word-table th {{
        color: {WA_MUTED};
        font-size: 0.68rem;
        text-transform: uppercase;
        letter-spacing: 1px;
        text-align: left;
        padding: 6px 12px;
        font-weight: 700;
    }}
    .wa-word-table td {{
        background: {WA_CARD};
        border: 1px solid {WA_BORDER};
        padding: 10px 12px;
        font-size: 0.95rem;
        color: {WA_TEXT};
    }}
    .wa-word-table tr td:first-child {{
        border-radius: 10px 0 0 10px;
        text-align: center;
        width: 44px;
        color: {WA_GREEN};
        font-weight: 800;
    }}
    .wa-word-table tr td:last-child {{
        border-radius: 0 10px 10px 0;
        text-align: right;
        font-weight: 700;
        color: #fff;
        width: 70px;
    }}
    .wa-word-table .tick {{ color: {WA_TICK}; font-size: 0.8rem; }}

    /* ── Scrollable table container ── */
    .wa-table-scroll {{
        max-height: 420px;
        overflow-y: auto;
        border: 1px solid {WA_BORDER};
        border-radius: 12px;
        padding: 4px 8px;
        background: {WA_PANEL};
        scrollbar-width: thin;
        scrollbar-color: {WA_BORDER} {WA_PANEL};
    }}
    .wa-table-scroll::-webkit-scrollbar {{
        width: 6px;
    }}
    .wa-table-scroll::-webkit-scrollbar-track {{
        background: {WA_PANEL};
    }}
    .wa-table-scroll::-webkit-scrollbar-thumb {{
        background: {WA_BORDER};
        border-radius: 3px;
    }}
    .wa-table-scroll::-webkit-scrollbar-thumb:hover {{
        background: {WA_MUTED};
    }}
</style>
""",
    unsafe_allow_html=True,
)

# ---------------------------------------------------------------------------
# Cached helpers
# ---------------------------------------------------------------------------
@st.cache_data
def _preprocess_data(data: str):
    return preprocessor.preprocess(data)


@st.cache_data
def _chat_summary(selected_user: str, df: pd.DataFrame):
    return helper.chat_summary(selected_user, df)


@st.cache_data
def _monthly_timeline(selected_user: str, df: pd.DataFrame):
    return helper.monthly_timeline(selected_user, df)


@st.cache_data
def _week_activity_map(selected_user: str, df: pd.DataFrame):
    return helper.week_activity_map(selected_user, df)


@st.cache_data
def _month_activity_map(selected_user: str, df: pd.DataFrame):
    return helper.month_activity_map(selected_user, df)


@st.cache_data
def _hour_activity_map(selected_user: str, df: pd.DataFrame):
    return helper.hour_activity_map(selected_user, df)


@st.cache_data
def _activity_heatmap(selected_user: str, df: pd.DataFrame):
    return helper.activity_heatmap(selected_user, df)


@st.cache_data
def _most_busy_users(df: pd.DataFrame):
    return helper.most_busy_users(df)


@st.cache_data
def _most_common_words(selected_user: str, df: pd.DataFrame):
    return helper.most_common_words(selected_user, df)


@st.cache_data
def _emoji_helper(selected_user: str, df: pd.DataFrame):
    return helper.emoji_helper(selected_user, df)


@st.cache_data
def _create_wordcloud(selected_user: str, df: pd.DataFrame):
    return helper.create_wordcloud(selected_user, df)


# ---------------------------------------------------------------------------
# UI helpers
# ---------------------------------------------------------------------------
def render_word_table(common_words: pd.DataFrame):
    """Render all most common words as a scrollable styled table."""
    rows = []
    for rank, (_, row) in enumerate(common_words.iterrows(), start=1):
        rows.append(
            f"""<tr>
                <td>{rank}</td>
                <td><strong>{row['word']}</strong></td>
                <td>{row['count']:,} <span class="tick">✓✓</span></td>
            </tr>"""
        )
    html = f"""
    <div class="wa-table-scroll">
    <table class="wa-word-table">
        <thead>
            <tr>
                <th>#</th>
                <th>Word</th>
                <th>Count</th>
            </tr>
        </thead>
        <tbody>
            {''.join(rows)}
        </tbody>
    </table>
    </div>
    """
    st.markdown(html, unsafe_allow_html=True)


def render_emoji_table(emoji_df: pd.DataFrame):
    """Render all emojis as a scrollable styled table."""
    rows = []
    for rank, (_, row) in enumerate(emoji_df.iterrows(), start=1):
        rows.append(
            f"""<tr>
                <td>{rank}</td>
                <td style="font-size:1.2rem;">{row['emoji']}</td>
                <td>{row['count']:,} <span class="tick">✓✓</span></td>
            </tr>"""
        )
    html = f"""
    <div class="wa-table-scroll">
    <table class="wa-word-table">
        <thead>
            <tr>
                <th>#</th>
                <th>Emoji</th>
                <th>Count</th>
            </tr>
        </thead>
        <tbody>
            {''.join(rows)}
        </tbody>
    </table>
    </div>
    """
    st.markdown(html, unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# LANDING PAGE (WhatsApp mobile-first)
# ---------------------------------------------------------------------------

# ---- WhatsApp header ----
st.markdown(
    f"""
    <div class="wa-header">
        <div class="wa-logo">💬</div>
        <div>
            <div class="wa-title">WhatsApp Chat Analysis</div>
            <div class="wa-subtitle">🔍 Turn your chat history into beautiful insights</div>
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

# ---- Green app bar + chat panel ----
st.markdown(
    f"""
    <div class="wa-appbar">📱 How to export WhatsApp chat on phone</div>
    <div class="wa-chat-panel">
    """,
    unsafe_allow_html=True,
)

steps = [
    ("Open WhatsApp and go to the chat you want to export.", "📲"),
    ("Tap the chat name at the top to open <strong>Chat info</strong>.", "👤"),
    ("Tap <strong>More (⋮)</strong> → <strong>Export chat</strong>.", "⋮"),
    ("Choose <strong>Without media</strong> to keep the file small.", "📉"),
    ("Save or share the <strong>.txt / .zip</strong> file to your device.", "💾"),
]
for i, (text, _emoji) in enumerate(steps, start=1):
    st.markdown(
        f"""<div class="wa-step">
            <div class="wa-step-num">{i}</div>
            <div class="wa-step-text">{text}</div>
        </div>""",
        unsafe_allow_html=True,
    )

st.markdown("</div>", unsafe_allow_html=True)

# ---- Uploader ----
st.markdown(
    """
    <div class="wa-appbar" style="border-radius:12px;">📂 Upload your exported chat</div>
    """,
    unsafe_allow_html=True,
)

uploaded_file = st.file_uploader(
    "Choose an exported WhatsApp chat (.txt or .zip)",
    type=["txt", "zip"],
    label_visibility="collapsed",
)

st.markdown(
    '<div class="wa-file-info">⬆ 500MB per file • TXT, ZIP</div>',
    unsafe_allow_html=True,
)

if uploaded_file is None:
    st.markdown(
        f"""
        <div class="wa-bubble-in">
            👆 <strong>Upload an exported WhatsApp .txt or .zip chat file</strong> to begin.
            <span class="wa-time">📅 Today • <span class="bounce">⬆️</span></span>
        </div>
        <div class="wa-hint">
            We'll analyse messages, words, emojis & activity instantly. ⚡
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.stop()

# ---------------------------------------------------------------------------
# Decode
# ---------------------------------------------------------------------------
if uploaded_file.name.lower().endswith(".zip"):
    with zipfile.ZipFile(uploaded_file) as zf:
        txt_files = [n for n in zf.namelist() if n.lower().endswith(".txt")]
        if not txt_files:
            st.error("No .txt chat file found inside the zip.")
            st.stop()
        chosen = txt_files[0]
        if len(txt_files) > 1:
            chosen = st.selectbox("Select the chat file to analyse", txt_files)
        data = zf.read(chosen).decode("utf-8-sig", errors="replace")
else:
    data = uploaded_file.getvalue().decode("utf-8-sig", errors="replace")

# ---------------------------------------------------------------------------
# Parse
# ---------------------------------------------------------------------------
with st.spinner("🔍 Parsing chat file…"):
    df = _preprocess_data(data)

if df.empty:
    st.error(
        "No WhatsApp messages were recognised. "
        "Please export the chat as a .txt file (without media) and try again."
    )
    st.stop()

# ---------------------------------------------------------------------------
# User selector
# ---------------------------------------------------------------------------
user_list = sorted(user for user in df["user"].unique() if user != helper.SYSTEM_USER)
user_list.insert(0, "Overall")
selected_user = st.selectbox("👤 Show analysis for", user_list, key="selected_user")

if st.button("✨ Show Analysis", type="primary"):
    st.session_state.show_analysis = True

if not st.session_state.get("show_analysis"):
    st.markdown(
        """
        <div class="wa-hint">
            👆 Tap <strong>✨ Show Analysis</strong> to reveal your chat insights.
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.stop()

# ---------------------------------------------------------------------------
# Analysis tabs
# ---------------------------------------------------------------------------
num_messages, words, media_messages, links = helper.fetch_stats(selected_user, df)
summary = _chat_summary(selected_user, df)

tab1, tab2, tab3 = st.tabs(
    ["📊 Overview", "💬 Words & Emoji", "🔍 Search & Report"]
)

# ===========================================================================
# TAB 1 – OVERVIEW
# ===========================================================================
with tab1:
    # ── Top Statistics (metric cards) ──
    st.markdown('<p class="section-header">📈 Top Statistics</p>', unsafe_allow_html=True)
    c1, c2 = st.columns(2)
    with c1:
        st.markdown(
            f"""<div class="metric-card">
                <span class="emoji">💬</span>
                <div class="value">{num_messages:,}</div>
                <div class="label">Total Messages</div>
            </div>""",
            unsafe_allow_html=True,
        )
    with c2:
        st.markdown(
            f"""<div class="metric-card">
                <span class="emoji">📝</span>
                <div class="value">{words:,}</div>
                <div class="label">Total Words</div>
            </div>""",
            unsafe_allow_html=True,
        )
    c3, c4 = st.columns(2)
    with c3:
        st.markdown(
            f"""<div class="metric-card">
                <span class="emoji">🖼️</span>
                <div class="value">{media_messages:,}</div>
                <div class="label">Media Shared</div>
            </div>""",
            unsafe_allow_html=True,
        )
    with c4:
        st.markdown(
            f"""<div class="metric-card">
                <span class="emoji">🔗</span>
                <div class="value">{links:,}</div>
                <div class="label">Links Shared</div>
            </div>""",
            unsafe_allow_html=True,
        )

    # ── Conversation Insights (chat bubble) ──
    st.markdown('<p class="section-header">🧠 Conversation Insights</p>', unsafe_allow_html=True)

    scope = "the selected chat" if selected_user == "Overall" else selected_user
    st.markdown(
        f"""<div class="summary-banner">
            Across the full chat, <strong>{scope}</strong> had
            <strong>{summary['active_days']} active days</strong> and
            <strong>{summary['participants']} participants</strong>.
            The busiest day was <strong>{summary['busiest_date']}</strong>
            with <span class="highlight">{summary['busiest_messages']} messages</span>.
            On average, messages contained <strong>{summary['average_words']} words</strong> each.
        </div>""",
        unsafe_allow_html=True,
    )

    # Insight chips row
    chips_html = '<div class="insight-row">'

    if summary["top_user"] and selected_user == "Overall":
        chips_html += f"""<div class="insight-chip">
            <span class="chip-emoji">🏆</span>
            <div class="chip-value">{summary['top_user']}</div>
            <div class="chip-label">Most Active ({summary['top_user_messages']} msgs)</div>
        </div>"""

    if summary["peak_hour"] is not None:
        ampm = f"{summary['peak_hour'] % 12 or 12}{'AM' if summary['peak_hour'] < 12 else 'PM'}"
        chips_html += f"""<div class="insight-chip">
            <span class="chip-emoji">⏰</span>
            <div class="chip-value">{ampm}</div>
            <div class="chip-label">Peak Chatting Hour</div>
        </div>"""

    if summary["top_word"]:
        chips_html += f"""<div class="insight-chip">
            <span class="chip-emoji">🔤</span>
            <div class="chip-value">{summary['top_word']}</div>
            <div class="chip-label">Most Used Word</div>
        </div>"""

    chips_html += f"""<div class="insight-chip">
        <span class="chip-emoji">📅</span>
        <div class="chip-value">{summary['active_days']}</div>
        <div class="chip-label">Active Days</div>
    </div>"""

    chips_html += "</div>"
    st.markdown(chips_html, unsafe_allow_html=True)

    # ── Busiest users ──
    if selected_user == "Overall":
        st.markdown('<p class="section-header">👥 Most Busy Users</p>', unsafe_allow_html=True)
        busy_counts, busy_table = _most_busy_users(df)
        col1, col2 = st.columns(2)
        with col1:
            st.bar_chart(busy_counts, width="stretch")
        with col2:
            st.dataframe(busy_table, width="stretch")

    # ── Monthly timeline ──
    st.markdown('<p class="section-header">📅 Monthly Timeline</p>', unsafe_allow_html=True)
    monthly = _monthly_timeline(selected_user, df)
    st.line_chart(monthly.set_index("time")["message"], width="stretch")

    # ── Activity maps ──
    st.markdown('<p class="section-header">🗺️ Activity Maps</p>', unsafe_allow_html=True)
    col1, col2 = st.columns(2)
    with col1:
        st.markdown("**📆 Weekly Activity**")
        week_act = _week_activity_map(selected_user, df)
        st.bar_chart(week_act, width="stretch")
    with col2:
        st.markdown("**📅 Monthly Activity**")
        month_act = _month_activity_map(selected_user, df)
        st.bar_chart(month_act, width="stretch")

    # ── Hourly activity ──
    st.markdown('<p class="section-header">⏰ Hourly Activity</p>', unsafe_allow_html=True)
    hour_act = _hour_activity_map(selected_user, df)
    st.bar_chart(hour_act, width="stretch")

    # ── Activity heatmap ──
    st.markdown('<p class="section-header">🔥 Activity Heatmap</p>', unsafe_allow_html=True)
    heatmap = _activity_heatmap(selected_user, df)
    fig, ax = plt.subplots(figsize=(14, 6))
    im = ax.imshow(heatmap, aspect="auto", cmap="YlOrRd")
    ax.set_xticks(range(len(heatmap.columns)))
    ax.set_xticklabels(heatmap.columns, rotation=45, ha="right", fontsize=8)
    ax.set_yticks(range(len(heatmap.index)))
    ax.set_yticklabels(heatmap.index, fontsize=10)
    for i in range(heatmap.shape[0]):
        for j in range(heatmap.shape[1]):
            val = heatmap.iloc[i, j]
            if val > 0:
                ax.text(j, i, str(val), ha="center", va="center", fontsize=7)
    plt.colorbar(im, ax=ax, label="Messages")
    st.pyplot(fig, width="stretch")

# ===========================================================================
# TAB 2 – WORDS & EMOJI
# ===========================================================================
with tab2:
    st.markdown('<p class="section-header">📊 Most Common Words</p>', unsafe_allow_html=True)
    common_words = _most_common_words(selected_user, df)
    if not common_words.empty:
        col1, col2 = st.columns(2)
        with col1:
            # Emoji + number table format
            st.markdown("**📋 Word Frequency Table**")
            render_word_table(common_words)
        with col2:
            st.markdown("**📊 Word Frequency Chart**")
            st.bar_chart(common_words.set_index("word")["count"], width="stretch")
    else:
        st.info("No text messages to analyse.")

    st.markdown('<p class="section-header">☁️ Word Cloud</p>', unsafe_allow_html=True)
    wc = _create_wordcloud(selected_user, df)
    if wc is not None:
        fig, ax = plt.subplots()
        ax.imshow(wc, interpolation="bilinear")
        ax.axis("off")
        st.pyplot(fig, width="stretch")
    else:
        st.info("Not enough text to generate a word cloud.")

    st.markdown('<p class="section-header">😀 Emoji Analysis</p>', unsafe_allow_html=True)
    emoji_df = _emoji_helper(selected_user, df)
    if not emoji_df.empty:
        col1, col2 = st.columns(2)
        with col1:
            # Emoji + number table format
            st.markdown("**😀 Emoji Frequency Table**")
            render_emoji_table(emoji_df)
        with col2:
            st.markdown("**📊 Emoji Chart**")
            st.bar_chart(
                emoji_df.head(10).set_index("emoji")["count"],
                width="stretch",
            )
    else:
        st.info("No emojis found in the chat.")

# ===========================================================================
# TAB 3 – SEARCH & REPORT
# ===========================================================================
with tab3:
    st.markdown('<p class="section-header">🔎 Search Messages</p>', unsafe_allow_html=True)
    search_query = st.text_input("Search for messages", key="search_query")
    if search_query:
        results = helper.search_messages(selected_user, df, search_query)
        if results.empty:
            st.info("No messages match your search.")
        else:
            st.caption(f"Showing up to 200 of {len(results)} results.")
            st.dataframe(results.head(200), width="stretch")

    st.markdown('<p class="section-header">📥 Download Report</p>', unsafe_allow_html=True)
    csv_data = helper.build_report_csv(selected_user, df)
    st.download_button(
        label="📥 Download CSV Report",
        data=csv_data,
        file_name="whatsapp_analysis_report.csv",
        mime="text/csv",
    )