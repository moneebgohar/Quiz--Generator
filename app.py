import json
import os
import streamlit as st
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

MODEL_NAME = "openai/gpt-oss-20b"

st.set_page_config(page_title="AI Quiz Generator", page_icon="🧠", layout="centered")
st.title("🧠 AI Quiz Generator")
st.caption(f"Powered by Groq & `{MODEL_NAME}`")

api_key = os.getenv("GROQ_API_KEY") or st.text_input(
    "Groq API Key",
    type="password",
    placeholder="gsk_...",
    help="Get a free API key at console.groq.com",
)

with st.form("quiz_form"):
    topic = st.text_input("Topic", placeholder="e.g., Python decorators, Solar System, World War II")
    col1, col2 = st.columns(2)
    with col1:
        difficulty = st.selectbox("Difficulty", ["Easy", "Medium", "Hard"])
    with col2:
        num_questions = st.slider("Number of questions", min_value=3, max_value=10, value=5)
    submitted = st.form_submit_button("Generate Quiz", type="primary")


def generate_quiz(key: str, quiz_topic: str, level: str, count: int) -> list[dict]:
    client = OpenAI(
        api_key=key,
        base_url="https://api.groq.com/openai/v1",
    )

    prompt = (
        f"Create {count} multiple-choice quiz questions on '{quiz_topic}' at '{level}' difficulty.\n"
        "Return ONLY valid JSON matching this exact schema:\n"
        '{"questions": [{"question": "...", "options": ["A) ...", "B) ...", "C) ...", "D) ..."], '
        '"answer": "A) ...", "explanation": "..."}]}'
    )

    response = client.chat.completions.create(
        model=MODEL_NAME,
        temperature=0.4,
        response_format={"type": "json_object"},
        messages=[
            {"role": "system", "content": "You are a concise, accurate quiz creator. Output valid JSON only."},
            {"role": "user", "content": prompt},
        ],
    )

    content = response.choices[0].message.content or "{}"
    data = json.loads(content)
    questions = data.get("questions", [])
    if not isinstance(questions, list) or not questions:
        raise ValueError("Model returned no questions.")
    return questions


if submitted:
    if not api_key:
        st.error("Please enter your GROQ_API_KEY in a `.env` file or the input field above.")
    elif not topic.strip():
        st.warning("Please enter a quiz topic.")
    else:
        try:
            with st.spinner("Generating your quiz..."):
                st.session_state["quiz_questions"] = generate_quiz(
                    api_key.strip(), topic.strip(), difficulty, num_questions
                )
                st.session_state["submitted_answers"] = {}
        except Exception as exc:
            st.error(f"Could not generate quiz: {exc}")

questions = st.session_state.get("quiz_questions", [])
if questions:
    st.divider()
    user_picks = st.session_state.setdefault("submitted_answers", {})

    for idx, item in enumerate(questions):
        q_text = item.get("question", f"Question {idx + 1}")
        options = item.get("options", [])
        correct = item.get("answer", "")
        explanation = item.get("explanation", "")

        st.subheader(f"Q{idx + 1}. {q_text}")
        choice = st.radio(
            "Choose an option:",
            options,
            key=f"q_{idx}",
            index=None,
        )
        if choice is not None:
            user_picks[idx] = choice

        if idx in user_picks:
            picked = user_picks[idx]
            if picked == correct or picked[:1] == correct[:1]:
                st.success("Correct!")
            else:
                st.error(f"Not quite. Correct answer: {correct}")
            if explanation:
                st.info(explanation)

    if len(user_picks) == len(questions):
        score = sum(
            1
            for i, q in enumerate(questions)
            if user_picks.get(i) == q.get("answer")
            or (user_picks.get(i, "")[:1] and user_picks.get(i, "")[:1] == q.get("answer", "")[:1])
        )
        st.divider()
        st.metric("Final Score", f"{score} / {len(questions)}")
