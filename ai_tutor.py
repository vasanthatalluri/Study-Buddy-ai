import os
from dotenv import load_dotenv
from google import genai
import json
import time
from google.genai import types
from google.genai.errors import ServerError

load_dotenv()
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
MODEL_ID = "gemini-3.5-flash-lite"

def ask_tutor(question, context):
    prompt = f"""
    You are a helpful BCA college tutor. Answer the student's question strictly using the provided study notes.
    Always cite the page numbers (e.g., [Page 3]) where you found the information.
    If the answer is not in the notes, say "I couldn't find that in your uploaded notes."

    STUDY NOTES:
    {context}

    STUDENT QUESTION:
    {question}
    """
    response = client.models.generate_content(
        model=MODEL_ID,
        contents=prompt,
    )
    return response.text

def generate_quiz(context):
    prompt = f"""
    Based on the following study notes, create 5 multiple-choice questions (MCQs) to help a student prepare for exams.
    Return ONLY a valid JSON list of objects with keys: "question", "options" (list of 4 strings), "answer" (exact matching string from options), and "explanation".

    STUDY NOTES:
    {context}
    """
    for attempt in range(3):
        try:
            response = client.models.generate_content(
                model=MODEL_ID,
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json"
                ),
            )
            raw_text = response.text.strip().removeprefix("```json").removesuffix("```").strip()
            data = json.loads(raw_text)
            if isinstance(data, dict):
                for val in data.values():
                    if isinstance(val, list):
                        return val
            return data
        except ServerError:
            if attempt < 2:
                time.sleep(2 * (attempt + 1))
            else:
                raise