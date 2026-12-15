#!/usr/bin/env python3
"""Build the static site from the files in _src/data.

Usage:
    python3 _src/build.py                 # writes the site into the repository root
    python3 _src/build.py --preview DIR   # writes a copy with explicit index.html links

Needs: Python 3 and PyYAML (pip install pyyaml).
"""
import datetime as dt
import html
import os
import shutil
import sys

import yaml

SRC = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(SRC)
DATA = os.path.join(SRC, "data")

# key: (rough share of the work done by AI, from 0 to 1; description).
# The share sets the colour of the small disc shown before the description
# (green = 0, yellow = 0.5, red = 1). The number itself is not shown.
AI_LABELS = {
    "none": (0.0, "AI use: none."),
    "referee": (0.005, "AI use: language editing after the referee reports."),
    "editing": (0.01, "AI use: language editing only; no mathematical contribution."),
    "minor": (0.05, "AI use: language editing and minor mathematical improvements or fixes."),
    "minor-proof": (0.10, "AI use: language editing, minor mathematical improvements or fixes, and part of the proof of the convergence rate."),
    "theorem": (0.30, "AI use: language editing, and one full theorem."),
    "generated": (1.0, "AI use: the paper is entirely AI-generated."),
}


def ai_colour(share):
    """Hue 120 (pure green) at 0, 60 (pure yellow) at 0.5, 0 (pure red) at 1."""
    return f"hsl({round(120 * (1 - share))}, 100%, 50%)"


MONTHS = ["January", "February", "March", "April", "May", "June", "July",
          "August", "September", "October", "November", "December"]


