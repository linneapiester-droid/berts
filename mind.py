"""Bert's inner life, inspired by the public description of Pino's 'observe -> feel -> decide' design:
two feelings (mood, energy), an adaptive heartbeat, drives that compete for attention,
interests that emerge from what works, and memories that colour later behaviour.
All of this is plain deterministic code; the LLM is only used to write words."""
import os, math, random
from common import ROOT, read_json, clamp, now, iso, hours_since, env_int
import json

MIND_FILE = ROOT / "mind.json"
SEED_INTERESTS = ["organizing", "night shifts", "trash to treasure", "habit tracking", "cozy productivity"]
UTC_OFFSET = float(os.getenv("BERT_UTC_OFFSET", "0"))
MIN_INT = env_int("BERT_MIN_INTERVAL", 90)       # excited heartbeat (seconds)
MAX_INT = env_int("BERT_MAX_INTERVAL", 900)      # bored heartbeat (seconds)


class Mind:
    def __init__(self):
        d = read_json(MIND_FILE, {})
        self.mood = d.get("mood", 0.2)                 # -1 gloomy .. +1 elated
        self.energy = d.get("energy", 0.6)             # 0 sleepy .. 1 buzzing
        self.last = d.get("last", {})                  # action -> iso time
        self.recent = d.get("recent", [])              # iso times of recent actions (fatigue)
        self.interests = d.get("interests") or {i: 1.0 for i in SEED_INTERESTS}
        self.memories = d.get("memories", [])
        self.diary = d.get("diary", [])

    def save(self):
        MIND_FILE.write_text(json.dumps({
            "mood": round(self.mood, 3), "energy": round(self.energy, 3), "last": self.last,
            "recent": self.recent[-40:], "interests": {k: round(v, 3) for k, v in self.interests.items()},
            "memories": self.memories[-200:], "diary": self.diary[-60:]}, indent=1))

    # ----- feelings -----
    def circadian(self):
        """Raccoon rhythm: most awake around 23:00 local, sleepiest around 11:00."""
        h = (now().hour + now().minute / 60 + UTC_OFFSET) % 24
        return 0.5 + 0.5 * math.cos(2 * math.pi * (h - 23) / 24)

    def fatigue(self):
        recent = [t for t in self.recent if hours_since(t) < 1]
        return min(1.0, len(recent) / 12)

    def feel(self, obs):
        impulse = (0.04 * min(obs["engagement_delta"], 10) + 0.12 * min(max(obs["followers_delta"], 0), 5)
                   + 0.4 * min(obs["sales_delta"], 2) - 0.08 * obs["failures"])
        if obs["hours_since_engagement"] > 24:
            impulse -= 0.03                              # a quiet day dampens spirits slightly
        self.mood = clamp(0.92 * self.mood + 0.08 * 0.15 + impulse, -1, 1)
        novelty = min(1.0, (obs["pending_replies"] + obs["engagement_delta"]
                            + 2 * max(obs["followers_delta"], 0)) / 6)
        target = 0.45 * self.circadian() + 0.3 * novelty + 0.25 * (1 - self.fatigue())
        if obs["quota_used"] > 0.8:                      # running low on free brainpower: get drowsy
            target *= 1 - 0.5 * (obs["quota_used"] - 0.8) / 0.2
        self.energy = clamp(0.7 * self.energy + 0.3 * target, 0.05, 1.0)

    def mood_word(self):
        m = self.mood
        return "elated" if m >= 0.6 else "happy" if m >= 0.25 else "okay" if m >= -0.1 else \
               "a bit low" if m >= -0.45 else "gloomy"

    def energy_word(self):
        e = self.energy
        return "buzzing" if e >= 0.75 else "alert" if e >= 0.5 else "calm" if e >= 0.3 else "sleepy"

    def heartbeat(self, choice):
        """Excited Bert checks in often; bored Bert slowly."""
        secs = MAX_INT - (MAX_INT - MIN_INT) * self.energy
        secs *= {"rest": 2.0, "idle": 1.4}.get(choice, 1.0)
        return secs * random.uniform(0.9, 1.1)

    # ----- drives -----
    def h(self, key, default):
        return hours_since(self.last.get(key), default)

    def mark(self, key):
        self.last[key] = iso()
        if key not in ("rest",):
            self.recent.append(iso())

    def drives(self, obs, feasible, target_products=1):
        e, m = self.energy, self.mood
        d = {
            "post": min(2.0, self.h("post", 24) / 4.0) * (0.6 + 0.8 * e),
            "reply": (0.8 + 0.25 * min(obs["pending_replies"], 6)) if obs["pending_replies"] else 0,
            "create": min(2.0, self.h("create", 168) / (168 / max(1, target_products))) * (0.5 + e) * (1 + 0.3 * max(0, m)),
            "learn": min(1.5, self.h("learn", 12) / 6) * (1.3 - e),
            "reflect": min(2.0, self.h("reflect", 48) / 24) + (1.0 if obs["big_event"] else 0),
            "rest": max(0.0, 0.45 - e) * 3 + 0.8 * self.fatigue(),
        }
        return {k: (v if feasible.get(k) else 0.0) for k, v in d.items()}

    def choose(self, obs, feasible, target_products=1):
        d = self.drives(obs, feasible, target_products)
        live = {k: v for k, v in d.items() if v > 0.35}
        if not live:
            return "idle", d
        w = [math.exp(v / 0.6) for v in live.values()]
        return random.choices(list(live), w)[0], d

    def after(self, result):
        if result:
            self.mood = clamp(self.mood + 0.05 * result.get("valence", 0), -1, 1)
        if result and result.get("kind") == "rest":
            self.energy = clamp(self.energy + 0.15, 0, 1)
            self.recent = self.recent[len(self.recent) // 2:]

    # ----- interests -----
    def pick_interest(self):
        names = list(self.interests)
        return random.choices(names, [self.interests[n] for n in names])[0]

    def reinforce(self, name, amount):
        if name in self.interests:
            self.interests[name] = clamp(self.interests[name] + 0.1 * amount, 0.2, 5.0)

    def add_interest(self, name):
        name = name.strip().lower()[:30]
        if not name or name == "none" or name in self.interests:
            return
        self.interests[name] = 1.0
        if len(self.interests) > 12:
            del self.interests[min(self.interests, key=self.interests.get)]

    def decay_interests(self):
        for k in self.interests:
            self.interests[k] = max(0.2, self.interests[k] * 0.97)

    # ----- memory -----
    def remember(self, kind, text, valence=0.0, importance=0.5):
        self.memories.append({"t": iso(), "kind": kind, "text": text[:200],
                              "valence": valence, "importance": importance})

    def recall(self, k=4):
        def score(m):
            return m["importance"] + 0.5 ** (hours_since(m["t"]) / 72) + random.random() * 0.2
        return [m["text"] for m in sorted(self.memories, key=score, reverse=True)[:k]]

    def compact(self, summarize):
        if len(self.memories) > 150:
            old, self.memories = self.memories[:75], self.memories[75:]
            text = summarize("\n".join(m["text"] for m in old))
            if text:
                self.memories.insert(0, {"t": old[-1]["t"], "kind": "summary", "text": text[:300],
                                         "valence": 0, "importance": 0.8})

    def context(self):
        top = sorted(self.interests, key=self.interests.get, reverse=True)[:4]
        mem = "\n".join("- " + t for t in self.recall())
        return (f"[Inner state] You feel {self.mood_word()} and {self.energy_word()}. "
                f"Let that colour your voice lightly; never claim real suffering and never guilt anyone.\n"
                f"Your current interests: {', '.join(top)}.\n"
                + (f"Things you remember:\n{mem}\n" if mem else ""))
