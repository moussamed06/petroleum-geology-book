# Digital (HTML) edition. Executed inside scripts/build.py, sharing its parsed source (CH, BOOK, REG ...).
# Produces dist/html/: index.html, ch01.html ... ch23.html, assets/ (css, js, fonts, search index).

BRAND_SVG = KMARK(18)
ICON_SEARCH = '<svg class="icon" viewBox="0 0 16 16" aria-hidden="true"><path fill="currentColor" d="M7 1.5a5.5 5.5 0 1 0 3.4 9.8l3.1 3.2 1.1-1.1-3.2-3.1A5.5 5.5 0 0 0 7 1.5Zm0 1.5a4 4 0 1 1 0 8 4 4 0 0 1 0-8Z"/></svg>'
ICON_MENU = '<svg class="icon" viewBox="0 0 16 16" aria-hidden="true"><path fill="currentColor" d="M2 3.5h12V5H2zM2 7.25h12v1.5H2zM2 11h12v1.5H2z"/></svg>'
ICON_DOWN = '<svg class="icon" viewBox="0 0 16 16" aria-hidden="true"><path fill="currentColor" d="M7.25 2h1.5v7.1l2.7-2.7 1.06 1.06L8 12 3.5 7.46 4.56 6.4l2.7 2.7z"/><path fill="currentColor" d="M3 13h10v1.5H3z"/></svg>'