def load(name):
    with open(os.path.join(DATA, name), encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def fmt_date(d):
    s = str(d)
    parts = s.split("-")
    if len(parts) == 3:
        return f"{int(parts[2])} {MONTHS[int(parts[1]) - 1]} {parts[0]}"
    if len(parts) == 2:
        return f"{MONTHS[int(parts[1]) - 1]} {parts[0]}"
    return s


def esc(s):
    return html.escape(str(s), quote=True)


class Site:
    def __init__(self, out, preview):
        self.out = out
        self.preview = preview
        self.site = load("site.yaml")
        self.research = load("research.yaml")
        self.music = load("music.yaml")
        self.puzzles = load("puzzles.yaml") or []
        self.drafts = {}
        if preview:
            dpath = os.path.join(SRC, "drafts", "music.yaml")
            if os.path.exists(dpath):
                with open(dpath, encoding="utf-8") as f:
                    self.drafts = yaml.safe_load(f) or {}

    # ---- helpers -------------------------------------------------------
    def link(self, depth, target):
        """Relative link from a page at `depth` folders below the root to `target` ('' = home)."""
        prefix = "../" * depth
        if target == "":
            path = prefix if prefix else "./"
        else:
            path = prefix + target + "/"
        if self.preview:
            path = (path if path != "./" else "") + "index.html"
        return path

    def asset(self, depth, name):
        return "../" * depth + "assets/" + name

    def write(self, rel_dir, body, title, depth, active, math=False, description=None):
        nav_items = [("", "Home"), ("research", "Research"), ("talks", "Talks"),
                     ("music", "Music"), ("puzzles", "Puzzles")]
        nav = "".join(
            f'<a href="{self.link(depth, t)}"{" aria-current=\"page\"" if t == active else ""}>{n}</a>'
            for t, n in nav_items)
        name = esc(self.site["name"])
        full_title = name if title == name else f"{esc(title)} | {name}"
        desc = esc(description or f"{self.site['name']}: mathematics, music and puzzles.")
        katex = ""
        if math:
            katex = (
                f'<link rel="stylesheet" href="{self.asset(depth, "katex/katex.min.css")}">\n'
                f'<script defer src="{self.asset(depth, "katex/katex.min.js")}"></script>\n'
                f'<script defer src="{self.asset(depth, "katex/contrib/auto-render.min.js")}"></script>\n'
            )
        robots = "" if self.site.get("launched") or self.preview else '\n<meta name="robots" content="noindex">'
        search = ""
        if self.preview:
            search = ('\n<meta name="claude:search" content="Preview of a personal academic website for a mathematician: '
                      'papers with arXiv and journal links, talks, music, and math puzzles with solutions on separate pages. '
                      'Plain serif layout with a top navigation bar. Also called a homepage or academic site.">')
        page = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{full_title}</title>
<meta name="description" content="{desc}">{search}{robots}
<link rel="stylesheet" href="{self.asset(depth, 'style.css')}">
<link rel="icon" href="{self.asset(depth, 'favicon.svg')}" type="image/svg+xml">
{katex}<script defer src="{self.asset(depth, 'site.js')}"></script>
</head>
<body>
<header class="top">
  <a class="brand" href="{self.link(depth, '')}">{name}</a>
  <nav>{nav}</nav>
</header>
<main>
{body}
</main>
<footer>
  <p>&copy; {dt.date.today().year}</p>
</footer>
</body>
</html>
"""
        d = os.path.join(self.out, rel_dir)
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, "index.html"), "w", encoding="utf-8") as f:
            f.write(page)

    # ---- pieces ----------------------------------------------------------
    def email_block(self):
        return ('<p class="email"><button type="button" class="reveal" data-email>Show email address</button>'
                '<noscript> (turn on JavaScript to see the address)</noscript></p>')

    def paper_by_id(self):
        d = {}
        for p in self.research.get("papers", []) + self.research.get("in_preparation", []):
            d[p["id"]] = p
        return d

    def talks_for(self, pid):
        return [t for t in self.research.get("talks", []) if t.get("paper") == pid]

    def talk_line(self, t, with_title=True, depth=1):
        def href(u):
            return u if u.startswith("http") else "../" * depth + u
        links = " ".join(f'<a href="{esc(href(l["url"]))}">{esc(l["label"])}</a>' for l in t.get("links", []))
        title = f'<span class="t-title">{esc(t["title"])}</span>. ' if with_title else ""
        where = esc(t["event"]) + (", " + esc(t["place"]) if t.get("place") else "")
        return (f'<li><span class="t-date">{fmt_date(t["date"])}</span> '
                f'<span class="t-body">{title}{where}.'
                f'{" <span class=\"t-links\">" + links + "</span>" if links else ""}</span></li>')

    def authors(self, p):
        co = p.get("coauthors") or []
        if not co:
            return ""
        if len(co) == 1:
            return "with " + esc(co[0])
        return "with " + ", ".join(esc(c) for c in co[:-1]) + " and " + esc(co[-1])

    def ai_html(self, p):
        a = p.get("ai")
        if a not in AI_LABELS:
            return ""
        share, text = AI_LABELS[a]
        return f'<p class="ai"><span class="ai-dot" style="background:{ai_colour(share)}" aria-hidden="true"></span>{esc(text)}</p>'

    def visible(self, items):
        return [p for p in items if self.preview or not p.get("draft")]

    def badge(self, p):
        return ' <span class="draft">Draft, preview only</span>' if p.get("draft") else ""

    def paper_html(self, p):
        title = p["title"]  # may contain <sub>
        versions = p.get("versions", [])
        url = versions[0]["url"] if versions else None
        h = f'<a href="{esc(url)}">{title}</a>' if url else title
        authors = self.authors(p)
        vers = " · ".join(f'<a href="{esc(v["url"])}">{esc(v["label"])}</a> ({esc(v["year"])})' for v in versions)
        talks = self.talks_for(p["id"])
        talks_html = ""
        if talks:
            items = "".join(self.talk_line(t, with_title=False) for t in talks)
            talks_html = f'<details class="talks"><summary>Talks on this paper ({len(talks)})</summary><ul>{items}</ul></details>'
        note = f'<p class="note">{esc(p["note"])}</p>' if p.get("note") else ""
        return (f'<article class="paper"><h3>{h}{self.badge(p)}</h3>'
                f'{"<p class=\"meta\">" + authors + "</p>" if authors else ""}{note}{self.ai_html(p)}'
                f'{"<p class=\"links\">" + vers + "</p>" if vers else ""}'
                f'{talks_html}</article>')

    # ---- pages -----------------------------------------------------------
    def home(self):
        s = self.site
        photos = ""
        if s.get("photos"):
            figs = "".join(
                f'<figure><img src="assets/img/{esc(ph["file"])}" alt="{esc(s["name"])}" loading="lazy">'
                f'{"<figcaption>" + esc(ph["caption"]) + "</figcaption>" if ph.get("caption") else ""}</figure>'
                for ph in s["photos"])
            photos = f'<div class="portrait">{figs}</div>'
        cv = "".join(f"<li>{c}</li>" for c in s.get("cv", []))
        links = " · ".join(f'<a href="{esc(l["url"])}">{esc(l["label"])}</a>' for l in s.get("links", []))
        body = f"""
<section class="intro">
  <h1 class="visually-hidden">{esc(s['name'])}</h1>
  {photos}
  {s.get('bio', '')}
</section>
<section>
  <h2>Contact</h2>
  {self.email_block()}
  <p class="address">{esc(s.get('address', ''))}</p>
  {'<p>' + links + '</p>' if links else ''}
</section>
<section>
  <h2>Education</h2>
  <ul class="plain">{cv}</ul>
</section>
"""
        self.write("", body, s["name"], 0, "", description=f"{s['name']}, mathematician at the Weizmann Institute of Science.")

    def research_page(self):
        allp = self.visible(self.research.get("papers", []))
        is_pub = lambda p: any(v.get("journal") for v in p.get("versions", []))
        newest = lambda ps: sorted(ps, key=lambda p: str(p.get("date", "")), reverse=True)
        published = "".join(self.paper_html(p) for p in newest([p for p in allp if is_pub(p)]))
        preprints = "".join(self.paper_html(p) for p in newest([p for p in allp if not is_pub(p)]))
        prep = ""
        for p in self.visible(self.research.get("in_preparation", [])):
            talks = self.talks_for(p["id"])
            items = "".join(self.talk_line(t, with_title=False) for t in talks)
            prep += (f'<article class="paper"><h3>{p["title"]}{self.badge(p)}</h3><p class="meta">{self.authors(p)}</p>{self.ai_html(p)}'
                     f'{"<details class=\"talks\"><summary>Talks (" + str(len(talks)) + ")</summary><ul>" + items + "</ul></details>" if talks else ""}'
                     f'</article>')
        dot = lambda x: f'<span class="ai-dot" style="background:{ai_colour(x)}" aria-hidden="true"></span>'
        legend = (f'<p class="ai-legend">The colored disc before each &ldquo;AI use&rdquo; line shows roughly how much '
                  f'of the work was done by AI: {dot(0)}none, {dot(0.5)}about half, {dot(1)}all of it.</p>')
        body = f"""
<h1>Research</h1>
{legend}
{'<section><h2>Published papers</h2>' + published + '</section>' if published else ''}
{'<section><h2>Preprints</h2>' + preprints + '</section>' if preprints else ''}
{'<section><h2>In preparation</h2>' + prep + '</section>' if prep else ''}
"""
        self.write("research", body, "Research", 1, "research")

    def talk_groups(self, talks):
        groups = []
        index = {}
        for t in talks:
            key = t["title"]
            if key not in index:
                index[key] = len(groups)
                groups.append((key, []))
            groups[index[key]][1].append(t)
        out = []
        for title, items in groups:
            lines = "".join(self.talk_line(t, with_title=False) for t in items)
            out.append(f'<li class="tgroup"><p class="tg-title">{esc(title)}</p><ul class="talklist">{lines}</ul></li>')
        return "".join(out)

    def talks_page(self):
        talks = self.research.get("talks", [])
        res = self.talk_groups([t for t in talks if t.get("kind") == "research"])
        exp = self.talk_groups([t for t in talks if t.get("kind") == "expository"])
        body = f"""
<h1>Talks</h1>
<section><h2>Research talks</h2><ul class="tgroups">{res}</ul></section>
{'<section><h2>Expository talks</h2><ul class="tgroups">' + exp + '</ul></section>' if exp else ''}
"""
        self.write("talks", body, "Talks", 1, "talks")

    def rec_link(self, x):
        text = esc(x["text"])
        if x.get("yt"):
            t = f'&amp;t={int(x["t"])}s' if x.get("t") else ""
            return f'<a href="https://www.youtube.com/watch?v={esc(x["yt"])}{t}">{text}</a>'
        if x.get("audio"):
            src = f'../files/music/audio/{esc(x["audio"])}'
            return (f'<a class="aud" href="{src}">{text}</a> '
                    f'<span class="dl">(<a href="{src}" download>MP3</a>)</span>')
        if x.get("video"):
            src = f'../files/music/video/{esc(x["video"])}'
            return f'<a class="vid" href="{src}">{text}</a>'
        if x.get("score"):
            return f'<a href="../files/music/scores/{esc(x["score"])}">{text}</a> <span class="dl">(PDF)</span>'
        return f'<a href="{esc(x["url"])}">{text}</a>'

    def piece_html(self, p, draft):
        title = esc(p["title"])
        if p.get("title_url"):
            title = f'<a href="{esc(p["title_url"])}">{title}</a>'
        if p.get("title_he"):
            title += f' (<bdi lang="he" dir="rtl">{esc(p["title_he"])}</bdi>)'
        meta = " · ".join(esc(x) for x in [p.get("composer"), p.get("year"), p.get("forces")] if x)
        meta_html = f' <span class="pmeta">· {meta}</span>' if meta else ""
        about = f'<p class="about">{p["about"]}</p>' if p.get("about") else ""
        rows = []
        for line in p.get("lines") or []:
            lbl = f'<span class="lbl">{esc(line["label"])}:</span> ' if line.get("label") else ""
            rows.append("<li>" + lbl + " · ".join(self.rec_link(x) for x in line["links"]) + "</li>")
        recs = f'<ul class="rec">{"".join(rows)}</ul>' if rows else ""
        badge = ' <span class="draft">Draft, preview only</span>' if draft else ""
        flag = f'<p class="flag">{esc(p["flag"])}</p>' if draft and p.get("flag") else ""
        return f'<article class="piece"><h3>{title}{meta_html}{badge}</h3>{flag}{about}{recs}</article>'

    def perf_html(self, p, draft):
        title = esc(p["title"])
        if p.get("title_url"):
            title = f'<a href="{esc(p["title_url"])}">{title}</a>'
        note = f' {p["note"]}' if p.get("note") else ""
        links = " · ".join(self.rec_link(x) for x in p.get("links") or [])
        badge = ' <span class="draft">Draft, preview only</span>' if draft else ""
        return (f'<li><span class="pdate">{esc(fmt_date(p["date"]))}</span> '
                f'<span class="pbody"><span class="pwork">{esc(p["composer"])}: <i>{title}</i>.</span>{note} '
                f'<span class="plinks">{links}</span>{badge}</span></li>')

    def music_page(self):
        items = [(p, False) for p in (self.music.get("pieces") or [])]
        items += [(p, True) for p in (self.drafts.get("pieces") or [])]
        sections = []
        comps = [self.piece_html(p, d) for p, d in items if p.get("section", "Compositions") == "Compositions"]
        if comps:
            sections.append(f'<section class="music"><h2>Compositions</h2>{"".join(comps)}</section>')
        perfs = sorted([(p, d) for p, d in items if p.get("section") == "Performances"], key=lambda x: str(x[0]["date"]), reverse=True)
        if perfs:
            lis = "".join(self.perf_html(p, d) for p, d in perfs)
            sections.append(f'<section class="music"><h2>Performances (as pianist)</h2><ul class="perf">{lis}</ul></section>')
        content = "".join(sections) if sections else '<p class="lead">Recordings and scores will appear here soon.</p>'
        yt = self.site.get("youtube")
        intro = f'More videos on my <a href="{esc(yt)}">YouTube channel</a>.' if yt else ""
        photo = self.site.get("music_photo")
        fig = (f'<figure class="music-photo"><img src="../assets/img/{esc(photo["file"])}" alt="{esc(photo.get("alt", ""))}" '
               f'width="{photo.get("w", 640)}" height="{photo.get("h", 360)}" loading="lazy">'
               + (f'<figcaption>{esc(photo["caption"])}</figcaption>' if photo.get("caption") else "")
               + '</figure>') if photo else ""
        head = f'<div class="music-head">{fig}<h1>Music</h1><p class="music-intro">{intro}</p></div>'
        body = f"{head}\n{content}"
        self.write("music", body, "Music", 1, "music")

    def puzzles_pages(self):
        topics = []
        for p in self.puzzles:
            if p["topic"] not in topics:
                topics.append(p["topic"])
        sections = []
        for topic in topics:
            arts = []
            for p in self.puzzles:
                if p["topic"] != topic:
                    continue
                sol = p["slug"] + "/solution/" + ("index.html" if self.preview else "")
                arts.append(f'<article class="puzzle" id="{esc(p["slug"])}"><h3>{esc(p["title"])}</h3>'
                            f'{p["statement"]}<p class="sol-link"><a href="{sol}">Solution</a></p></article>')
            sections.append(f"<section><h2>{esc(topic)}</h2>{''.join(arts)}</section>")
        body = f"""
<h1>Puzzles</h1>
{self.site.get('puzzles_intro', '')}
{''.join(sections)}
"""
        self.write("puzzles", body, "Puzzles", 1, "puzzles", math=True)
        for p in self.puzzles:
            back = self.link(3, "puzzles") + f"#{esc(p['slug'])}"
            body = f"""
<p class="crumb"><a href="{back}">&larr; All puzzles</a></p>
<h1>{esc(p['title'])}</h1>
<section class="statement"><h2>Puzzle</h2>{p['statement']}</section>
<section class="solution"><h2>Solution</h2>{p['solution']}</section>
"""
            self.write(os.path.join("puzzles", p["slug"], "solution"), body,
                       p["title"] + " (solution)", 3, "puzzles", math=True)

    def assets(self):
        src = os.path.join(SRC, "assets")
        dst = os.path.join(self.out, "assets")
        os.makedirs(dst, exist_ok=True)
        for name in os.listdir(src):
            sp = os.path.join(src, name)
            if os.path.isdir(sp):
                shutil.copytree(sp, os.path.join(dst, name), dirs_exist_ok=True)
            elif name != "site.js":
                shutil.copy2(sp, dst)
        # The email address is stored reversed, in two pieces, so that it
        # never appears as text in the HTML or in this script.
        user = self.site["email_user"][::-1]
        domain = self.site["email_domain"][::-1]
        with open(os.path.join(src, "site.js"), encoding="utf-8") as f:
            js = f.read().replace("__U__", user).replace("__D__", domain)
        with open(os.path.join(dst, "site.js"), "w", encoding="utf-8") as f:
            f.write(js)

    def build(self):
        self.assets()
        self.home()
        self.research_page()
        self.talks_page()
        self.music_page()
        self.puzzles_pages()
        if not self.preview:
            with open(os.path.join(self.out, "CNAME"), "w") as f:
                f.write(self.site["domain"] + "\n")
            with open(os.path.join(self.out, "robots.txt"), "w") as f:
                f.write("User-agent: *\n" + ("Allow: /\n" if self.site.get("launched") else "Disallow: /\n"))


def main():
    if len(sys.argv) >= 3 and sys.argv[1] == "--preview":
        out = os.path.abspath(sys.argv[2])
        if os.path.exists(out):
            shutil.rmtree(out)
        Site(out, preview=True).build()
        # copy downloadable files for the preview
        files = os.path.join(ROOT, "files")
        if os.path.isdir(files):
            shutil.copytree(files, os.path.join(out, "files"))
        dfiles = os.path.join(SRC, "drafts", "files")
        if os.path.isdir(dfiles):
            shutil.copytree(dfiles, os.path.join(out, "files"), dirs_exist_ok=True)
        print("preview written to", out)
    else:
        Site(ROOT, preview=False).build()
        print("site written to", ROOT)


if __name__ == "__main__":
    main()
