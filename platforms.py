"""Bluesky (main home) and optional Mastodon."""
import os, time, requests
from common import iso, now

UA = {"User-Agent": "BertTheRaccoon/3.0 (open-source AI character)"}
PUBLIC = "https://public.api.bsky.app/xrpc/"
PDS = "https://bsky.social/xrpc/"


class Bluesky:
    def __init__(self, handle, password, dry):
        self.handle, self.password, self.dry = handle, password, dry
        self.sess, self.at = None, 0.0

    def session(self):
        if not self.sess or time.time() - self.at > 2400:      # tokens expire; refresh often
            r = requests.post(PDS + "com.atproto.server.createSession",
                              json={"identifier": self.handle, "password": self.password}, timeout=30)
            r.raise_for_status()
            self.sess, self.at = r.json(), time.time()
        return self.sess

    def _auth(self):
        return {"Authorization": "Bearer " + self.session()["accessJwt"]}

    @property
    def did(self):
        return self.session()["did"]

    def create(self, text, reply=None):
        if self.dry:
            return {"uri": ""}
        rec = {"$type": "app.bsky.feed.post", "text": text, "createdAt": now().isoformat().replace("+00:00", "Z")}
        if reply:
            rec["reply"] = reply
        r = requests.post(PDS + "com.atproto.repo.createRecord", headers=self._auth(),
                          json={"repo": self.did, "collection": "app.bsky.feed.post", "record": rec}, timeout=30)
        r.raise_for_status()
        return r.json()

    def profile(self):
        r = requests.get(PUBLIC + "app.bsky.actor.getProfile", params={"actor": self.handle}, headers=UA, timeout=30)
        r.raise_for_status()
        return r.json()

    def posts(self, uris):
        r = requests.get(PUBLIC + "app.bsky.feed.getPosts", params={"uris": uris}, headers=UA, timeout=30)
        r.raise_for_status()
        return r.json().get("posts", [])

    def notifications(self):
        r = requests.get(PDS + "app.bsky.notification.listNotifications", headers=self._auth(),
                         params={"limit": 30}, timeout=30)
        r.raise_for_status()
        return r.json().get("notifications", [])


def mastodon_post(text, dry):
    base, tok = os.getenv("MASTODON_BASE"), os.getenv("MASTODON_TOKEN")
    if base and tok and not dry:
        requests.post(base.rstrip("/") + "/api/v1/statuses", headers={"Authorization": "Bearer " + tok},
                      data={"status": text[:480]}, timeout=30).raise_for_status()
