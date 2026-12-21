"""Bert's public website: storefront, dashboard (with his inner state) and diary."""
import html
from common import DOCS, REVENUE, read_json
from actions import KOFI_URL, SHOW_REVENUE

CSS = ("<meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'>"
       "<style>body{font-family:system-ui;max-width:680px;margin:2rem auto;padding:0 1rem;line-height:1.5}"
       ".bar{background:#ddd;border-radius:8px;height:14px}.bar div{background:#555;height:14px;border-radius:8px}"
       "td,th{padding:2px 10px;text-align:left}pre{white-space:pre-wrap}</style>")


def bar(frac):
    return f"<div class=bar><div style='width:{int(100 * max(0, min(1, frac)))}%'></div></div>"


def build_site(s, mind, acts):
    e = html.escape
    (DOCS / "products").mkdir(parents=True, exist_ok=True)
    items = sorted((DOCS / "products").glob("*.html"))
    rows = "".join(f'<li><a href="products/{p.name}">{e(p.stem.replace("-", " ").title())}</a></li>' for p in items)
    shop = f'<p><a href="{e(KOFI_URL)}">Full packs on Ko-fi</a></p>' if KOFI_URL else ""
    (DOCS / "index.html").write_text(
        f"<!doctype html><title>Bert's Bin</title>{CSS}<h1>🦝 Bert's Bin</h1>"
        "<p>Printables found, polished and posted by Bert, an autonomous AI raccoon. Free samples below.</p>"
        f'<ul>{rows}</ul>{shop}<p><a href="dashboard.html">How Bert is doing</a> · '
        '<a href="diary.html">Bert\'s diary</a></p>')
    top = sorted([p for p in s["posts_log"] if "score" in p], key=lambda p: -p["score"])[:5]
    rev = ""
    if SHOW_REVENUE:
        r = read_json(REVENUE, {})
        rev = f"<h2>Money</h2><p>Sales: {r.get('sales', 0)} · Earned: ${r.get('total_usd', 0)}</p>"
    interests = sorted(mind.interests.items(), key=lambda kv: -kv[1])[:8]
    (DOCS / "dashboard.html").write_text(
        f"<!doctype html><title>Bert's dashboard</title>{CSS}<h1>🦝 Bert's dashboard</h1>"
        f"<h2>Right now</h2><p>Feeling <b>{mind.mood_word()}</b> and <b>{mind.energy_word()}</b></p>"
        f"<p>Mood</p>{bar((mind.mood + 1) / 2)}<p>Energy</p>{bar(mind.energy)}"
        "<p>Interests: " + ", ".join(f"{e(k)} ({v:.1f})" for k, v in interests) + "</p>"
        f"<h2>Audience</h2><p>{s['followers']} followers. Next goal: {s['goal_followers']}</p>"
        f"{bar(s['followers'] / max(1, s['goal_followers']))}{rev}"
        f"<h2>Products made</h2><p>{len(s['products'])}</p>"
        "<h2>Best posts</h2><ul>" + "".join(f"<li>{p['score']} pts: {e(p['text'])}</li>" for p in top) + "</ul>"
        "<h2>What works</h2><table>" + "".join(
            f"<tr><td>{c}</td><td>{n} posts</td><td>avg {a:.1f}</td></tr>"
            for c, (n, a) in acts.cat_stats().items()) + "</table>"
        f"<h2>Strategy</h2><pre>{e(s['strategy'] or 'First weekly review happens on a Sunday.')}</pre>"
        "<h2>Recent activity</h2><ul>" + "".join(f"<li>{e(x)}</li>" for x in s["log"][-15:]) + "</ul>")
    entries = "".join(f"<h3>{e(d['t'][:16])} · mood {d['mood']}</h3><p>{e(d['text'])}</p>"
                      for d in reversed(mind.diary[-20:])) or "<p>No entries yet.</p>"
    (DOCS / "diary.html").write_text(f"<!doctype html><title>Bert's diary</title>{CSS}<h1>📓 Bert's diary</h1>{entries}")
