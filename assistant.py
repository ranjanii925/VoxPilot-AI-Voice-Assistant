import ollama
import json


def detect_intent(user_command):

    response = ollama.chat(
        model="llama3.2",
        format="json",
        messages=[
            {
                "role": "system",
                "content": """
                You are an AI command understanding assistant.

                Identify the user's intent.

                Available intents:
                1. set_reminder
                2. web_search
                3. summarize_text
                4. general_question
                5. unknown

                Return only valid JSON with these fields:

                {
                    "intent": "",
                    "task": null,
                    "time": null,
                    "query": null,
                    "text": null
                }

                Rules:
                - For reminders, extract task and time.
                - For web search, extract the search query.
                - For summarization, extract the text.
                - For general questions, use general_question.
                - Never invent missing information.
                """
            },
            {
                "role": "user",
                "content": user_command
            }
        ]
    )

    result = response["message"]["content"]

    return json.loads(result)
def summarize_text(text):

    response = ollama.chat(
        model="llama3.2",
        messages=[
            {
                "role": "system",
                "content": """
                You are a text summarization assistant.

                Summarize the given text in simple English.
                Keep the important points.
                Avoid unnecessary details.
                """
            },
            {
                "role": "user",
                "content": text
            }
        ]
    )

    return response["message"]["content"]
def answer_question(question):

    response = ollama.chat(
        model="llama3.2",
        messages=[
            {
                "role": "system",
                "content": "You are a helpful AI assistant. Answer questions clearly using simple English."
            },
            {
                "role": "user",
                "content": question
            }
        ]
    )

    return response["message"]["content"]
