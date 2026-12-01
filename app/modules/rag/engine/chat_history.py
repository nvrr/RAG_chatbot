
from typing import Optional


# Global conversation history
chat_history = []


def save_chat_history(
    question: str,
    answer: str,
    standalone_question: Optional[str] = None,
):
    user_message = {
        "role": "user",
        "content": question,
    }

    # Add standalone_question only when provided
    if standalone_question is not None:
        user_message["standalone_question"] = standalone_question

    assistant_message = {
        "role": "assistant",
        "content": answer,
    }

    chat_history.extend([
        user_message,
        assistant_message,
    ])


def get_recent_history(limit: int = 10):
    return chat_history[-limit:]
