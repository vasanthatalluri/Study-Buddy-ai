import os
import tempfile
import streamlit as st
from pdf_engine import index_pdf, query_pdf
from ai_tutor import ask_tutor, generate_quiz

# 1. Page configuration
st.set_page_config(page_title="NoteMind AI", page_icon="📚", layout="wide")
st.title("📚 Study Buddy — Smart Study Companion")
st.caption("Upload your PDF notes to ask questions with page citations or generate practice quizzes.")

# 2. Initialize session state variables so chat & quiz data stay saved across clicks
if "messages" not in st.session_state:
    st.session_state.messages = []
if "pdf_indexed" not in st.session_state:
    st.session_state.pdf_indexed = False
if "quiz_data" not in st.session_state:
    st.session_state.quiz_data = None

# 3. Sidebar: PDF Upload & Indexing
with st.sidebar:
    st.header("1. Upload Study Material")
    uploaded_file = st.file_uploader("Choose a PDF file", type=["pdf"])

    if uploaded_file is not None:
        if st.button("Process & Index PDF", type="primary", use_container_width=True):
            with st.spinner("Reading PDF and building knowledge base..."):
                # Save uploaded file temporarily so PyMuPDF can read it
                with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp_file:
                    tmp_file.write(uploaded_file.read())
                    temp_path = tmp_file.name

                try:
                    num_chunks = index_pdf(temp_path)
                    st.session_state.pdf_indexed = True
                    st.session_state.messages = []  # Clear old chat for new PDF
                    st.session_state.quiz_data = None
                    st.success(f"Indexed {num_chunks} sections successfully!")
                finally:
                    os.remove(temp_path)

    st.divider()
    if st.button("Clear Chat History", use_container_width=True):
        st.session_state.messages = []
        st.rerun()

# 4. Main Area: Two Tabs (Q&A Tutor + Quiz Generator)
if not st.session_state.pdf_indexed:
    st.info("👈 Upload a PDF in the sidebar and click **Process & Index PDF** to get started.")
else:
    tab1, tab2 = st.tabs(["💬 Ask Your Notes", "📝 Practice Quiz"])

    # --- TAB 1: Q&A TUTOR ---
    with tab1:
        # Display past chat messages
        for msg in st.session_state.messages:
            with st.chat_message(msg["role"]):
                st.markdown(msg["content"])

        # Chat input box at the bottom
        if prompt := st.chat_input("Ask a question from your notes..."):
            st.session_state.messages.append({"role": "user", "content": prompt})
            with st.chat_message("user"):
                st.markdown(prompt)

            with st.chat_message("assistant"):
                with st.spinner("Searching notes and thinking..."):
                    relevant_chunks = query_pdf(prompt, top_k=4)
                    answer = ask_tutor(prompt, relevant_chunks)
                    st.markdown(answer)
                    st.session_state.messages.append({"role": "assistant", "content": answer})

    # --- TAB 2: PRACTICE QUIZ ---
    with tab2:
        st.subheader("Test Your Knowledge")
        topic = st.text_input("Optional: Focus on a specific topic (leave blank for general quiz)")

        if st.button("Generate 5 MCQs", type="primary"):
            with st.spinner("Creating quiz from your notes..."):
                search_query = topic if topic.strip() else "key concepts definitions and important topics"
                context_chunks = query_pdf(search_query, top_k=6)
                st.session_state.quiz_data = generate_quiz(context_chunks)

        # Render generated MCQs
        if st.session_state.quiz_data:
            for idx, q in enumerate(st.session_state.quiz_data, start=1):
                st.markdown(f"**Q{idx}. {q['question']}**")
                choice = st.radio(
                    f"Select an answer for Q{idx}:",
                    q["options"],
                    key=f"quiz_q_{idx}",
                    index=None
                )
                if choice:
                    if choice == q["answer"]:
                        st.success(f"Correct! {q.get('explanation', '')}")
                    else:
                        st.error(f"Incorrect. Correct answer: **{q['answer']}**. {q.get('explanation', '')}")
                st.divider()