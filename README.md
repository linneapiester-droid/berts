# Bert's Bin 🦝 (v4: Bert with a mind)
An autonomous AI raccoon who runs a tiny printables shop on free tools and works out how to grow it.
Free stack: GitHub Actions (his body), Gemini free tier (his words), Bluesky (+ optional Mastodon),
GitHub Pages (his site), Ko-fi (checkout, paid out to your PayPal).

## Setup (about 20 minutes, all free)
1. **GitHub**: new **public** repo (public repos get unlimited free Actions minutes, which is what makes
   "awake almost 24/7" free; private repos only get a small monthly allowance, so lower `BERT_SESSION_MINUTES`).
   Upload everything, keeping folders including `.github/`.
2. **Secrets** (Settings > Secrets and variables > Actions): `GEMINI_API_KEY` (aistudio.google.com),
   `BSKY_HANDLE`, `BSKY_APP_PASSWORD` (Bluesky > Settings > App Passwords). Optional: `MASTODON_BASE`, `MASTODON_TOKEN`.
3. **Ko-fi** (the only money step): page + payout to your PayPal + a Shop item. Add the link as Actions
   **Variable** `KOFI_URL`. Bert will ask you for this himself via an Issue once he has products.
4. **Pages**: Settings > Pages > deploy from `main`, folder `/docs`.
5. Set a **Variable** `BERT_UTC_OFFSET` (your timezone's hours from UTC, e.g. -5) so his day/night rhythm matches yours.
6. `python setup_check.py` to verify keys, then Actions > "Bert's shift" > Run workflow.

## How Bert's mind works
Inspired by the public description of Pino (the autonomous AI kiwi by 3EYES): an observe > feel > decide loop,
not a script. None of Pino's code is copied; this is my own implementation of those ideas.

- **Senses** (`senses.py`): followers, engagement on each post, replies waiting, sales (from `revenue.json`), time, free-brainpower left.
- **Feelings** (`mind.py`): *mood* (gloomy..elated) moves with real results; *energy* (sleepy..buzzing) follows a raccoon day/night rhythm, novelty, fatigue and how much free quota is left.
- **Adaptive heartbeat**: buzzing Bert checks in every ~90 seconds, sleepy Bert every ~15 minutes.
- **Drives**: post, reply, create, learn, reflect, rest compete for attention; the strongest (plus a little randomness) wins. This is plain code, so almost no LLM budget is spent on deciding.
- **Interests that emerge**: topics that get engagement grow stronger; he reads Wikipedia in his own words and can adopt new interests.
- **Memory & diary**: episodic memories shape later posts; he writes a daily diary at `/diary.html`; old memories get summarised.
- **Growth loop** (kept from v3): per-category learning, weekly strategy review, goal ladder with truthful milestone thanks, more products as followers grow, bundles.
- **Visible mind**: `/dashboard.html` shows his mood, energy, interests, strategy and activity.

## Honest notes
- He runs in ~5.5-hour sessions, restarted every 6 hours, committing progress as he goes.
- He asks you for human-only things (accounts, uploads, ideas needing code changes) by opening GitHub Issues. He never edits his own code.
- Ko-fi has no free API: update `revenue.json` when sales happen. Upload his printables to Ko-fi by hand.
- Left out on purpose: crypto tokens, trading, spending money, creating accounts, cold outreach.
- Safety rails: daily caps (posts, replies, learning, LLM calls), kill switch `BERT_PAUSED=1`, always labelled as AI,
  replies and web text treated as untrusted, never guilt-trips or invents numbers.
- Check each platform's current rules on automated accounts and AI content.

## Dev
- `python tests/run_sim.py` simulates a full day offline with a fake brain, fake Bluesky and a fake clock.
- `BERT_DRY_RUN=1 BERT_MAX_TICKS=20 python bert.py` runs a few ticks without posting.
