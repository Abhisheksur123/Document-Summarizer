import os
from typing import Optional

from openai import OpenAI


class SummarizationError(Exception):
    pass


def summarize_text(
    text: str,
    *,
    api_key: Optional[str] = None,
    model: str = "gpt-3.5-turbo",
    max_chars: int = 6000,
) -> str:
    """Summarize text using OpenAI Chat Completions."""
    api_key = api_key or os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise SummarizationError("OPENAI_API_KEY is missing.")

    client = OpenAI(api_key=api_key)
    truncated = text[:max_chars]
    prompt = (
        "Summarize the following document in 5-10 sentences. "
        "Highlight key themes, important data points, and action items if present. "
        "Keep the tone neutral and concise.\n\n"
        f"{truncated}"
    )

    response = client.chat.completions.create(
        model=model,
        messages=[{"role": "user", "content": prompt}],
        temperature=0.3,
        max_tokens=400,
    )
    return response.choices[0].message.content.strip()

