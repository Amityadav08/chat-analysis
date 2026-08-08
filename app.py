import matplotlib.pyplot as plt
import streamlit as st

import helper
import preprocessor


st.set_page_config(page_title="WhatsApp Chat Analysis", layout="wide")
st.sidebar.title("WhatsApp Chat Analysis")
uploaded_file = st.sidebar.file_uploader("Choose an exported WhatsApp chat (.txt)", type=["txt"])

if uploaded_file is None:
    st.title("WhatsApp Chat Analysis")
    st.info("Upload an exported WhatsApp .txt chat file from the sidebar to begin.")
else:
    data = uploaded_file.getvalue().decode("utf-8-sig", errors="replace")
    df = preprocessor.preprocess(data)

    if df.empty:
        st.error("No WhatsApp messages were recognised. Export the chat as a .txt file and try again.")
        st.stop()

    user_list = sorted(user for user in df["user"].unique() if user != helper.SYSTEM_USER)
    user_list.insert(0, "Overall")
    selected_user = st.sidebar.selectbox("Show analysis for", user_list)

    if st.sidebar.button("Show Analysis", type="primary"):
        num_messages, words, media_messages, links = helper.fetch_stats(selected_user, df)
        st.title("Top Statistics")
        col1, col2, col3, col4 = st.columns(4)
        col1.metric("Total Messages", num_messages)
        col2.metric("Total Words", words)
        col3.metric("Media Shared", media_messages)
        col4.metric("Links Shared", links)

        summary = helper.chat_summary(selected_user, df)
        st.title("Chat Summary")
        scope = "the selected chat" if selected_user == "Overall" else selected_user
        summary_text = (
            f"Across the full chat, **{scope}** had **{summary['active_days']} active days** and "
            f"was busiest on **{summary['busiest_date']}** with "
            f"**{summary['busiest_messages']} messages**. "
            f"Messages were most often sent around **{summary['peak_hour']:02d}:00**."
        )
        if selected_user == "Overall" and summary["top_user"]:
            summary_text += (
                f" **{summary['top_user']}** contributed the most messages "
                f"(**{summary['top_user_messages']}**)."
            )
        if summary["top_word"]:
            summary_text += f" The most-used word was **{summary['top_word']}**."
        st.info(summary_text)

        st.title("Monthly Timeline")
        timeline = helper.monthly_timeline(selected_user, df)
        fig, ax = plt.subplots()
        ax.plot(timeline["time"], timeline["message"], color="green")
        ax.tick_params(axis="x", rotation=90)
        st.pyplot(fig)

        st.title("Conversation Rhythm")
        col1, col2 = st.columns(2)
        with col1:
            st.subheader("Messages by Day")
            busy_day = helper.week_activity_map(selected_user, df)
            fig, ax = plt.subplots()
            ax.bar(busy_day.index, busy_day.values, color="#2E8B57")
            ax.tick_params(axis="x", rotation=45)
            st.pyplot(fig)
        with col2:
            st.subheader("Messages by Hour")
            busy_hour = helper.hour_activity_map(selected_user, df)
            fig, ax = plt.subplots()
            ax.bar(busy_hour.index, busy_hour.values, color="#E67E22")
            ax.set_xticks(range(0, 24, 3))
            ax.set_xlabel("Hour of day")
            st.pyplot(fig)

        st.title("Conversation Insights")
        insights = helper.conversation_insights(selected_user, df)
        insight1, insight2, insight3 = st.columns(3)
        insight1.metric("Active Days", insights["active_days"])
        insight2.metric("Busiest Day", insights["busiest_messages"], str(insights["busiest_date"]) if insights["busiest_date"] else None)
        insight3.metric("Average Words / Message", insights["average_words"])

        if selected_user == "Overall":
            st.subheader("Participation by Person")
            counts, _ = helper.most_busy_users(df)
            if not counts.empty:
                fig, ax = plt.subplots()
                ax.barh(counts.index[::-1], counts.values[::-1], color="#6C5CE7")
                ax.set_xlabel("Messages")
                st.pyplot(fig)

        st.title("Word Cloud")
        wordcloud = helper.create_wordcloud(selected_user, df)
        if wordcloud is None:
            st.info("There are no text messages available for a word cloud.")
        else:
            fig, ax = plt.subplots(figsize=(10, 5))
            ax.imshow(wordcloud)
            ax.axis("off")
            st.pyplot(fig)

        st.title("Most Common Words")
        common_words = helper.most_common_words(selected_user, df)
        if common_words.empty:
            st.info("There are no text messages to analyse.")
        else:
            fig, ax = plt.subplots()
            ax.barh(common_words["word"][::-1], common_words["count"][::-1], color="#0984E3")
            ax.set_xlabel("Uses")
            st.pyplot(fig)

        emoji_df = helper.emoji_helper(selected_user, df)
        st.title("Emoji Analysis")
        if emoji_df.empty:
            st.info("No emoji shared.")
        else:
            col1, col2 = st.columns(2)
            with col1:
                st.dataframe(emoji_df, use_container_width=True)
            with col2:
                fig, ax = plt.subplots()
                top_emojis = emoji_df.head(5)
                ax.pie(top_emojis["count"], labels=top_emojis["emoji"], autopct="%0.2f%%")
                st.pyplot(fig)
