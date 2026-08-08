# WhatsApp Chat Analysis

An interactive Streamlit dashboard for analysing an exported WhatsApp chat.
It includes a plain-language chat summary, message activity,
participation, a word cloud, common words, links, media, and emoji insights.

## Run locally

```bash
pip install -r requirements.txt
streamlit run app.py
```

Export a WhatsApp conversation as a `.txt` file, then upload it in the app.
Both 24-hour and AM/PM export formats are supported.

## Deploy with Streamlit Community Cloud

1. Create a new GitHub repository and upload this project's files.
2. In [Streamlit Community Cloud](https://share.streamlit.io/), select **Create app**.
3. Choose the GitHub repository and branch.
4. Set the main file path to `app.py`.
5. Click **Deploy**.

Streamlit automatically installs the packages listed in `requirements.txt`.
