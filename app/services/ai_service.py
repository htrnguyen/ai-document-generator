import os
import random
import re
import time
from typing import List, Tuple
from groq import Groq, RateLimitError

from app.services.prompt_service import PromptService

DEFAULT_MODEL = "openai/gpt-oss-20b"


class AIService:
    def __init__(self, api_key: str, model: str = None):
        self.api_key = api_key
        self.model = model or os.getenv("GROQ_MODEL", DEFAULT_MODEL)
        self.client = Groq(api_key=api_key, max_retries=0)

    @staticmethod
    def list_models(api_key: str) -> List[str]:
        preferred = os.getenv("GROQ_MODEL", DEFAULT_MODEL)
        models = Groq(api_key=api_key, max_retries=0).models.list().data
        text_models = [
            model.id
            for model in models
            if model.active and (model.context_window or 0) >= 8192
        ]
        return sorted(text_models, key=lambda model: (model != preferred, model))

    def generate_single_document_content(self) -> Tuple[str, str, str]:
        """Returns (full_topic, base_filename, markdown_content)"""
        prompt = PromptService.construct_single_prompt()
        system_role = PromptService.get_system_role()

        for attempt in range(2):
            try:
                response = self.client.chat.completions.create(
                    model=self.model,
                    messages=[
                        {"role": "system", "content": system_role},
                        {"role": "user", "content": prompt},
                    ],
                    temperature=0.6,
                    max_completion_tokens=int(os.getenv("DOCUMENT_MAX_TOKENS", "1200")),
                )
                break
            except RateLimitError as exc:
                if attempt == 1:
                    raise
                try:
                    retry_after = float(exc.response.headers.get("retry-after", "5"))
                except ValueError:
                    retry_after = 5
                time.sleep(retry_after + random.uniform(0.2, 0.8))
        content = response.choices[0].message.content.strip()
        if not content:
            raise RuntimeError("Groq returned empty document content")

        full_topic = next(
            (
                line[2:].strip(" *_`")
                for line in content.splitlines()
                if line.startswith("# ")
            ),
            "Useful Reference",
        )
        cleaned_short_topic = re.sub(r'[\\/:*?"<>|]', "", full_topic).strip()

        base_filename = (
            f"[Reference][AI][{cleaned_short_topic[:70]}][{random.randint(1000,9999)}]"
        )

        return full_topic, base_filename, content
