#!/usr/bin/env python3
"""Zero-dependency static site, RSS, and sliding-strip SVG generator for bluesmmm.github.io.

Usage:
    python3 build.py

Reads Markdown posts from posts/*.md (YAML frontmatter: title, date, slug, summary)
and writes:
  - index.html (with horizontal scroll-snap Writing rail)
  - writing/index.html
  - writing/<slug>/index.html
  - feed.xml
  - assets/writing-strip.svg (pure-white seamless sliding card SVG for GitHub README)
"""

from __future__ import annotations

import datetime
import html
import re
import textwrap
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent
POSTS_DIR = ROOT / "posts"
ASSETS_DIR = ROOT / "assets"
SITE_URL = "https://bluesmmm.github.io"
AUTHOR = "Xinyu (Jeff) Liu"
EMAIL = "lxinyujeff@gmail.com"


def parse_frontmatter(text: str) -> tuple[dict[str, str], str]:
    if not text.startswith("---\n"):
        return {}, text
    end = text.find("\n---\n", 4)
    if end == -1:
        return {}, text
    raw_meta = text[4:end].strip().splitlines()
    meta: dict[str, str] = {}
    for line in raw_meta:
        if ":" in line:
            k, v = line.split(":", 1)
            meta[k.strip()] = v.strip().strip('"').strip("'")
    body = text[end + 5 :].lstrip("\n")
    return meta, body


def render_inline(text: str) -> str:
    code_slots: list[str] = []

    def stash_code(match: re.Match[str]) -> str:
        code_slots.append(f"<code>{html.escape(match.group(1))}</code>")
        return f"\x00CODE{len(code_slots) - 1}\x00"

    text = re.sub(r"`([^`]+)`", stash_code, text)
    text = html.escape(text)
    text = re.sub(
        r"\[([^\]]+)\]\((https?://[^)\s]+|mailto:[^)\s]+|/[^)\s]*)\)",
        r'<a href="\2">\1</a>',
        text,
    )
    text = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"(?<!\*)\*([^*]+)\*(?!\*)", r"<em>\1</em>", text)
    for idx, code_html in enumerate(code_slots):
        text = text.replace(f"\x00CODE{idx}\x00", code_html)
    return text


def render_markdown(md: str) -> str:
    lines = md.splitlines()
    out: list[str] = []
    i = 0
    n = len(lines)

    while i < n:
        stripped = lines[i].strip()
        if not stripped:
            i += 1
            continue

        if stripped.startswith("```"):
            i += 1
            code_lines: list[str] = []
            while i < n and not lines[i].strip().startswith("```"):
                code_lines.append(lines[i])
                i += 1
            i += 1
            out.append(f"<pre><code>{html.escape(chr(10).join(code_lines))}</code></pre>")
            continue

        if stripped == "---":
            out.append("<hr />")
            i += 1
            continue

        if stripped.startswith("### "):
            out.append(f"<h3>{render_inline(stripped[4:])}</h3>")
            i += 1
            continue

        if stripped.startswith("## "):
            out.append(f"<h2>{render_inline(stripped[3:])}</h2>")
            i += 1
            continue

        if stripped.startswith("# "):
            out.append(f"<h1>{render_inline(stripped[2:])}</h1>")
            i += 1
            continue

        if stripped.startswith("> "):
            quote_lines: list[str] = []
            while i < n and lines[i].strip().startswith("> "):
                quote_lines.append(lines[i].strip()[2:])
                i += 1
            out.append(f"<blockquote><p>{render_inline(' '.join(quote_lines))}</p></blockquote>")
            continue

        if stripped.startswith("- ") or stripped.startswith("* "):
            items: list[str] = []
            while i < n and (lines[i].strip().startswith("- ") or lines[i].strip().startswith("* ")):
                items.append(f"<li>{render_inline(lines[i].strip()[2:])}</li>")
                i += 1
            out.append("<ul>" + "".join(items) + "</ul>")
            continue

        if re.match(r"^\d+\.\s+", stripped):
            items = []
            while i < n and re.match(r"^\d+\.\s+", lines[i].strip()):
                item_text = re.sub(r"^\d+\.\s+", "", lines[i].strip())
                items.append(f"<li>{render_inline(item_text)}</li>")
                i += 1
            out.append("<ol>" + "".join(items) + "</ol>")
            continue

        para_lines: list[str] = []
        while i < n:
            cur = lines[i].strip()
            if (
                not cur
                or cur.startswith(("#", "> ", "- ", "* ", "```"))
                or cur == "---"
                or re.match(r"^\d+\.\s+", cur)
            ):
                break
            para_lines.append(cur)
            i += 1
        out.append(f"<p>{render_inline(' '.join(para_lines))}</p>")

    return "\n".join(out)


