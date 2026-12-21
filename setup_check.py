"""Run once after adding your secrets: tells you exactly what works and what's missing.
Usage: GEMINI_API_KEY=... BSKY_HANDLE=... BSKY_APP_PASSWORD=... python setup_check.py"""
import os, requests

def check(name, fn):
    try:
        ok, msg = fn()
    except Exception as e:
        ok, msg = False, f"{type(e).__name__}: {str(e)[:100]}"
    print(("✅ " if ok else "❌ ") + name + (": " + msg if msg else ""))

def gemini():
    if not os.getenv("GEMINI_API_KEY"): return False, "missing GEMINI_API_KEY (free at aistudio.google.com)"
    m = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
    r = requests.post(f"https://generativelanguage.googleapis.com/v1beta/models/{m}:generateContent",
        headers={"x-goog-api-key": os.environ["GEMINI_API_KEY"]},
        json={"contents": [{"parts": [{"text": "say ok"}]}]}, timeout=30)
    return r.status_code == 200, "" if r.status_code == 200 else f"HTTP {r.status_code} (check key / GEMINI_MODEL name)"

def bluesky():
    h, pw = os.getenv("BSKY_HANDLE"), os.getenv("BSKY_APP_PASSWORD")
    if not (h and pw): return False, "missing BSKY_HANDLE / BSKY_APP_PASSWORD (use an App Password, not your real one)"
    r = requests.post("https://bsky.social/xrpc/com.atproto.server.createSession",
                      json={"identifier": h, "password": pw}, timeout=30)
    return r.status_code == 200, "" if r.status_code == 200 else f"login failed (HTTP {r.status_code})"

def mastodon():
    b, t = os.getenv("MASTODON_BASE"), os.getenv("MASTODON_TOKEN")
    if not (b and t): return None, "optional, not set"
    r = requests.get(b.rstrip("/") + "/api/v1/accounts/verify_credentials", headers={"Authorization": "Bearer " + t}, timeout=30)
    return r.status_code == 200, "" if r.status_code == 200 else f"HTTP {r.status_code}"

def kofi():
    u = os.getenv("KOFI_URL")
    if not u: return None, "not set yet (Bert will ask you for it once he has products)"
    r = requests.get(u, timeout=30)
    return r.status_code == 200, "" if r.status_code == 200 else f"HTTP {r.status_code}"

for n, f in [("Gemini (brain)", gemini), ("Bluesky (posting)", bluesky), ("Mastodon", mastodon), ("Ko-fi link", kofi)]:
    try:
        ok, msg = f()
    except Exception as e:
        ok, msg = False, f"{type(e).__name__}: {str(e)[:100]}"
    print(("⏭️  " if ok is None else "✅ " if ok else "❌ ") + n + (": " + msg if msg else ""))
