#!/usr/bin/env python3
"""Run last30days for every topic in topics.json and build filtered iPad JSON + HTML feeds."""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ENGINE_PATH = Path(
    os.environ.get(
        "LAST30DAYS_SCRIPT",
        ROOT / ".last30days-src" / "skills" / "last30days" / "scripts" / "last30days.py",
    )
)
TOPICS_PATH = ROOT / "topics.json"
SITE_DIR = ROOT / "site"
FEEDS_DIR = SITE_DIR / "feeds"

SOURCE_LABELS = {
    "hackernews": "HN",
    "reddit": "Reddit",
    "github": "GitHub",
    "youtube": "YouTube",
    "digg": "Digg",
    "techmeme": "Techmeme",
    "arxiv": "arXiv",
    "news_rss": "News",
    "grounding": "Web",
    "x": "X",
    "tiktok": "TikTok",
    "instagram": "Instagram",
    "threads": "Threads",
}
ALLOWED_STORY_SOURCES = set(SOURCE_LABELS.keys())
MIN_SCORE = float(os.environ.get("FEED_MIN_SCORE", "0.18"))


def normalize_title(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", (text or "").lower()).strip()


def run_engine(entry: dict) -> dict:
    if not ENGINE_PATH.is_file():
        raise SystemExit(f"ERROR: last30days.py not found at {ENGINE_PATH}")

    env = os.environ.copy()
    env["LAST30DAYS_NO_STAR_PROMPT"] = "1"
    env.setdefault("FROM_BROWSER", "off")

    cmd = [
        sys.executable,
        str(ENGINE_PATH),
        entry["topic"],
        "--emit=json",
        "--save-dir=",
    ]
    days = entry.get("days")
    if isinstance(days, int) and days > 0:
        cmd.append(f"--days={days}")
    for arg in entry.get("extra_args") or []:
        cmd.append(str(arg))
    cmd.extend(["--plan", "-"])

    proc = subprocess.run(
        cmd,
        input=json.dumps(entry["plan"]),
        text=True,
        capture_output=True,
        env=env,
        timeout=240,
    )
    if proc.returncode != 0:
        sys.stderr.write(proc.stderr)
        raise SystemExit(f"ERROR: last30days exited {proc.returncode} for topic {entry['topic']!r}")

    return json.loads(proc.stdout)


def format_engagement(source: str, engagement: dict | None) -> str:
    if not engagement:
        return ""
    parts = []
    if source == "hackernews":
        pts = engagement.get("points") or engagement.get("score")
        cmt = engagement.get("comments") or engagement.get("num_comments")
        if pts:
            parts.append(f"{int(pts):,} pts")
        if cmt:
            parts.append(f"{int(cmt):,} cmt")
    elif source == "reddit":
        up = engagement.get("score") or engagement.get("upvotes")
        cmt = engagement.get("comments") or engagement.get("num_comments")
        if up:
            parts.append(f"{int(up):,} up")
        if cmt:
            parts.append(f"{int(cmt):,} cmt")
    elif source == "youtube":
        views = engagement.get("views") or engagement.get("view_count")
        likes = engagement.get("likes")
        if views:
            parts.append(f"{int(views):,} views")
        if likes:
            parts.append(f"{int(likes):,} likes")
    elif source == "digg":
        score = engagement.get("digg_score") or engagement.get("score")
        if score:
            parts.append(f"{int(score):,} diggs")
    elif source == "github":
        stars = engagement.get("stars") or engagement.get("reactions")
        if stars:
            parts.append(f"{int(stars):,} stars")
    elif source in {"x", "tiktok", "instagram", "threads"}:
        likes = engagement.get("likes")
        views = engagement.get("views")
        if views:
            parts.append(f"{int(views):,} views")
        if likes:
            parts.append(f"{int(likes):,} likes")
    return " · ".join(parts)


def build_topic_feed(entry: dict, raw: dict) -> dict:
    slug = entry["slug"]
    label = entry["label"]
    sort_mode = (entry.get("sort") or "fresh").lower()
    results = raw.get("results") or []
    clusters = raw.get("clusters") or []

    stories: list[dict] = []
    markets: list[dict] = []
    seen_urls: set[str] = set()
    seen_titles: set[str] = set()

    for item in results:
        source = (item.get("source") or "").lower()
        title = (item.get("title") or "").strip()
        url = (item.get("url") or "").strip()
        if not title or not url:
            continue
        title_key = normalize_title(title)
        if url in seen_urls or (title_key and title_key in seen_titles):
            continue
        seen_urls.add(url)
        if title_key:
            seen_titles.add(title_key)

        if source == "polymarket":
            markets.append(
                {
                    "title": title,
                    "summary": (item.get("summary") or "").strip()[:220],
                    "url": url,
                }
            )
            continue

        if source not in ALLOWED_STORY_SOURCES:
            continue

        score = float(item.get("relevance_score") or 0.0)
        if score < MIN_SCORE:
            continue

        cluster_idx = item.get("cluster")
        summary = (item.get("summary") or "").strip()
        if not summary and isinstance(cluster_idx, int) and 0 <= cluster_idx < len(clusters):
            summary = (clusters[cluster_idx].get("summary") or "").strip()

        stories.append(
            {
                "title": title,
                "source": SOURCE_LABELS.get(source, source.title()),
                "source_key": source,
                "date": (item.get("published_at") or "")[:10],
                "meta": format_engagement(source, item.get("engagement")),
                "summary": summary[:280],
                "score": round(score, 4),
                "url": url,
            }
        )

    if sort_mode == "fresh":
        # Prioritize newer items so each morning feels genuinely updated,
        # breaking same-day ties by relevance/engagement score.
        stories.sort(key=lambda s: (s["date"], s["score"]), reverse=True)
    else:
        stories.sort(key=lambda s: (s["score"], s["date"]), reverse=True)

    active_sources = sorted({s["source"] for s in stories})
    return {
        "slug": slug,
        "label": label,
        "topic": raw.get("query") or label,
        "sort": sort_mode,
        "generated_at": raw.get("generated_at") or datetime.now(timezone.utc).isoformat(),
        "window_days": entry.get("days") or raw.get("window_days") or 30,
        "active_sources": active_sources,
        "source_status": raw.get("source_status") or {},
        "stories": stories[:12],
        "markets": markets[:5],
    }


HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover" />
  <meta name="apple-mobile-web-app-capable" content="yes" />
  <meta name="apple-mobile-web-app-title" content="Last 30d News" />
  <meta name="apple-mobile-web-app-status-bar-style" content="default" />
  <title>Daily News - last30days</title>
  <style>
    :root {
      color-scheme: light dark;
      --bg: #f8fafc;
      --card: #ffffff;
      --border: #e2e8f0;
      --fg: #0f172a;
      --muted: #475569;
      --accent: #2563eb;
      --accent-soft: #eff6ff;
    }
    @media (prefers-color-scheme: dark) {
      :root {
        --bg: #0f172a;
        --card: #1e293b;
        --border: #334155;
        --fg: #f8fafc;
        --muted: #94a3b8;
        --accent: #60a5fa;
        --accent-soft: rgba(96, 165, 250, 0.14);
      }
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      padding: max(20px, env(safe-area-inset-top)) 16px max(32px, env(safe-area-inset-bottom));
      background: var(--bg);
      color: var(--fg);
      font-family: -apple-system, BlinkMacSystemFont, "SF Pro Text", system-ui, sans-serif;
      line-height: 1.5;
    }
    main { max-width: 740px; margin: 0 auto; }
    header { display: flex; justify-content: space-between; align-items: baseline; gap: 12px; margin-bottom: 14px; }
    h1 { font-size: 24px; font-weight: 700; margin: 0; letter-spacing: -0.02em; }
    .updated { font-size: 12px; color: var(--muted); white-space: nowrap; }
    .topics, .filters { display: flex; gap: 8px; overflow-x: auto; padding-bottom: 4px; margin-bottom: 10px; }
    .subtabs { display: flex; gap: 16px; border-bottom: 1px solid var(--border); margin-bottom: 12px; }
    button.topic, button.pill {
      border: 1px solid var(--border);
      background: var(--card);
      color: var(--muted);
      padding: 6px 14px;
      border-radius: 999px;
      font-size: 13px;
      font-weight: 600;
      white-space: nowrap;
      cursor: pointer;
    }
    button.pill { padding: 4px 10px; font-size: 12px; font-weight: 500; }
    button.topic.active, button.pill.active {
      background: var(--accent);
      border-color: var(--accent);
      color: #fff;
    }
    button.sub {
      border: none;
      background: none;
      color: var(--muted);
      padding: 6px 0 10px;
      font-size: 13px;
      font-weight: 600;
      border-bottom: 2px solid transparent;
      cursor: pointer;
    }
    button.sub.active { color: var(--fg); border-bottom-color: var(--accent); }
    .list { display: flex; flex-direction: column; gap: 12px; }
    a.card {
      display: block;
      text-decoration: none;
      color: inherit;
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: 14px;
      padding: 16px;
    }
    a.card:active { opacity: 0.85; }
    .meta {
      display: flex; flex-wrap: wrap; gap: 8px; align-items: center;
      font-size: 12px; color: var(--muted); margin-bottom: 6px;
    }
    .badge {
      background: var(--accent-soft);
      color: var(--accent);
      padding: 2px 8px;
      border-radius: 6px;
      font-weight: 600;
    }
    .title { font-size: 16px; font-weight: 600; margin: 0 0 6px; line-height: 1.35; }
    .summary { font-size: 14px; color: var(--muted); margin: 0; }
    footer { margin-top: 24px; font-size: 12px; color: var(--muted); text-align: center; }
  </style>
</head>
<body>
  <main>
    <header>
      <h1 id="heading">AI News</h1>
      <span class="updated" id="updated">Loading...</span>
    </header>
    <div class="topics" id="topics"></div>
    <div class="subtabs">
      <button class="sub active" id="tab-stories" type="button">Top Stories</button>
      <button class="sub" id="tab-markets" type="button">Polymarket</button>
    </div>
    <div class="filters" id="filters"></div>
    <section class="list" id="list"></section>
    <footer>Powered by last30days · Auto-updated daily at 06:00 WIB</footer>
  </main>
  <script>
    let ALL = { topics: [] };
    let activeSlug = '';
    let mode = 'stories';
    let sourceFilter = 'All';
    const headingEl = document.getElementById('heading');
    const topicsEl = document.getElementById('topics');
    const filtersEl = document.getElementById('filters');
    const listEl = document.getElementById('list');
    const updatedEl = document.getElementById('updated');
    const btnStories = document.getElementById('tab-stories');
    const btnMarkets = document.getElementById('tab-markets');

    function currentTopic() {
      return ALL.topics.find((t) => t.slug === activeSlug) || ALL.topics[0];
    }

    function renderTopics() {
      topicsEl.innerHTML = '';
      for (const t of ALL.topics) {
        const b = document.createElement('button');
        b.type = 'button';
        b.className = 'topic' + (t.slug === activeSlug ? ' active' : '');
        b.textContent = t.label;
        b.onclick = () => { activeSlug = t.slug; mode = 'stories'; sourceFilter = 'All'; render(); };
        topicsEl.appendChild(b);
      }
    }

    function renderFilters(topic) {
      filtersEl.innerHTML = '';
      if (mode !== 'stories') { filtersEl.hidden = true; return; }
      const sources = topic.active_sources || [];
      if (sources.length <= 1) { filtersEl.hidden = true; return; }
      filtersEl.hidden = false;
      for (const src of ['All', ...sources]) {
        const b = document.createElement('button');
        b.type = 'button';
        b.className = 'pill' + (src === sourceFilter ? ' active' : '');
        b.textContent = src;
        b.onclick = () => { sourceFilter = src; render(); };
        filtersEl.appendChild(b);
      }
    }

    function render() {
      const topic = currentTopic();
      if (!topic) return;
      activeSlug = topic.slug;
      headingEl.textContent = topic.label + ' News';
      renderTopics();
      renderFilters(topic);
      btnStories.classList.toggle('active', mode === 'stories');
      btnMarkets.classList.toggle('active', mode === 'markets');

      let items = mode === 'stories' ? (topic.stories || []) : (topic.markets || []);
      if (mode === 'stories' && sourceFilter !== 'All') {
        items = items.filter((s) => s.source === sourceFilter);
      }

      listEl.innerHTML = '';
      if (!items.length) {
        listEl.innerHTML = '<p class="summary">No items matched this filter today.</p>';
        return;
      }
      for (const item of items) {
        const a = document.createElement('a');
        a.className = 'card';
        a.href = item.url || '#';
        a.target = '_blank';
        a.rel = 'noopener noreferrer';
        if (mode === 'stories') {
          a.innerHTML = `
            <div class="meta">
              <span class="badge"></span>
              ${item.date ? `<span>${item.date}</span>` : ''}
              ${item.meta ? `<span>${item.meta}</span>` : ''}
            </div>
            <h2 class="title"></h2>
            ${item.summary ? '<p class="summary"></p>' : ''}
          `;
          a.querySelector('.badge').textContent = item.source || 'News';
          a.querySelector('.title').textContent = item.title;
          if (item.summary) a.querySelector('.summary').textContent = item.summary;
        } else {
          a.innerHTML = `
            <div class="meta"><span class="badge">Polymarket</span></div>
            <h2 class="title"></h2>
            ${item.summary ? '<p class="summary"></p>' : ''}
          `;
          a.querySelector('.title').textContent = item.title;
          if (item.summary) a.querySelector('.summary').textContent = item.summary;
        }
        listEl.appendChild(a);
      }
    }

    btnStories.onclick = () => { mode = 'stories'; render(); };
    btnMarkets.onclick = () => { mode = 'markets'; render(); };

    fetch('./all-news.json', { cache: 'no-store' })
      .then((r) => r.json())
      .then((data) => {
        ALL = data;
        const hash = (location.hash || '').replace('#', '').trim();
        activeSlug = (ALL.topics.find((t) => t.slug === hash) || ALL.topics[0] || {}).slug || '';
        const dt = data.generated_at ? new Date(data.generated_at) : null;
        updatedEl.textContent = dt
          ? 'Updated ' + dt.toLocaleString('en-US', { month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit' })
          : '';
        render();
      })
      .catch(() => {
        updatedEl.textContent = 'Offline';
        listEl.innerHTML = '<p class="summary">Could not load all-news.json.</p>';
      });
  </script>
</body>
</html>
"""


def build_mix_feed(built_topics: list[dict]) -> dict:
    """Create a mixed 'Top / Campuran' feed ranking the highest-scoring hot news across all topics."""
    ai_boost = {"ai": 0.08, "models": 0.05, "agents": 0.05}
    topic_cap = {"ai": 3, "models": 2, "agents": 2}
    default_cap = 2

    candidates: list[dict] = []
    markets: list[dict] = []
    seen_urls: set[str] = set()
    seen_titles: set[str] = set()

    for topic in built_topics:
        slug = topic["slug"]
        label = topic["label"]
        for s in topic.get("stories") or []:
            url = (s.get("url") or "").strip()
            title_key = normalize_title(s.get("title") or "")
            if not url or url in seen_urls or (title_key and title_key in seen_titles):
                continue
            seen_urls.add(url)
            if title_key:
                seen_titles.add(title_key)

            raw_score = float(s.get("score") or 0.0)
            mix_score = raw_score + ai_boost.get(slug, 0.0)
            # Slight bonus for having real engagement metrics (pts/views/stars/diggs)
            if s.get("meta"):
                mix_score += 0.04

            candidates.append(
                {
                    **s,
                    "topic_slug": slug,
                    "topic_label": label,
                    "mix_score": round(mix_score, 4),
                }
            )

        for m in topic.get("markets") or []:
            m_url = (m.get("url") or "").strip()
            if m_url and m_url not in seen_urls:
                seen_urls.add(m_url)
                markets.append({**m, "topic_label": label})

    # Best score first, newest date breaks ties
    candidates.sort(key=lambda s: (s["mix_score"], s.get("date") or ""), reverse=True)

    # Pick diverse top stories while respecting per-topic caps (AI allowed up to 3)
    picked: list[dict] = []
    overflow: list[dict] = []
    counts: dict[str, int] = {}
    for c in candidates:
        slug = c["topic_slug"]
        cap = topic_cap.get(slug, default_cap)
        if counts.get(slug, 0) < cap:
            picked.append(c)
            counts[slug] = counts.get(slug, 0) + 1
        else:
            overflow.append(c)
        if len(picked) >= 12:
            break

    while len(picked) < 12 and overflow:
        picked.append(overflow.pop(0))

    return {
        "slug": "top",
        "label": "Top",
        "topic": "Mixed Top Hot News (All Topics)",
        "sort": "hot",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "window_days": 30,
        "active_sources": sorted({s["source"] for s in picked}),
        "source_status": {},
        "stories": picked,
        "markets": markets[:5],
    }


def main() -> None:
    topics_cfg = json.loads(TOPICS_PATH.read_text(encoding="utf-8"))
    if not isinstance(topics_cfg, list) or not topics_cfg:
        raise SystemExit("ERROR: topics.json must be a non-empty list")

    only_raw = os.environ.get("ONLY_SLUGS", "").strip()
    only_slugs = {s.strip().lower() for s in only_raw.split(",") if s.strip()} if only_raw else None

    FEEDS_DIR.mkdir(parents=True, exist_ok=True)
    built_topics: list[dict] = []

    for entry in topics_cfg:
        slug = entry["slug"]
        label = entry["label"]
        feed_file = FEEDS_DIR / f"{slug}.json"
        if only_slugs and slug.lower() not in only_slugs and feed_file.exists():
            built_topics.append(json.loads(feed_file.read_text(encoding="utf-8")))
            continue

        print(f"Researching [{label}] ({entry['topic']}, days={entry.get('days', 30)}, sort={entry.get('sort', 'fresh')})...")
        try:
            raw = run_engine(entry)
            feed = build_topic_feed(entry, raw)
        except Exception as exc:
            print(f"WARN: topic '{slug}' failed: {exc}", file=sys.stderr)
            feed = {
                "slug": slug,
                "label": label,
                "topic": entry["topic"],
                "sort": entry.get("sort", "fresh"),
                "generated_at": datetime.now(timezone.utc).isoformat(),
                "window_days": entry.get("days", 30),
                "active_sources": [],
                "source_status": {"error": str(exc)},
                "stories": [],
                "markets": [],
            }
        built_topics.append(feed)
        feed_file.write_text(
            json.dumps(feed, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )

    mix_feed = build_mix_feed(built_topics)
    (FEEDS_DIR / "top.json").write_text(
        json.dumps(mix_feed, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    (SITE_DIR / "ai-news.json").write_text(
        json.dumps(built_topics[0], indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    all_topics = [mix_feed, *built_topics]
    combined = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "default_slug": "top",
        "available_slugs": [t["slug"] for t in all_topics],
        "topics": all_topics,
    }
    (SITE_DIR / "all-news.json").write_text(
        json.dumps(combined, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    (SITE_DIR / "index.html").write_text(HTML_TEMPLATE, encoding="utf-8")
    print(f"Built {len(built_topics)} topic feeds + mixed 'top' feed in {SITE_DIR}")


if __name__ == "__main__":
    main()