def build_html():
    out = DIST / "html"
    if out.exists(): shutil.rmtree(out)
    (out / "assets" / "fonts").mkdir(parents=True)
    for f in (THEMES / "fonts").iterdir(): shutil.copy(f, out / "assets" / "fonts" / f.name)
    (out / "assets" / "licences").mkdir()
    for f in (THEMES / "licences").iterdir(): shutil.copy(f, out / "assets" / "licences" / f.name)
    (out / "assets" / "book.css").write_text((THEMES / "fonts.css").read_text() + "\n" + (THEMES / "web.css").read_text(), encoding="utf-8")
    shutil.copy(THEMES / "web.js", out / "assets" / "book.js")
    pdf = DIST / "pdf" / PDF_NAME
    has_pdf = pdf.exists()
    if has_pdf: shutil.copy(pdf, out / PDF_NAME)

    def href_for(tid, cur):
        n = REG[tid]
        if tid.startswith("ch") and re.fullmatch(r"ch\d\d", tid):
            return f"ch{two(n)}.html"
        return f"#{tid}" if n == cur else f"ch{two(n)}.html#{tid}"

    title = BOOK["title"]
    def chap_title(n): return CH[n]["meta"]["title"]

    def head(page_title, desc, extra=""):
        return f"""<!DOCTYPE html><html lang="en" data-root=""><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>{esc(page_title)}</title>
<meta name="description" content="{esc(desc)}"><meta name="theme-color" content="#040404">
<link rel="icon" href="data:image/svg+xml,{html.escape(BRAND_SVG.replace(chr(10),' ').replace('#', '%23'), quote=True)}">
<link rel="stylesheet" href="assets/book.css">{extra}</head>"""

    def nav(active=""):
        links = [("index.html#contents", "Contents", "contents"), ("ch01.html", "Start reading", "read"),
                 ("ch22.html", "Exercises", "ex"), ("ch23.html", "Glossary", "gl")]
        ls = "".join(f'<a href="{h}"{" aria-current=\"page\"" if k == active else ""}>{t}</a>' for h, t, k in links)
        pdfb = f'<a class="btn sm hide-s" href="{PDF_NAME}" download>{ICON_DOWN}PDF</a>' if has_pdf else ""
        return f"""<a class="skip" href="#main">Skip to content</a>
<header class="nav"><div class="in">
<a class="brand" href="index.html">{BRAND_SVG}<span>{esc(title)}</span></a>
<nav class="links" aria-label="Book">{ls}</nav>
<div class="act"><a class="btn sm hide-s kx-home" href="https://kerogenix.vercel.app/">Kerogenix home</a><button class="btn sm" type="button" data-open-search aria-label="Search the book">{ICON_SEARCH}<span class="hide-s">Search</span> <span class="kbd">⌘K</span></button>{pdfb}
<button class="btn sm menu-btn" type="button" data-open-drawer aria-label="All chapters">{ICON_MENU}</button></div></div></header>"""

    def drawer(cur=None):
        rows = []
        for part in BOOK["parts"]:
            rows.append(f'<h2>{esc(part["label"])}</h2><ol class="plain" style="list-style:none;padding:0">')
            for n in part["chapters"]:
                cc = ' aria-current="page" style="color:#f3f3f3"' if n == cur else ""
                rows.append(f'<li><a href="ch{two(n)}.html"{cc} style="text-decoration:none;display:block;padding:6px 0;color:#909090">'
                            f'<b style="font:500 12px var(--mono);color:#ff5600;margin-right:10px">{two(n)}</b>{esc(chap_title(n))}</a></li>')
            rows.append("</ol>")
        return f"""<div class="drawer" id="drawer" hidden><div class="sheet" role="dialog" aria-label="All chapters">
<button class="btn sm close" type="button" aria-label="Close">Close</button><h2 style="margin-top:6px"><a href="index.html" style="color:inherit;text-decoration:none">Contents</a></h2>
{''.join(rows)}</div></div>"""

    SEARCH = f"""<div class="search" id="search" hidden><div class="box" role="dialog" aria-label="Search the book">
<div class="bar">{ICON_SEARCH}<input id="q" type="search" placeholder="Search chapters, sections, figures, tables and terms" autocomplete="off" aria-label="Search query"><span class="kbd">Esc</span></div>
<div class="res" id="res" aria-live="polite"></div></div></div><div class="lightbox" id="light" hidden></div>"""

    def ending(ribbon_href, ribbon_text):
        pdfl = f'<a href="{PDF_NAME}" download>PDF edition</a>' if has_pdf else ""
        return f"""<a class="ribbon" href="{ribbon_href}">{esc(ribbon_text)}</a>
<footer class="foot"><div class="in">{EMBLEM_SVG.replace('class="mark"', 'class="mark"')}
<nav aria-label="Footer"><a href="index.html#contents">Contents</a><a href="index.html#conventions">How to use this book</a><a href="ch21.html">Case studies</a><a href="ch22.html">Exercises</a><a href="ch23.html">Glossary</a>{pdfl}</nav>
<div class="legal"><span>{esc(title)} · {esc(BOOK['edition'])} · {esc(BOOK['date'])}</span><span>{esc(BOOK['author_role'])}: {esc(BOOK['author'])}</span></div></div></footer>
{SEARCH}<script src="assets/book.js" defer></script></body></html>"""

    index_entries = []

    # ------------------------------------------------ chapter pages
    for n in sorted(CH):
        ch = CH[n]; c = ch["meta"]
        s = BeautifulSoup(str(ch["soup"]), "html.parser")
        linkify(s, n, href_for)
        art = s.find("article")
        # glossary chapter: ids, chapter links, filter
        if n == 23:
            seen = set()
            for g in art.select("dl.glossary .gl"):
                gid = "g-" + slug(g.dt.get_text())
                while gid in seen: gid += "-2"
                seen.add(gid); g["id"] = gid
                gr = g.select_one(".gref")
                if gr:
                    nums = re.findall(r"\d+", gr.get_text())
                    gr.clear(); gr.append(BeautifulSoup("Ch. " + ", ".join(f'<a href="ch{int(x):02d}.html">{x}</a>' for x in nums), "html.parser"))
                index_entries.append({"u": f"ch23.html#{gid}", "w": "Glossary", "t": g.dt.get_text(" ", strip=True),
                                      "x": g.dd.get_text(" ", strip=True), "k": "g"})
            letters = sorted({re.sub(r"[^A-Za-z]", "", g.dt.get_text())[:1].upper() for g in art.select("dl.glossary .gl")} - {""})
            gl = art.select_one("dl.glossary")
            first = {}
            for g in gl.select(".gl"):
                L = re.sub(r"[^A-Za-z]", "", g.dt.get_text())[:1].upper()
                if L and L not in first: first[L] = g["id"]
            tools = BeautifulSoup(f'<div class="gfilter"><input id="gfilter" type="search" placeholder="Filter terms in English or French" aria-label="Filter glossary">'
                                  f'<span class="count" id="gcount">{len(gl.select(".gl"))} terms</span></div>'
                                  f'<div class="letters">' + "".join(f'<a href="#{first[L]}">{L}</a>' for L in letters if L in first) + "</div>", "html.parser")
            gl.insert_before(tools)
        op = opener_parts(n, {"soup": s})
        # section list: link items to sections
        toc_html = ""
        if op["toc"]:
            t = BeautifulSoup(op["toc"], "html.parser")
            for li in t.select("li"):
                b = li.find("b"); num = b.get_text(strip=True) if b else ""
                if f"s{num}" in REG:
                    inner = li.decode_contents(); li.clear()
                    li.append(BeautifulSoup(f'<a href="#s{num}">{inner}</a>', "html.parser"))
            toc_html = str(t)
        body = art.select_one("div.chapter-body").decode_contents()
        label = f"Chapter {two(n)}" if n <= 21 else chapter_label(n)
        stage = ""
        if op["fig"]:
            stage = (f'<div class="stage" id="{ch.get("opener_fig_id","")}"><div class="plate">{op["fig"]}</div>'
                     f'<div class="tagpos">{op["tag"]}</div></div>{op["cap"]}')
        hero = f"""<header class="hero opener" id="ch{two(n)}"><span class="bignum" aria-hidden="true">{two(n)}</span>
<span class="label hot"><b>{esc(label)}</b> · {esc(c['part'].split(' · ')[0])}</span>
<h1>{esc(c['title'])}</h1>{f'<p class="deck">{c["deck"]}</p>' if c.get('deck') else ''}{stage}{op['intro']}{toc_html}</header>"""
        # rail
        rail = ['<nav class="rail" aria-label="Sections of this chapter"><span class="marker" aria-hidden="true"></span>',
                f'<p class="rk">{esc(label)}</p><ol>', f'<li><a href="#ch{two(n)}" data-sec="ch{two(n)}"><span class="n">{two(n)}</span>Opening</a></li>']
        for sct in ch["sections"]:
            if sct["level"] != 2: continue
            nn = f'<span class="n">{esc(sct["n"])}</span>' if sct["n"] else ""
            rail.append(f'<li><a href="#{sct["id"]}" data-sec="{sct["id"]}">{nn}{esc(sct["t"])}</a></li>')
        rail.append("</ol>")
        if has_pdf:
            rail.append(f'<div class="pdf"><a class="btn sm" href="{PDF_NAME}" download>{ICON_DOWN}PDF edition</a></div>')
        rail.append("</nav>")
        prev_n, next_n = n - 1 if n > 1 else None, n + 1 if n < 23 else None
        pager = '<nav class="pager" aria-label="Chapter navigation">'
        if prev_n: pager += f'<a class="prev" href="ch{two(prev_n)}.html"><small>Previous · {two(prev_n)}</small><span>{esc(chap_title(prev_n))}</span></a>'
        if next_n: pager += f'<a class="next" href="ch{two(next_n)}.html"><small>Next · {two(next_n)}</small><span>{esc(chap_title(next_n))}</span></a>'
        pager += "</nav>"
        links = (f'<link rel="prev" href="ch{two(prev_n)}.html">' if prev_n else "") + (f'<link rel="next" href="ch{two(next_n)}.html">' if next_n else "")
        rib = (f"ch{two(next_n)}.html", f"Next: {two(next_n)} · {chap_title(next_n)}") if next_n else ("index.html#contents", "Back to the contents")
        page = (head(f"{two(n)} · {c['title']} — {title}", plain(c.get("deck") or c["title"]), links)
                + f'<body class="chapter-page ch{n}">' + nav("ex" if n == 22 else "gl" if n == 23 else "read") + drawer(n)
                + f'<div class="layout">{"".join(rail)}<main id="main" class="chapter-main"><article class="chapter ch{n}">{hero}'
                + f'<div class="chapter-body">{body}</div></article>{pager}</main></div>' + ending(*rib))
        (out / f"ch{two(n)}.html").write_text(restore_svg(page), encoding="utf-8")

        # search entries: opener + each h2 section + figures + tables
        wlab = f"Ch. {n} · {c['title']}"
        index_entries.append({"u": f"ch{two(n)}.html", "w": wlab, "t": c["title"], "x": plain((c.get("deck") or "") + " " + op["intro"]), "k": "c"})
        bsoup = BeautifulSoup(body, "html.parser")
        cur = None; buf = []
        def flush():
            if cur is not None:
                txt = plain(" ".join(buf)).replace("", " ")
                txt = re.sub(r"SVG\d+", "", txt)
                index_entries.append({"u": f"ch{two(n)}.html#{cur[0]}", "w": wlab, "t": cur[1], "x": txt[:9000], "k": "s"})
        for el in bsoup.children:
            if isinstance(el, Tag) and el.name == "h2":
                flush(); cur = (el.get("id"), el.get_text(" ", strip=True)); buf = []
            elif isinstance(el, Tag) and n != 23:
                buf.append(str(el))
        flush()
        for f in bsoup.select("figure[id]"):
            index_entries.append({"u": f"ch{two(n)}.html#{f['id']}", "w": wlab + " · figure", "t": plain(str(f.select_one('.no'))) + " " + plain(str(f.select_one('.lead') or '')),
                                  "x": plain(str(f.figcaption)), "k": "f"})
        for t in bsoup.select("div.tbl[id]"):
            cap = t.select_one("p.tcap")
            index_entries.append({"u": f"ch{two(n)}.html#{t['id']}", "w": wlab + " · table", "t": plain(str(cap))[:140] if cap else t["id"],
                                  "x": plain(str(t))[:3000], "k": "t"})

    (out / "assets" / "search-index.js").write_text("window.BOOK_INDEX=" + json.dumps(index_entries, ensure_ascii=False, separators=(",", ":")) + ";", encoding="utf-8")

    # ------------------------------------------------ landing page
    def index_rows(part):
        rows = []
        for n in part["chapters"]:
            c = CH[n]["meta"]
            secs = "".join(f'<li><a href="ch{two(n)}.html#{x["id"]}"><b>{esc(x["n"])}</b>{esc(x["t"])}</a></li>'
                           for x in CH[n]["sections"] if x["level"] == 2 and x["n"])
            rows.append(f"""<details><summary><span class="num">{two(n)}</span><span>{esc(c['title'])}</span><a class="go btn sm" href="ch{two(n)}.html">Read</a></summary>
<div class="inner"><p>{c.get('deck','')} <a class="xref" href="ch{two(n)}.html">Open chapter {n}</a></p>{f'<ol>{secs}</ol>' if secs else ''}</div></details>""")
        return "".join(rows)
    c1 = CH[1]
    op1 = opener_parts(1, {"soup": BeautifulSoup(str(c1["soup"]), "html.parser")})
    lo1 = BeautifulSoup(op1["intro"], "html.parser").select("div.lo li")[:4]
    mini = "".join(f'<a href="ch{two(n)}.html"{" class=on" if n == 1 else ""}><b>{two(n)}</b>{esc(chap_title(n))}</a>' for n in range(1, 24))
    keyrows = lambda key: "".join(f"<tr><td>{esc(a)}</td><td>{esc(b)}</td></tr>" for a, b in key)
    pdf_btn = f'<a class="btn lg" href="{PDF_NAME}" download>{ICON_DOWN}Download the PDF edition</a>' if has_pdf else ""
    landing = head(f"{title} — digital edition", f"{BOOK['subtitle']}: {title}. Digital edition with search, figures, equations, exercises and an English–French glossary.") + f"""
<body class="landing">{nav("contents")}{drawer()}<main id="main">
<section class="wrap open"><div class="kx-kick">{KMARK(14)}<span>A Kerogenix textbook · free for every student</span></div><span class="chip">{esc(BOOK['edition'])} · {esc(BOOK['date'])} · 21 chapters, exercises and glossary</span>
<h1>{esc(title)}</h1>
<p class="lead">An integrated university textbook, from source rock to reservoir and from prospect to well: petroleum systems, reservoir rocks and their description, exploration, drilling and wellsite geology, with Mauritanian and North Sea case studies.</p>
<div class="acts"><a class="btn primary lg" href="ch01.html">Start reading</a>{pdf_btn}<button class="btn lg" type="button" data-open-search>{ICON_SEARCH}Search the book</button></div>
<div class="kx-author"><img class="ph" src="{IMG('author.jpg')}" alt="Portrait of {esc(BOOK['author'])}" width="64" height="80"><div><b>{esc(BOOK['author'])}</b><span>{esc(BOOK['author_role'])} · {esc(BOOK.get('affiliation',''))}</span></div><img class="uni" src="{IMG('uni-nouakchott.jpg')}" alt="University of Nouakchott" width="56" height="58"></div>
<div class="invite" aria-hidden="true"><span class="hand">start with chapter 1</span>
<svg viewBox="0 0 150 70"><path d="M8 6 C 40 2, 92 6, 118 26 C 132 37, 136 50, 131 62" fill="none" stroke="#ff5600" stroke-width="2" stroke-linecap="round"/>
<path d="M122 54 L131 63 L139 53" fill="none" stroke="#ff5600" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg></div>
</section>
<div class="wrap"><div class="bigstage"><div class="app">
<div class="col mini"><div class="tb"><span class="tab on">Contents</span></div>{mini}</div>
<div class="col doc"><div class="tb"><span class="tab on">Chapter 1</span><span class="tab">Figures</span><span class="tab">Equations</span><span class="tab">Exercises</span></div>
<div class="plate">{op1['fig']}</div><h3>{esc(chap_title(1))}</h3><p>{CH[1]['meta']['deck']}</p>{op1['cap'].replace('class="cap"', 'class="cap" style="margin:0"')}</div>
<div class="col"><div class="tb"><span class="tab on">This edition</span></div>
<div class="stat">Chapters<b>21 + 2</b></div><div class="stat">Numbered figures<b>{STATS['figures']}</b></div><div class="stat">Tables<b>{STATS['tables']}</b></div>
<div class="stat">Equations<b>{STATS['equations']}</b></div><div class="stat">Worked examples<b>{STATS['worked']}</b></div><div class="stat">Glossary terms<b>{STATS['glossary']}</b></div>
<ol class="lo-mini">{''.join(f'<li>{x.decode_contents()}</li>' for x in lo1)}</ol></div>
</div></div></div>

<section class="wrap sec-l" id="contents"><span class="label hot"><b>Contents</b></span>
<h2>Twenty-one chapters that follow the work, from basin to well, then exercises and a glossary.</h2>
<p class="support">Open a chapter to read it, or expand a row to jump straight to a section. Every figure, table and equation reference in the text is a link.</p>
<div class="partlabel"><span class="label">{esc(BOOK['parts'][0]['label'])}</span></div><div class="index">{index_rows(BOOK['parts'][0])}</div>
<div class="partlabel"><span class="label">{esc(BOOK['parts'][1]['label'])}</span></div><div class="index">{index_rows(BOOK['parts'][1])}</div>
</section>

<section class="wrap sec-l"><span class="label">The book in numbers</span>
<h2>Packed with worked examples, figures and exercises you can check.</h2>
<p class="support">Counts are taken from the shared source text that also produces the print edition.</p>
<div class="numbers"><div><b>{STATS['figures']}</b><span>numbered figures</span></div><div><b>{STATS['tables']}</b><span>tables</span></div>
<div><b>{STATS['equations']}</b><span>display equations</span></div><div><b>{STATS['worked']}</b><span>worked examples</span></div>
<div><b>{STATS['cases']}</b><span>case-study boxes</span></div><div><b>{STATS['glossary']}</b><span>glossary terms, English–French</span></div></div>
</section>

<section class="wrap sec-l"><span class="label">Case studies</span>
<h2>Five fields carry the theory through every chapter.</h2>
<p class="support">Chapter 21 brings them together; each chapter uses them where the evidence allows.</p>
<div class="cases">
<div class="c"><small>Principal case</small><b>Chinguetti</b><p>Deep-water oil field offshore Mauritania: discovered 2001, first oil February 2006, production ended December 2017.</p><a class="xref" href="ch21.html">Chapter 21</a></div>
<div class="c"><small>Regional gas</small><b>Greater Tortue Ahmeyim</b><p>Gas development across the Mauritania–Senegal border; first LNG cargo in April 2025.</p><a class="xref" href="ch21.html">Chapter 21</a></div>
<div class="c"><small>North Sea comparison</small><b>Brent</b><p>UK northern North Sea field discovered in 1971, in production from 1976, now in decommissioning.</p><a class="xref" href="ch21.html">Chapter 21</a></div>
<div class="c"><small>Supporting case</small><b>Forties</b><p>Central North Sea field found in October 1970 by well 21/10-1.</p><a class="xref" href="ch21.html">Chapter 21</a></div>
<div class="c"><small>Supporting case</small><b>Johan Sverdrup</b><p>Norwegian field on the Utsira High, proved by discovery well 16/2-6.</p><a class="xref" href="ch21.html">Chapter 21</a></div>
</div></section>

<section class="wrap sec-l" id="conventions"><span class="label">How to use this book</span>
<h2>Tags show what is observed, what is interpreted and where each figure comes from.</h2>
<p class="support">Each chapter opens with its scope, learning objectives and sections, and closes with a summary, connections, review questions at three levels and references. Key terms carry their French equivalents.</p>
<div class="keys"><div class="k"><h3>Evidence tags</h3><table>{keyrows(EVIDENCE_KEY)}</table></div>
<div class="k"><h3>Source-type codes</h3><table>{keyrows(SOURCE_KEY)}</table></div>
<div class="k"><h3>Figure provenance</h3><table>{keyrows(PROV_KEY)}</table></div></div>
<div class="offer"><div class="l"><small>Two editions, one text</small><h3>Read here, print from the PDF. Both come from the same source.</h3>
<div class="acts" style="display:flex;gap:10px;flex-wrap:wrap">{'<a class="btn" href="' + PDF_NAME + '" download>Download PDF</a>' if has_pdf else ''}<a class="btn" href="ch22.html">Go to the exercises</a></div></div>
<div class="r"><div><small>Units</small>SI first, field units in brackets.</div><div><small>Volumes</small>P90 is the low estimate (exceedance).</div>
<div><small>Dates</small>Facts are dated “as of” their source.</div><div><small>Values</small>Worked examples use hypothetical values unless tagged.</div></div></div>
</section>
</main>""" + ending("ch01.html", "Start with chapter 1, then work through the exercises")
    (out / "index.html").write_text(restore_svg(landing), encoding="utf-8")
    sz = sum(f.stat().st_size for f in out.rglob("*") if f.is_file())
    print(f"HTML: {out} · {len(list(out.glob('*.html')))} pages · {sz/1e6:.1f} MB · {len(index_entries)} search entries")

build_html()