def page_shell(
    *,
    title: str,
    description: str,
    body_html: str,
    active_nav: str = "",
    extra_script: str = "",
) -> str:
    writing_cls = ' class="active"' if active_nav == "writing" else ""
    year = datetime.date.today().year
    script_block = f"\n  <script>\n{extra_script}\n  </script>" if extra_script else ""
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>{html.escape(title)}</title>
  <meta name="description" content="{html.escape(description)}" />
  <link rel="icon" type="image/svg+xml" href="/assets/favicon.svg" />
  <link rel="alternate" type="application/rss+xml" title="{html.escape(AUTHOR)}" href="/feed.xml" />
  <link rel="stylesheet" href="/style.css" />
</head>
<body>
  <div class="container">
    <header class="site-header rise-1">
      <a class="site-title" href="/">{html.escape(AUTHOR)}</a>
      <nav class="site-nav" aria-label="Main navigation">
        <a href="/writing/"{writing_cls}>Writing</a>
        <a href="https://github.com/Bluesmmm">GitHub</a>
      </nav>
    </header>

    <main>
{body_html}
    </main>

    <footer class="site-footer">
      <span>© {year} {html.escape(AUTHOR)}</span>
      <div class="footer-links">
        <a href="mailto:{EMAIL}">Email</a>
        <a href="https://x.com/lunatic_skyii">X</a>
        <a href="https://www.linkedin.com/in/lxinyujeff/">LinkedIn</a>
        <a href="https://github.com/Bluesmmm">GitHub</a>
        <a href="/feed.xml">RSS</a>
      </div>
    </footer>
  </div>{script_block}
