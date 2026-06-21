from __future__ import annotations

import os
from typing import Any


class OptionalLangChainClient:
    """Tiny async wrapper around LangChain chat models.

    The app runs without this client. Set SAVIOUR_LLM_PROVIDER=groq or gemini
    and the matching API key to enable generated follow-ups and rewrites.
    """

    def __init__(self, provider: str | None = None, model: str | None = None) -> None:
        self.provider = (provider or os.getenv("SAVIOUR_LLM_PROVIDER", "")).lower()
        self.model = model or os.getenv("SAVIOUR_LLM_MODEL", "")
        self.chat_model = self._build_chat_model()

    @property
    def enabled(self) -> bool:
        return self.chat_model is not None

    async def complete(self, system_prompt: str, user_prompt: str) -> str:
        if self.chat_model is None:
            return ""
        response = await self.chat_model.ainvoke(
            [
                ("system", system_prompt),
                ("human", user_prompt),
            ]
        )
        content = getattr(response, "content", "")
        return content if isinstance(content, str) else str(content)

    def _build_chat_model(self) -> Any | None:
        if self.provider == "groq" and os.getenv("GROQ_API_KEY"):
            try:
                from langchain_groq import ChatGroq

                return ChatGroq(model=self.model or "llama3-70b-8192", temperature=0.35)
            except ImportError:
                return None
        if self.provider in {"gemini", "google"} and (os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")):
            try:
                from langchain_google_genai import ChatGoogleGenerativeAI

                return ChatGoogleGenerativeAI(model=self.model or "gemini-1.5-flash", temperature=0.35)
            except ImportError:
                return None
        return None
