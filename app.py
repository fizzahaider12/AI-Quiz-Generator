import json
import os
import streamlit as st
from dotenv import load_dotenv
from groq import Groq

load_dotenv()

MODEL_ID = "openai/gpt-oss-120b"

st.set_page_config(page_title="AI Quiz Generator", page_icon="🧠", layout="centered")
st.title("🧠 AI Quiz Generator")
st.caption(f"Powered by Groq API (`{MODEL_ID}`)")

# Get API key from environment or user input
api_key = os.getenv("GROQ_API_KEY") or st.text_input(
    "Enter your Groq API Key", type="password", help="Get a free API key from console.groq.com"
)

col1, col2 = st.columns(2)
with col1:
    topic = st.text_input("Quiz Topic", placeholder="e.g., Python Basics, World History, Solar System")
    num_questions = st.slider("Number of Questions", min_value=3, max_value=10, value=5)
with col2:
    difficulty = st.selectbox("Difficulty Level", ["Easy", "Medium", "Hard"])
    reasoning_effort = st.selectbox(
        "Reasoning Effort",
        ["low", "medium", "high"],
        index=0,
        help="Controls how deeply openai/gpt-oss-120b reasons before generating questions.",
    )


def generate_quiz(
    client: Groq, quiz_topic: str, count: int, level: str, effort: str
) -> list[dict]:
    prompt = f"""
Create a {count}-question multiple-choice quiz on the topic "{quiz_topic}" at "{level}" difficulty.
Return ONLY valid JSON matching this exact structure:
{{
  "questions": [
    {{
      "question": "Question text",
      "options": ["Option A", "Option B", "Option C", "Option D"],
      "answer": "Exact string matching one of the options",
      "explanation": "Brief 1-2 sentence explanation of why this answer is correct"
    }}
  ]
}}
"""
    response = client.chat.completions.create(
        model=MODEL_ID,
        temperature=0.6,
        reasoning_effort=effort,
        response_format={"type": "json_object"},
        messages=[
            {
                "role": "system",
                "content": "You are a precise quiz generator that always outputs valid JSON.",
            },
            {"role": "user", "content": prompt},
        ],
    )
    raw_content = response.choices[0].message.content or "{}"
    data = json.loads(raw_content)
    questions = data.get("questions", [])
    if not isinstance(questions, list) or not questions:
        raise ValueError("Model returned an empty or malformed quiz.")
    return questions


if "quiz" not in st.session_state:
    st.session_state.quiz = None
if "submitted" not in st.session_state:
    st.session_state.submitted = False

if st.button("Generate Quiz", type="primary", use_container_width=True):
    if not api_key:
        st.error("Please provide a Groq API key first.")
    elif not topic.strip():
        st.error("Please enter a quiz topic.")
    else:
        with st.spinner("Generating your quiz..."):
            try:
                groq_client = Groq(api_key=api_key)
                st.session_state.quiz = generate_quiz(
                    groq_client, topic.strip(), num_questions, difficulty, reasoning_effort
                )
                st.session_state.submitted = False
            except Exception as exc:
                st.error(f"Failed to generate quiz: {exc}")

if st.session_state.quiz:
    st.divider()
    user_answers = {}

    for idx, item in enumerate(st.session_state.quiz):
        q_text = item.get("question", f"Question {idx + 1}")
        options = item.get("options", [])
        st.subheader(f"Q{idx + 1}. {q_text}")
        user_answers[idx] = st.radio(
            "Choose an option:",
            options,
            key=f"q_{idx}",
            index=None,
        )

    if st.button("Submit Quiz", use_container_width=True):
        st.session_state.submitted = True

    if st.session_state.submitted:
        score = 0
        total = len(st.session_state.quiz)
        st.divider()
        st.header("Results")

        for idx, item in enumerate(st.session_state.quiz):
            correct = item.get("answer")
            chosen = user_answers.get(idx)
            explanation = item.get("explanation", "")

            if chosen == correct:
                score += 1
                st.success(f"Q{idx + 1}: Correct! ({correct})")
            else:
                st.error(
                    f"Q{idx + 1}: Your answer: {chosen or 'No answer'} | Correct answer: {correct}"
                )

            if explanation:
                st.write(f"**Explanation:** {explanation}")

        st.metric("Final Score", f"{score} / {total}")
