import re

import pandas as pd


# Matches both of WhatsApp's common export formats, for example:
# 12/01/2024, 09:30 - Alice: Hello
# 12/01/24, 9:30 PM - Alice: Hello
TIMESTAMP_PATTERN = re.compile(
    r"^\[?(?P<date>\d{1,2}/\d{1,2}/\d{2,4}),\s*"
    r"(?P<time>\d{1,2}:\d{2}(?::\d{2})?(?:\s*[AaPp][Mm])?)\]?\s*-\s*",
    re.MULTILINE,
)


def preprocess(data, data_is_12_24=None, progress_callback=None):
    """Convert a WhatsApp text export into a DataFrame used by the dashboard.

    If ``progress_callback`` is provided, it is called with a float in
    [0, 1] as parsing progresses so the UI can show a progress bar.
    """
    matches = list(TIMESTAMP_PATTERN.finditer(data.replace("\ufeff", "")))
    rows = []
    total = len(matches)

    for index, match in enumerate(matches):
        message_end = matches[index + 1].start() if index + 1 < len(matches) else len(data)
        user_message = data[match.end() : message_end].strip()
        timestamp = pd.to_datetime(
            f"{match.group('date')} {match.group('time')}",
            dayfirst=True,
            format="mixed",
            errors="coerce",
        )
        if pd.isna(timestamp):
            continue

        user, separator, message = user_message.partition(": ")
        if separator:
            rows.append((timestamp, user.strip(), message.strip()))
        else:
            rows.append((timestamp, "group_notification", user_message))

        if progress_callback is not None and total:
            progress_callback((index + 1) / total)

    df = pd.DataFrame(rows, columns=["date", "user", "message"])
    if df.empty:
        return pd.DataFrame(
            columns=[
                "date", "user", "message", "only_date", "year", "month_num", "month",
                "day", "day_name", "hour", "minute", "period",
            ]
        )

    df["only_date"] = df["date"].dt.date
    df["year"] = df["date"].dt.year
    df["month_num"] = df["date"].dt.month
    df["month"] = df["date"].dt.month_name()
    df["day"] = df["date"].dt.day
    df["day_name"] = df["date"].dt.day_name()
    df["hour"] = df["date"].dt.hour
    df["minute"] = df["date"].dt.minute
    df["period"] = df["hour"].map(lambda hour: f"{hour:02d}-{(hour + 1) % 24:02d}")
    return df