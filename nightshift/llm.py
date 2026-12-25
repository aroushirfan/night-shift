"""The only place that talks to the AI. Counts every call and stops at the limits."""
import json
import os
import time

from dotenv import load_dotenv

from .config import LLM_BASE_URL, LLM_MODEL, MAX_LLM_CALLS, MAX_LLM_TOKENS, ROOT


class OutOfBudget(RuntimeError):
    pass


class Brain:
    def __init__(self, client=None, max_calls=MAX_LLM_CALLS, max_tokens=MAX_LLM_TOKENS):
        if client is None:
            from openai import OpenAI
            load_dotenv(ROOT / ".env")
            client = OpenAI(api_key=os.environ["LLM_API_KEY"], timeout=40, max_retries=0,
                            base_url=os.environ.get("LLM_BASE_URL", LLM_BASE_URL))
        self.client = client
        self.model = os.environ.get("LLM_MODEL", LLM_MODEL)
        self.calls = self.tokens = 0
        self.tired = False       # True once the allowance is gone, so the rest of the night goes by the rules
        self.max_calls, self.max_tokens = max_calls, max_tokens

    def ask(self, messages, tools=None, wants_json=False):
        """Returns (message, info). Retries once if the service is busy or the AI's reply was broken."""
        extra = {"tools": tools} if tools else {}
        if wants_json:
            extra["response_format"] = {"type": "json_object"}
        for attempt in (0, 1):
            if self.calls >= self.max_calls or self.tokens >= self.max_tokens:
                self.tired = True
                raise OutOfBudget("the nightly AI limit was reached")
            self.calls += 1
            start = time.time()
            try:
                r = self.client.chat.completions.create(
                    model=self.model, messages=messages, temperature=0.2, max_tokens=900, **extra)
                break
            except Exception as e:
                code = getattr(e, "status_code", None)
                if attempt or code not in (400, 429):
                    raise
                if code == 400:     # the AI wrote a broken tool call or broken JSON, so ask plainly
                    extra = {"response_format": {"type": "json_object"}}
                    continue
                self.calls -= 1     # it was refused, not answered
                wait = float(e.response.headers.get("retry-after", 15))
                if wait > 65:      # daily limit, no point in waiting
                    self.tired = True
                    raise OutOfBudget("the AI service's own limit was reached") from e
                time.sleep(wait + 1)
        used = r.usage.total_tokens if r.usage else 0
        self.tokens += used
        return r.choices[0].message, {"tokens": used, "ms": round((time.time() - start) * 1000)}


def read_json(text):
    text = text or ""
    try:
        out = json.loads(text[text.find("{"):text.rfind("}") + 1])   # skips any words around it
        return out if isinstance(out, dict) else {}
    except ValueError:
        return {}
