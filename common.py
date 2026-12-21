"""Shared helpers and state for Bert."""
import os, json, pathlib, datetime

ROOT = pathlib.Path(__file__).parent
DOCS = ROOT / "docs"
STATE_FILE = ROOT / "state.json"
REVENUE = ROOT / "revenue.json"          # YOU update this by hand (Ko-fi has no free API)
LADDER = [10, 25, 50, 100, 250, 500, 1000, 2500, 5000, 10000, 25000, 50000, 100000]


def env_int(name, default):
    try:
        return int(os.getenv(name, default))
    except ValueError:
        return default


def now():
    return datetime.datetime.now(datetime.timezone.utc)


def iso():
    return now().isoformat()


def hours_since(t, default=999.0):
    if not t:
        return default
    return (now() - datetime.datetime.fromisoformat(t)).total_seconds() / 3600


def clamp(x, lo, hi):
    return max(lo, min(hi, x))


def week_id():
    return now().strftime("%G-W%V")


def read_json(path, default):
    try:
        return json.loads(pathlib.Path(path).read_text())
    except Exception:
        return default


def ladder(cur):
    for t in LADDER:
        if cur < t:
            return t
    return int(cur * 2)


def load_state():
    s = read_json(STATE_FILE, {})
    today = now().date().isoformat()
    if s.get("day") != today:
        s["day"], s["posts"], s["replies"], s["learns"] = today, 0, 0, 0
    for k, v in {"posts_log": [], "products": [], "log": [], "seen": [], "strategy": "", "followers": 0,
                 "history": [], "last_review_week": "", "products_week": "", "products_made_week": 0,
                 "pending_milestone": 0, "requested": [], "fail_pending": 0, "last_engagement_t": ""}.items():
        s.setdefault(k, v)
    s.setdefault("goal_followers", ladder(0))
    return s


def save_state(s):
    s["posts_log"] = s["posts_log"][-200:]
    s["log"] = s["log"][-150:]
    s["seen"] = s["seen"][-300:]
    s["history"] = s["history"][-120:]
    STATE_FILE.write_text(json.dumps(s, indent=2))


def note(s, msg):
    print(msg, flush=True)
    s["log"].append(f"{now().strftime('%Y-%m-%d %H:%M')} {msg}")
