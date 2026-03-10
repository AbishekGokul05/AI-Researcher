# streamlit run app.py

import streamlit as st
from backend.utils import styles
from backend.workflow_manager import WorkflowManager

st.set_page_config(
    page_title="MART",
    page_icon=":robot_face:",
)

# Custom CSS for styling
st.markdown("""
    <style>
        .final-output-heading {
            font-size: 2em;
            font-weight: bold;
            color: #e8eded;
            margin-top: 20px;
            margin-bottom: 8px;
        }
        .source-selector {
            margin-bottom: 10px;
        }
    </style>
""", unsafe_allow_html=True)

# Available research sources
AVAILABLE_SOURCES = {
    "🌐 Web Search": "web",
    "📰 News Articles": "news",
    "🎓 Academic Papers": "academic",
    "🏛️ Government & Patents": "gov",
    "💻 Technical Docs": "tech",
}

def main():
    st.title("Multi Agents Research Team 🤖")

    # Source selection in sidebar
    with st.sidebar:
        st.header("⚙️ Research Settings")

        st.subheader("📚 Select Sources")
        selected_display = st.multiselect(
            "Choose where to research from:",
            options=list(AVAILABLE_SOURCES.keys()),
            default=list(AVAILABLE_SOURCES.keys()),  # all selected by default
            help="Select one or more sources for your research."
        )

        # Convert display names to internal keys
        selected_sources = [AVAILABLE_SOURCES[s] for s in selected_display]

        # Show source descriptions
        st.caption("---")
        st.caption("**🌐 Web** — Google search results via Serper")
        st.caption("**📰 News** — Latest news articles via Serper")
        st.caption("**🎓 Academic** — Papers from Semantic Scholar & arXiv")
        st.caption("**🏛️ Gov & Patents** — Public datasets and US patents")
        st.caption("**💻 Tech Docs** — GitHub, StackOverflow, MS Docs")

    # User input
    user_query = st.chat_input(placeholder="Research about something...")

    markdown_css = styles()

    if user_query:
        if not selected_sources:
            # Default to basic web search if nothing is selected
            selected_sources = ["web"]
            st.info("ℹ️ No sources selected. Defaulting to Web Search.")

        st.markdown(f"""
        <div class="chat-box">
            <span class="icon">👩‍🎨</span>
            <span class="user-role">User: </span>
            {user_query}
        </div>""", unsafe_allow_html=True)

        workflow = WorkflowManager(user_query=user_query, sources=selected_sources)
        final_output, iterations = workflow.process_workflow()

        # Display Final Output
        st.markdown(
            """
            <div class="final-output-heading">Final Research Output:</div>
            <hr>
            """, unsafe_allow_html=True
        )

        st.markdown(
            f"""
            {final_output}
            """,
            unsafe_allow_html=True
        )

if __name__ == "__main__":
    main()