</body>
</html>
"""


def load_posts() -> list[dict[str, str]]:
    posts: list[dict[str, str]] = []
    for path in sorted(POSTS_DIR.glob("*.md")):
        meta, body = parse_frontmatter(path.read_text(encoding="utf-8"))
        slug = meta.get("slug") or re.sub(r"^\d{4}-\d{2}-\d{2}-", "", path.stem)
        posts.append(
            {
                "title": meta.get("title", slug),
                "date": meta.get("date", "2026-12-29"),
                "slug": slug,
                "summary": meta.get("summary", ""),
                "body_html": render_markdown(body),
            }
        )
    posts.sort(key=lambda p: p["date"], reverse=True)
    return posts


def build_blog_rail_html(posts: list[dict[str, str]]) -> str:
    cards = []
    for p in posts:
        href = f"/writing/{p['slug']}/"
        cards.append(
            f"""        <a class="blog-card" href="{href}">
          <div>
            <div class="blog-card-top">
              <span>{html.escape(p["date"])}</span>
              <span class="blog-card-dot" aria-hidden="true"></span>
            </div>
            <h3>{html.escape(p["title"])}</h3>
            <p>{html.escape(p["summary"])}</p>
          </div>
          <span class="blog-card-cta">Read note →</span>
        </a>"""
        )
    return '<div class="blog-rail" id="blogRail">\n' + "\n".join(cards) + "\n      </div>"


def build_post_list_html(posts: list[dict[str, str]]) -> str:
    items = []
    for p in posts:
        href = f"/writing/{p['slug']}/"
        summary_html = (
            f'<p class="post-summary">{html.escape(p["summary"])}</p>'
            if p["summary"]
            else ""
        )
        items.append(
            f"""        <li class="post-item">
          <div class="post-row">
            <a class="post-link" href="{href}">{html.escape(p["title"])}</a>
            <span class="post-date">{html.escape(p["date"])}</span>
          </div>
          {summary_html}
        </li>"""
        )
    return '<ul class="post-list">\n' + "\n".join(items) + "\n      </ul>"


def build_writing_strip_svg(posts: list[dict[str, str]]) -> str:
    """Generate a pure-white seamless sliding SVG card strip using SMIL animateTransform."""
    card_w = 270
    gap = 16
    step = card_w + gap
    cycle_posts = posts[:6]
    # Ensure at least 3 cards per cycle so the marquee spans wider than 880px seamlessly
    while len(cycle_posts) < 3:
        cycle_posts = cycle_posts + posts[:1]
    cycle_w = len(cycle_posts) * step
    dur = max(20, len(cycle_posts) * 8)

    def render_card(idx_x: int, p: dict[str, str], is_latest: bool) -> str:
        wrapped = textwrap.wrap(p["title"], width=28)[:2]
        line1 = html.escape(wrapped[0]) if wrapped else ""
        line2 = html.escape(wrapped[1]) if len(wrapped) > 1 else ""
        dot_fill = "#0969da" if is_latest else "#1f2328"
        border = "#d0d7de" if is_latest else "#eaeef2"
        title_y1 = 49 if line2 else 57
        line2_el = (
            f'\n            <text x="16" y="67" font-family="-apple-system,Segoe UI,Helvetica,Arial,sans-serif" font-size="13" font-weight="600" fill="#1f2328">{line2}</text>'
            if line2
            else ""
        )
        return f"""          <g transform="translate({idx_x}, 8)">
            <rect x="0.5" y="0.5" width="{card_w}" height="96" rx="8" fill="#ffffff" stroke="{border}"/>
            <circle cx="18" cy="21" r="2.7" fill="{dot_fill}"/>
            <text x="28" y="24.5" font-family="ui-monospace,SFMono-Regular,Menlo,monospace" font-size="10.5" fill="#8c959f">{html.escape(p["date"])}</text>
            <text x="16" y="{title_y1}" font-family="-apple-system,Segoe UI,Helvetica,Arial,sans-serif" font-size="13" font-weight="600" fill="#1f2328">{line1}</text>{line2_el}
            <text x="16" y="86" font-family="-apple-system,Segoe UI,Helvetica,Arial,sans-serif" font-size="11" fill="#0969da">Read on bluesmmm.github.io →</text>
          </g>"""

    rendered_cards: list[str] = []
    # Two full copies back-to-back for seamless infinite loop
    for copy_idx in range(2):
        offset_base = copy_idx * cycle_w
        for idx, p in enumerate(cycle_posts):
            rendered_cards.append(render_card(offset_base + idx * step, p, is_latest=(idx == 0)))

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 880 112" width="880" height="112" role="img" aria-label="Recent writing sliding cards">
  <defs>
    <clipPath id="stripClip">
      <rect x="0" y="0" width="880" height="112" rx="8"/>
    </clipPath>
    <linearGradient id="edgeL" x1="0" x2="1" y1="0" y2="0">
      <stop offset="0%" stop-color="#ffffff" stop-opacity="1"/>
      <stop offset="100%" stop-color="#ffffff" stop-opacity="0"/>
    </linearGradient>
    <linearGradient id="edgeR" x1="0" x2="1" y1="0" y2="0">
      <stop offset="0%" stop-color="#ffffff" stop-opacity="0"/>
      <stop offset="100%" stop-color="#ffffff" stop-opacity="1"/>
    </linearGradient>
  </defs>
  <rect width="880" height="112" fill="#ffffff"/>
  <g clip-path="url(#stripClip)">
    <g>
      <animateTransform attributeName="transform" type="translate" from="0 0" to="-{cycle_w} 0" dur="{dur}s" repeatCount="indefinite"/>
{chr(10).join(rendered_cards)}
    </g>
  </g>
  <rect x="0" y="0" width="42" height="112" fill="url(#edgeL)"/>
  <rect x="838" y="0" width="42" height="112" fill="url(#edgeR)"/>
</svg>
"""
    ET.fromstring(svg)
    return svg


def build_rss(posts: list[dict[str, str]]) -> str:
    items = []
    for p in posts:
        link = f"{SITE_URL}/writing/{p['slug']}/"
        dt = datetime.datetime.strptime(p["date"], "%Y-%m-%d").replace(
            tzinfo=datetime.timezone.utc
        )
        pub_date = dt.strftime("%a, %d %b %Y 00:00:00 +0000")
        items.append(
            f"""    <item>
      <title>{html.escape(p["title"])}</title>
      <link>{link}</link>
      <guid>{link}</guid>
      <pubDate>{pub_date}</pubDate>
      <description>{html.escape(p["summary"])}</description>
    </item>"""
        )
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0">
  <channel>
    <title>{html.escape(AUTHOR)}</title>
    <link>{SITE_URL}/</link>
    <description>Notes on post-training, inference systems, and autonomous agent harnesses.</description>
    <language>en</language>
{chr(10).join(items)}
  </channel>
