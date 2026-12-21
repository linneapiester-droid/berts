"""Bert's senses: what he can observe about his own little world."""
import time
from common import REVENUE, read_json, note, iso, hours_since, ladder

REFRESH_SECS = 480           # poll Bluesky at most every 8 minutes


def score_of(x):
    return (x.get("likeCount", 0) + 2 * x.get("repostCount", 0)
            + 3 * x.get("replyCount", 0) + 2 * x.get("quoteCount", 0))


class Senses:
    def __init__(self, state, mind, bsky, brain):
        self.s, self.mind, self.bsky, self.brain = state, mind, bsky, brain
        self.pending = []            # unanswered replies to Bert's posts (untrusted text!)
        self.last_refresh = 0.0

    def observe(self):
        s = self.s
        obs = {"followers": s["followers"], "followers_delta": 0, "engagement_delta": 0,
               "pending_replies": len(self.pending), "sales_delta": 0, "quota_used": self.brain.used_frac(),
               "failures": s.get("fail_pending", 0), "big_event": False,
               "hours_since_engagement": hours_since(s.get("last_engagement_t"), 48)}
        s["fail_pending"] = 0
        if time.time() - self.last_refresh >= REFRESH_SECS:
            self.last_refresh = time.time()
            try:
                self._refresh(obs)
            except Exception as e:  # noqa
                note(s, f"senses glitch: {type(e).__name__}: {str(e)[:100]}")
        sales = read_json(REVENUE, {}).get("sales", 0)
        obs["sales_delta"] = max(0, sales - s.get("sales_seen", sales))
        s["sales_seen"] = sales
        if obs["sales_delta"]:
            obs["big_event"] = True
            self.mind.remember("sale", "Someone bought one of my printables!", 1.0, 1.0)
        obs["pending_replies"] = len(self.pending)
        if obs["engagement_delta"] > 0 or obs["followers_delta"] > 0 or self.pending:
            s["last_engagement_t"] = iso()
        return obs

    def _refresh(self, obs):
        if self.bsky.dry:
            return
        s = self.s
        followers = self.bsky.profile().get("followersCount", s["followers"])
        obs["followers_delta"] = followers - s["followers"]
        s["followers"] = obs["followers"] = followers
        today = iso()[:10]
        if not s["history"] or s["history"][-1][0] != today:
            s["history"].append([today, followers])
        else:
            s["history"][-1][1] = followers
        posts = [p for p in s["posts_log"] if p.get("uri")][-25:]
        if posts:
            by = {x["uri"]: x for x in self.bsky.posts([p["uri"] for p in posts])}
            for p in posts:
                x = by.get(p["uri"])
                if not x:
                    continue
                new, old = score_of(x), p.get("score", 0)
                if new > old:
                    obs["engagement_delta"] += new - old
                    self.mind.reinforce(p.get("interest", ""), new - old)
                p["score"] = new
        me = self.bsky.did
        self.pending = [n for n in self.bsky.notifications()
                        if n.get("reason") == "reply" and n["uri"] not in s["seen"] and n["author"]["did"] != me]
        if s["followers"] >= s["goal_followers"]:        # milestone!
            s["pending_milestone"] = s["goal_followers"]
            s["goal_followers"] = ladder(s["followers"])
            obs["big_event"] = True
            self.mind.remember("milestone", f"Reached {s['pending_milestone']} followers!", 1.0, 1.0)
            note(s, f"MILESTONE {s['pending_milestone']} followers. Next goal {s['goal_followers']}")
