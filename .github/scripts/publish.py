"""Publish posts in _scheduled/ named YYYY-MM-DD--slug.html once their date arrives (Phoenix time)."""
import datetime, html, pathlib, re

today = (datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(hours=7)).date().isoformat()
index = pathlib.Path("blog/index.html")
sitemap = pathlib.Path("sitemap.xml")
llms = pathlib.Path("llms.txt")
MARK = "<!-- scheduled-posts -->"
published = []

for f in sorted(pathlib.Path("_scheduled").glob("*--*.html")):
    date, slug = f.stem.split("--", 1)
    if date > today:
        continue
    target = pathlib.Path("blog") / f"{slug}.html"
    if target.exists():
        print(f"SKIP {slug}: blog/{slug}.html already exists")
        continue
    page = f.read_text(encoding="utf-8")
    title = re.search(r"<title>(.*?)</title>", page, re.S).group(1)
    desc = re.search(r'name="description" content="(.*?)"', page).group(1)
    url = f"https://farefinderai.com/blog/{slug}"

    hub = index.read_text(encoding="utf-8")
    if MARK not in hub:
        block = ('<div class="cluster-label">New Guides</div>\n    <div class="posts-grid">\n      '
                 + MARK + "\n    </div>\n    ")
        hub = hub.replace('<div class="cluster-label">', block + '<div class="cluster-label">', 1)
    if MARK not in hub:
        raise SystemExit("Could not find where to add the card in blog/index.html")
    card = (f'{MARK}\n      <a href="/blog/{slug}" class="post-card">\n        <div class="tag">New</div>\n'
            f"        <h2>{title}</h2>\n        <p>{desc}</p>\n"
            f'        <span class="read">Read guide &rarr;</span>\n      </a>')
    index.write_text(hub.replace(MARK, card, 1), encoding="utf-8")

    sm = sitemap.read_text(encoding="utf-8")
    if f"<loc>{url}</loc>" not in sm:
        entry = (f"  <url>\n    <loc>{url}</loc>\n    <lastmod>{date}</lastmod>\n"
                 "    <changefreq>monthly</changefreq>\n    <priority>0.7</priority>\n  </url>\n")
        sitemap.write_text(sm.replace("</urlset>", entry + "</urlset>"), encoding="utf-8")

    text = llms.read_text(encoding="utf-8")
    if url not in text:
        line = f"- [{html.unescape(title)}]({url}): {html.unescape(desc)}\n"
        if "## New guides" not in text:
            text = text.replace("## About", "## New guides\n\n## About", 1)
        text = text.replace("## New guides\n\n", "## New guides\n\n" + line, 1)
        llms.write_text(text, encoding="utf-8")

    target.write_text(page, encoding="utf-8")
    f.unlink()
    published.append(url)
    print("PUBLISHED", url)

pathlib.Path("/tmp/published.txt").write_text("".join(u + "\n" for u in published))
