"""Bert v4: a long-running autonomous session. He observes, feels, decides, acts, and rests,
until his session ends or his free daily brainpower runs out."""
import os, sys, time, subprocess
from common import (load_state, save_state, note, env_int)
from brain import Brain, QuotaOut
from platforms import Bluesky
from mind import Mind
from senses import Senses
from actions import Actions
from webpage import build_site

SESSION_MIN = env_int("BERT_SESSION_MINUTES", 330)
MAX_TICKS = env_int("BERT_MAX_TICKS", 0)          # 0 = unlimited (use a small number for test runs)
PAUSED = os.getenv("BERT_PAUSED") == "1"          # kill switch
HANDLE = os.getenv("BSKY_HANDLE", "")
DRY = os.getenv("BERT_DRY_RUN") == "1" or not HANDLE


def sync(s):
    """Commit and push progress so the public site updates while he's awake (inside GitHub Actions)."""
    if os.getenv("BERT_GIT_SYNC") != "1":
        return
    try:
        run = lambda *a: subprocess.run(a, check=True, capture_output=True)
        run("git", "config", "user.name", "Bert the Raccoon")
        run("git", "config", "user.email", "bert@users.noreply.github.com")
        run("git", "add", "-A")
        if subprocess.run(["git", "diff", "--cached", "--quiet"]).returncode:
            run("git", "commit", "-m", "Bert's progress")
            run("git", "pull", "--rebase", "--autostash")
            run("git", "push")
    except Exception as e:  # noqa
        print("sync failed:", e)


def build_world(state):
    brain = Brain(state) if not os.getenv("BERT_FAKE") else None
    bsky = Bluesky(HANDLE, os.getenv("BSKY_APP_PASSWORD", ""), DRY)
    return brain, bsky


def main(world=None):
    s = load_state()
    if PAUSED:
        print("Bert is paused (BERT_PAUSED=1).")
        return
    brain, bsky = world or build_world(s)
    mind = Mind()
    senses = Senses(s, mind, bsky, brain)
    acts = Actions(s, mind, brain, bsky, senses)
    deadline = time.time() + SESSION_MIN * 60
    last_sync, ticks, quota_hits = time.time(), 0, 0
    note(s, f"Bert wakes up feeling {mind.mood_word()} and {mind.energy_word()}")
    try:
        while time.time() < deadline and not (MAX_TICKS and ticks >= MAX_TICKS):
            ticks += 1
            if brain.exhausted():
                note(s, "free brainpower used up for today: going to sleep")
                break
            obs = senses.observe()
            mind.feel(obs)
            acts.housekeeping()
            choice, _ = mind.choose(obs, acts.feasible(obs), acts.target_products())
            result = None
            try:
                if choice != "idle":
                    result = acts.perform(choice)
                quota_hits = 0
            except QuotaOut:
                quota_hits += 1
                note(s, "brain is rate-limited, resting a while")
                if quota_hits >= 3:
                    break
                time.sleep(min(900, max(0, deadline - time.time())))
                continue
            mind.after(result)
            save_state(s)
            mind.save()
            if time.time() - last_sync > 1800:
                build_site(s, mind, acts)
                sync(s)
                last_sync = time.time()
            remaining = deadline - time.time()
            time.sleep(max(0, min(mind.heartbeat(choice), remaining)))
    finally:
        note(s, f"Bert goes to bed feeling {mind.mood_word()} ({ticks} ticks)")
        build_site(s, mind, acts)
        save_state(s)
        mind.save()
        sync(s)


if __name__ == "__main__":
    main()