</rss>
"""


def main() -> None:
    posts = load_posts()
    ASSETS_DIR.mkdir(exist_ok=True)

    # 1. Home page with interactive horizontal sliding blog rail
    home_body = f"""      <div class="hero-motion rise-1">
        <img src="/assets/convergence.svg" alt="" />
      </div>

      <section class="intro rise-2">
        <h1>Xinyu (Jeff) Liu</h1>
        <p>I'm currently an LLM algorithm engineer at <a href="https://huggingface.co/zai-org">@Z.ai</a>, working across post-training, inference systems, and autonomous agent harnesses.</p>
        <p class="muted">As coding and research agents take over routine implementation, I focus on the leverage that still depends on human judgment:</p>
        <ul class="capabilities">
          <li><strong>Orchestrating agent fleets</strong> — decomposing ambiguous research and engineering goals across parallel agents with clear isolation, handoffs, and budget bounds.</li>
          <li><strong>Turning judgment into reusable harnesses</strong> — codifying evaluation standards, cross-model verification, and failure checks into skills and workflows that compound over time.</li>
          <li><strong>Deciding where intelligence belongs</strong> — making system-level tradeoffs across data, post-training, serving constraints, and agent loops, and owning delivery from hypothesis to production.</li>
        </ul>
      </section>

      <section class="section rise-3" id="writing">
        <div class="section-head">
          <h2>Writing</h2>
          <div class="section-actions">
            <div class="slider-controls">
              <button class="slider-btn" id="prevBtn" type="button" aria-label="Scroll writing left">←</button>
              <button class="slider-btn" id="nextBtn" type="button" aria-label="Scroll writing right">→</button>
            </div>
            <a href="/writing/">All notes →</a>
          </div>
        </div>
        {build_blog_rail_html(posts)}
      </section>"""

    slider_js = """    const rail = document.getElementById('blogRail');
    const prev = document.getElementById('prevBtn');
    const next = document.getElementById('nextBtn');
    if (rail && prev && next) {
      prev.addEventListener('click', () => rail.scrollBy({ left: -300, behavior: 'smooth' }));
      next.addEventListener('click', () => rail.scrollBy({ left: 300, behavior: 'smooth' }));
    }"""

    (ROOT / "index.html").write_text(
        page_shell(
            title=f"{AUTHOR} — Notes",
            description="LLM algorithm engineer at @Z.ai working across post-training, inference systems, and autonomous agent harnesses.",
            body_html=home_body,
            extra_script=slider_js,
        ),
        encoding="utf-8",
    )

    # 2. Writing index page
    writing_dir = ROOT / "writing"
    writing_dir.mkdir(exist_ok=True)
    writing_body = f"""      <section class="section rise-2" style="margin-top:20px;">
        <div class="section-head">
          <h2>Writing</h2>
          <a href="/feed.xml">RSS</a>
        </div>
        {build_post_list_html(posts)}
      </section>"""

    (writing_dir / "index.html").write_text(
        page_shell(
            title=f"Writing — {AUTHOR}",
            description=f"Essays and technical notes by {AUTHOR}.",
            body_html=writing_body,
            active_nav="writing",
        ),
        encoding="utf-8",
    )

    # 3. Individual post pages
    for p in posts:
        pdir = writing_dir / p["slug"]
        pdir.mkdir(parents=True, exist_ok=True)
        article_body = f"""      <article class="rise-2">
        <div class="article-head">
          <a class="article-back" href="/writing/">← All writing</a>
          <h1>{html.escape(p["title"])}</h1>
          <div class="article-meta">{html.escape(p["date"])} · {html.escape(AUTHOR)}</div>
        </div>
        <div class="prose">
{p["body_html"]}
        </div>
      </article>"""
        (pdir / "index.html").write_text(
            page_shell(
                title=f"{p['title']} — {AUTHOR}",
                description=p["summary"] or p["title"],
                body_html=article_body,
                active_nav="writing",
            ),
            encoding="utf-8",
        )

    # 4. RSS feed & GitHub README sliding writing strip SVG
    (ROOT / "feed.xml").write_text(build_rss(posts), encoding="utf-8")
    (ASSETS_DIR / "writing-strip.svg").write_text(build_writing_strip_svg(posts), encoding="utf-8")
    print(f"Built site with {len(posts)} post(s) + assets/writing-strip.svg.")


if __name__ == "__main__":
    main()
