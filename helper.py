from collections import Counter
from html import escape
import io
from pathlib import Path
import re

import emoji
import matplotlib
import pandas as pd
from wordcloud import WordCloud


STOP_WORDS = set(
    Path(__file__).with_name("stop_hinglish.txt").read_text(encoding="utf-8").split()
)
MEDIA_MARKER = "<media omitted>"
SYSTEM_USER = "group_notification"
URL_PATTERN = re.compile(r"(?:https?://|www\.)[^\s<>]+", re.IGNORECASE)
DELETED_MESSAGE_PATTERN = re.compile(
    r"^(?:this message was deleted|you deleted this message)[.!]?$",
    re.IGNORECASE,
)


def _messages_for(selected_user, df):
    if selected_user != "Overall":
        df = df[df["user"] == selected_user]
    return df.copy()


def _content_messages(selected_user, df):
    df = _messages_for(selected_user, df)
    return df[
        (df["user"] != SYSTEM_USER)
        & ~df["message"].str.lower().str.contains(MEDIA_MARKER, na=False)
        & ~df["message"].str.match(DELETED_MESSAGE_PATTERN, na=False)
    ].copy()


def _words(messages):
    """Return readable single words for the word-focused visualisations."""
    return [
        word
        for message in messages
        for word in re.findall(r"[^\W\d_]+(?:'[^\W\d_]+)?", message.lower(), flags=re.UNICODE)
        if word not in STOP_WORDS
    ]


def fetch_stats(selected_user, df):
    df = _messages_for(selected_user, df)
    words = [word for message in df["message"] for word in message.split()]
    media_messages = df["message"].str.lower().str.contains(MEDIA_MARKER, na=False).sum()
    links = [url for message in df["message"] for url in URL_PATTERN.findall(message)]
    return len(df), len(words), int(media_messages), len(links)


def most_busy_users(df):
    users = df[df["user"] != SYSTEM_USER]["user"]
    counts = users.value_counts().head()
    percentages = (users.value_counts(normalize=True) * 100).round(2)
    table = percentages.rename_axis("name").reset_index(name="percent")
    return counts, table


def create_wordcloud(selected_user, df):
    words = _words(_content_messages(selected_user, df)["message"])
    if not words:
        return None
    return WordCloud(
        width=900,
        height=500,
        min_font_size=10,
        background_color="white",
        collocations=False,
        prefer_horizontal=0.9,
    ).generate(" ".join(words))


def most_common_words(selected_user, df, limit=40):
    words = _words(_content_messages(selected_user, df)["message"])
    return pd.DataFrame(Counter(words).most_common(limit), columns=["word", "count"])


def emoji_helper(selected_user, df):
    messages = _messages_for(selected_user, df)["message"]
    emojis = [item["emoji"] for message in messages for item in emoji.emoji_list(message)]
    return pd.DataFrame(Counter(emojis).most_common(), columns=["emoji", "count"])


def monthly_timeline(selected_user, df):
    df = _messages_for(selected_user, df)
    timeline = df.groupby(["year", "month_num", "month"], sort=True).size().reset_index(name="message")
    timeline["time"] = timeline["month"].str[:3] + "-" + timeline["year"].astype(str)
    return timeline


def daily_timeline(selected_user, df):
    df = _messages_for(selected_user, df)
    return df.groupby("only_date", sort=True).size().reset_index(name="message")


def week_activity_map(selected_user, df):
    df = _messages_for(selected_user, df)
    order = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    return df["day_name"].value_counts().reindex(order, fill_value=0)


def month_activity_map(selected_user, df):
    df = _messages_for(selected_user, df)
    order = list(pd.date_range("2024-01-01", periods=12, freq="MS").month_name())
    return df["month"].value_counts().reindex(order, fill_value=0)


def hour_activity_map(selected_user, df):
    df = _messages_for(selected_user, df)
    return df["hour"].value_counts().reindex(range(24), fill_value=0)


def conversation_insights(selected_user, df):
    messages = _messages_for(selected_user, df)
    text_messages = _content_messages(selected_user, df)
    daily_counts = messages.groupby("only_date").size()
    busiest_date = daily_counts.idxmax() if not daily_counts.empty else None
    words = sum(len(message.split()) for message in text_messages["message"])
    return {
        "active_days": int(messages["only_date"].nunique()),
        "busiest_date": busiest_date,
        "busiest_messages": int(daily_counts.max()) if not daily_counts.empty else 0,
        "average_words": round(words / len(text_messages), 1) if len(text_messages) else 0,
    }


def chat_summary(selected_user, df):
    """Return the headline facts used in the plain-language summary."""
    messages = _messages_for(selected_user, df)
    people = messages[messages["user"] != SYSTEM_USER]
    insights = conversation_insights(selected_user, df)
    hourly_counts = messages["hour"].value_counts()
    top_user = people["user"].value_counts()
    common_words = most_common_words(selected_user, df)

    return {
        "participants": int(people["user"].nunique()),
        "top_user": top_user.index[0] if not top_user.empty else None,
        "top_user_messages": int(top_user.iloc[0]) if not top_user.empty else 0,
        "peak_hour": int(hourly_counts.index[0]) if not hourly_counts.empty else None,
        "top_word": common_words.iloc[0]["word"] if not common_words.empty else None,
        **insights,
    }


def activity_heatmap(selected_user, df):
    df = _messages_for(selected_user, df)
    days = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    periods = [f"{hour:02d}-{(hour + 1) % 24:02d}" for hour in range(24)]
    return df.pivot_table(
        index="day_name", columns="period", values="message", aggfunc="count", fill_value=0
    ).reindex(index=days, columns=periods, fill_value=0)


