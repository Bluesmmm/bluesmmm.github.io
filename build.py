#!/usr/bin/env python3
"""Zero-dependency static site, RSS, and GitHub README blog-card SVG generator for bluesmmm.github.io.

Usage:
    python3 build.py

Reads Markdown posts from posts/*.md (YAML frontmatter: title, date, slug, summary)
and writes:
  - index.html (with horizontal scroll-snap Writing rail)
  - writing/index.html
  - writing/<slug>/index.html
  - feed.xml
  - assets/cards/card-<slug>.svg + card-all-writing.svg (pure-white static cards for GitHub README)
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


def build_post_card_svg(p: dict[str, str], is_latest: bool) -> str:
    """Generate a crisp pure-white borderless static card SVG (320x136) for GitHub table cells."""
    title_lines = textwrap.wrap(p["title"], width=30)[:2]
    summary_lines = textwrap.wrap(p["summary"], width=42)[:2]
    if len(summary_lines) == 2 and len(p["summary"]) > 82:
        summary_lines[1] = summary_lines[1].rstrip(" .,;:-") + "…"

    dot_fill = "#0969da" if is_latest else "#1f2328"
    t1 = html.escape(title_lines[0]) if title_lines else ""
    t2 = html.escape(title_lines[1]) if len(title_lines) > 1 else ""
    s1 = html.escape(summary_lines[0]) if summary_lines else ""
    s2 = html.escape(summary_lines[1]) if len(summary_lines) > 1 else ""

    t2_el = (
        f'\n  <text x="10" y="61" font-family="-apple-system,Segoe UI,Helvetica,Arial,sans-serif" font-size="14" font-weight="600" fill="#1f2328">{t2}</text>'
        if t2
        else ""
    )
    sum_y1 = 83 if t2 else 71
    s2_el = (
        f'\n  <text x="10" y="{sum_y1 + 16}" font-family="-apple-system,Segoe UI,Helvetica,Arial,sans-serif" font-size="11.5" fill="#57606a">{s2}</text>'
        if s2
        else ""
    )

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 320 136" width="320" height="136" role="img" aria-label="{html.escape(p['title'])}">
  <rect width="320" height="136" fill="#ffffff"/>
  <circle cx="14" cy="18" r="2.8" fill="{dot_fill}"/>
  <text x="24" y="21.5" font-family="ui-monospace,SFMono-Regular,Menlo,monospace" font-size="11" fill="#8c959f">{html.escape(p["date"])}</text>
  <text x="10" y="43" font-family="-apple-system,Segoe UI,Helvetica,Arial,sans-serif" font-size="14" font-weight="600" fill="#1f2328">{t1}</text>{t2_el}
  <text x="10" y="{sum_y1}" font-family="-apple-system,Segoe UI,Helvetica,Arial,sans-serif" font-size="11.5" fill="#57606a">{s1}</text>{s2_el}
  <text x="10" y="124" font-family="-apple-system,Segoe UI,Helvetica,Arial,sans-serif" font-size="11.5" font-weight="500" fill="#0969da">Read note →</text>
</svg>
"""
    ET.fromstring(svg)
    return svg


def build_archive_card_svg(post_count: int) -> str:
    """Generate a matching pure-white archive card linking to /writing/."""
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 320 136" width="320" height="136" role="img" aria-label="All writing on bluesmmm.github.io">
  <rect width="320" height="136" fill="#ffffff"/>
  <circle cx="14" cy="18" r="2.8" fill="#ffffff" stroke="#1f2328" stroke-width="1.3"/>
  <text x="24" y="21.5" font-family="ui-monospace,SFMono-Regular,Menlo,monospace" font-size="11" fill="#8c959f">ARCHIVE · {post_count} NOTES · RSS</text>
  <text x="10" y="47" font-family="-apple-system,Segoe UI,Helvetica,Arial,sans-serif" font-size="14" font-weight="600" fill="#1f2328">All Writing</text>
  <text x="10" y="72" font-family="-apple-system,Segoe UI,Helvetica,Arial,sans-serif" font-size="11.5" fill="#57606a">Essays and notes on post-training,</text>
  <text x="10" y="88" font-family="-apple-system,Segoe UI,Helvetica,Arial,sans-serif" font-size="11.5" fill="#57606a">serving systems, and agent harnesses.</text>
  <text x="10" y="124" font-family="-apple-system,Segoe UI,Helvetica,Arial,sans-serif" font-size="11.5" font-weight="500" fill="#0969da">bluesmmm.github.io/writing →</text>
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

    # 4. RSS feed & individual static blog cards for GitHub README horizontal scroll table
    (ROOT / "feed.xml").write_text(build_rss(posts), encoding="utf-8")
    cards_dir = ASSETS_DIR / "cards"
    cards_dir.mkdir(exist_ok=True)
    for idx, p in enumerate(posts):
        (cards_dir / f"card-{p['slug']}.svg").write_text(
            build_post_card_svg(p, is_latest=(idx == 0)),
            encoding="utf-8",
        )
    (cards_dir / "card-all-writing.svg").write_text(
        build_archive_card_svg(len(posts)),
        encoding="utf-8",
    )
    print(f"Built site with {len(posts)} post(s) + {len(posts) + 1} static card SVGs.")


if __name__ == "__main__":
    main()
