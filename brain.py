"""Bert's language ability (Gemini free tier) with a hard daily call budget."""
import os, time, pathlib, requests
from common import ROOT, now, env_int

MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")      # change if Google renames it
DAILY_BUDGET = env_int("BERT_DAILY_LLM_BUDGET", 240)        # stays inside typical free quotas
MIN_GAP = float(os.getenv("BERT_LLM_MIN_GAP", "5"))         # seconds between calls (free RPM limits)


class QuotaOut(Exception):
    pass


class Brain:
    def __init__(self, state):
        self.s = state
        self.last = 0.0
        self.persona = (ROOT / "persona.md").read_text()

    def _usage(self):
        today = now().date().isoformat()
        u = self.s.setdefault("llm", {"day": today, "calls": 0})
        if u["day"] != today:
            u.update(day=today, calls=0)
        return u

    def used_frac(self):
        return self._usage()["calls"] / max(1, DAILY_BUDGET)

    def exhausted(self):
        return self._usage()["calls"] >= DAILY_BUDGET

    def ask(self, prompt):
        u = self._usage()
        if u["calls"] >= DAILY_BUDGET:
            raise QuotaOut()
        wait = MIN_GAP - (time.time() - self.last)
        if wait > 0:
            time.sleep(wait)
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent"
        body = {"systemInstruction": {"parts": [{"text": self.persona}]},
                "contents": [{"parts": [{"text": prompt}]}]}
        for attempt in range(3):
            r = requests.post(url, headers={"x-goog-api-key": os.environ["GEMINI_API_KEY"]}, json=body, timeout=90)
            self.last = time.time()
            u["calls"] += 1
            if r.status_code in (429, 500, 503) and attempt < 2:
                time.sleep(30 * (attempt + 1))
                continue
            break
        if r.status_code == 429:
            raise QuotaOut()
        r.raise_for_status()
        try:
            return r.json()["candidates"][0]["content"]["parts"][0]["text"].strip()
        except (KeyError, IndexError):
            return ""