def search_messages(selected_user, df, query):
    """Return messages containing the search query for the selected user."""
    df = _messages_for(selected_user, df)
    query = query.strip()
    if not query:
        return pd.DataFrame(columns=["date", "user", "message"])
    mask = df["message"].str.contains(re.escape(query), case=False, na=False)
    return df.loc[mask, ["date", "user", "message"]].copy()


def configure_emoji_font():
    """Configure matplotlib to use a font that supports emoji glyphs."""
    from matplotlib import font_manager

    candidates = ["Segoe UI Emoji", "Apple Color Emoji", "Noto Color Emoji", "DejaVu Sans"]
    available = {f.name for f in font_manager.fontManager.ttflist}
    for name in candidates:
        if name in available:
            matplotlib.rcParams["font.family"] = [name, "DejaVu Sans"]
            return name
    return None


def build_report_csv(selected_user, df, stats=None):
    """Build a CSV report containing the key analysis tables."""
    import io

    if stats is None:
        stats = fetch_stats(selected_user, df)

    buffer = io.StringIO()
    stats_df = pd.DataFrame(
        {
            "Metric": ["Total Messages", "Total Words", "Media Shared", "Links Shared"],
            "Value": [stats[0], stats[1], stats[2], stats[3]],
        }
    )
    stats_df.to_csv(buffer, index=False)
    buffer.write("\n\n")

    words = most_common_words(selected_user, df)
    buffer.write("Most Common Words\n")
    if words.empty:
        buffer.write("No text messages to analyse.\n")
    else:
        words.to_csv(buffer, index=False)
    buffer.write("\n\n")

    emojis = emoji_helper(selected_user, df)
    buffer.write("Emoji Analysis\n")
    if emojis.empty:
        buffer.write("No emoji shared.\n")
    else:
        emojis.to_csv(buffer, index=False)

    if selected_user == "Overall":
        buffer.write("\n\nParticipation\n")
        _, participation = most_busy_users(df)
        if participation.empty:
            buffer.write("No participants.\n")
        else:
            participation.to_csv(buffer, index=False)

    return buffer.getvalue()


def build_report_pdf(selected_user, df, stats=None):
    """Build a compact WhatsApp analysis PDF entirely in memory."""
    from reportlab.lib import colors
    from reportlab.lib.enums import TA_CENTER
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.units import mm
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    if stats is None:
        stats = fetch_stats(selected_user, df)

    messages = _messages_for(selected_user, df)
    people = messages[messages["user"] != SYSTEM_USER]
    date_range = "No dated messages"
    if not messages.empty:
        date_range = f"{messages['date'].min():%d %b %Y} to {messages['date'].max():%d %b %Y}"

    buffer = io.BytesIO()
    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=18 * mm,
        leftMargin=18 * mm,
        topMargin=17 * mm,
        bottomMargin=17 * mm,
        title="WhatsApp Chat Analysis Report",
    )
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "ReportTitle",
        parent=styles["Title"],
        textColor=colors.HexColor("#025144"),
        alignment=TA_CENTER,
        spaceAfter=8 * mm,
    )
    heading_style = ParagraphStyle(
        "ReportHeading",
        parent=styles["Heading2"],
        textColor=colors.HexColor("#025144"),
        spaceBefore=5 * mm,
        spaceAfter=3 * mm,
    )
    body_style = ParagraphStyle("ReportBody", parent=styles["BodyText"], leading=15)

    def report_table(rows, widths=None):
        table = Table(rows, colWidths=widths, repeatRows=1)
        table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#025144")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#D5DFDD")),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F2F7F5")]),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 7),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 7),
                    ("TOPPADDING", (0, 0), (-1, -1), 6),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                ]
            )
        )
        return table

    scope = "Entire chat" if selected_user == "Overall" else selected_user
    story = [
        Paragraph("WhatsApp Chat Analysis", title_style),
        Paragraph(f"<b>Scope:</b> {escape(str(scope))}<br/><b>Chat period:</b> {date_range}", body_style),
        Spacer(1, 5 * mm),
        Paragraph("Summary", heading_style),
        report_table(
            [
                ["Metric", "Value"],
                ["Total messages", f"{stats[0]:,}"],
                ["Total words", f"{stats[1]:,}"],
                ["Media shared", f"{stats[2]:,}"],
                ["Links shared", f"{stats[3]:,}"],
                ["Participants", f"{people['user'].nunique():,}"],
            ],
            widths=[95 * mm, 65 * mm],
        ),
    ]

    words = most_common_words(selected_user, df, limit=10)
    if not words.empty:
        story.extend(
            [
                Paragraph("Most Used Words", heading_style),
                report_table(
                    [["Rank", "Word", "Count"]]
                    + [
                        [str(rank), escape(str(row["word"])), f"{int(row['count']):,}"]
                        for rank, (_, row) in enumerate(words.iterrows(), start=1)
                    ],
                    widths=[25 * mm, 95 * mm, 40 * mm],
                ),
            ]
        )

    if selected_user == "Overall":
        _, participation = most_busy_users(df)
        if not participation.empty:
            story.extend(
                [
                    Paragraph("Participation", heading_style),
                    report_table(
                        [["Participant", "Share of messages"]]
                        + [
                            [escape(str(row["name"])), f"{float(row['percent']):.2f}%"]
                            for _, row in participation.head(10).iterrows()
                        ],
                        widths=[115 * mm, 45 * mm],
                    ),
                ]
            )

    document.build(story)
    return buffer.getvalue()
