# bluesmmm.github.io

Minimal personal site and writing archive for Xinyu (Jeff) Liu, hosted on GitHub Pages at [bluesmmm.github.io](https://bluesmmm.github.io/).

## Writing a New Post

1. Add a Markdown file under `posts/`, e.g. `posts/2027-01-15-your-slug.md`:

```markdown
---
title: Your Post Title
date: 2027-01-15
slug: your-slug
summary: One-sentence summary shown on the home and writing pages.
---

Post content in Markdown.
```

2. Rebuild static HTML and RSS feed (Python 3 standard library only):

```bash
python3 build.py
```

3. Commit and push to `main`. GitHub Pages publishes automatically.
