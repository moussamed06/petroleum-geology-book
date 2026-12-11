#!/usr/bin/env python3
"""
Build both editions from the single authoritative source in content/.

  python3 scripts/build.py            -> dist/pdf/*.pdf and dist/html/ (site)
  python3 scripts/build.py --html     -> HTML edition only
  python3 scripts/build.py --pdf      -> PDF edition only

Source of truth: content/book.json (metadata, order) + content/chapters/chNN.html (text, figures, TeX).
Nothing in dist/ is edited by hand.
"""
import sys as _sys, pathlib as _pl; _sys.path.insert(0, str(_pl.Path(__file__).resolve().parent)); from kerogenix_brand import KMARK, WORDMARK, QR_SVG, STRATA_SVG, BOOK_URL, IMG, AUTHOR_BIO
import json, re, sys, html, shutil, subprocess, hashlib, time, collections
from pathlib import Path
from bs4 import BeautifulSoup, NavigableString, Tag

ROOT = Path(__file__).resolve().parent.parent
CONTENT, THEMES, BUILD, DIST = ROOT / "content", ROOT / "themes", ROOT / "build", ROOT / "dist"
BOOK = json.loads((CONTENT / "book.json").read_text(encoding="utf-8"))
PDF_NAME = "Petroleum-Geology-Mineralogy-Petrography.pdf"
ARGS = set(sys.argv[1:])
DO_PDF = "--html" not in ARGS
DO_HTML = "--pdf" not in ARGS
BUILD.mkdir(exist_ok=True)
REPORT = collections.defaultdict(list)

def esc(s): return html.escape(s, quote=True)
def plain(s): return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s))).strip()
def two(n): return f"{n:02d}"

# ============================================================ 1. load + protect SVG
SVGS = {}
def protect_svg(text):
    def rep(m):
        k = f"\uE000SVG{len(SVGS)}\uE001"
        s = m.group(0)
        # paper-friendly figure grounds (legacy ivory/sand -> neutral); scientific colours untouched
        s = re.sub(r"#[fF]5[fF]1[eE]8\b", "#ffffff", s)
        s = re.sub(r"#[eE][cC][eE]6[dD]9\b", "#f3f2ee", s)
        SVGS[k] = s
        return k
    return re.sub(r"<svg\b.*?</svg>", rep, text, flags=re.S)

def restore_svg(text):
    return re.sub("\uE000SVG\\d+\uE001", lambda m: SVGS[m.group(0)], text)

CH = {}
for c in BOOK["chapters"]:
    raw = (CONTENT / "chapters" / f"{c['id']}.html").read_text(encoding="utf-8")
    CH[c["num"]] = {"meta": c, "raw": protect_svg(raw)}

# ============================================================ 2. equations: TeX -> SVG (MathJax, build time)
TEX_RE = re.compile(r"\$\$(.*?)\$\$", re.S)
def split_tag(tex):
    tex = html.unescape(tex).strip()
    m = re.search(r"\\tag\{([^}]*)\}", tex)
    tag = m.group(1) if m else None
    return re.sub(r"\\tag\{[^}]*\}", "", tex).strip(), tag

all_tex = sorted({split_tag(t)[0] for n in CH for t in TEX_RE.findall(CH[n]["raw"])})
mjson = BUILD / "math-untagged.json"
key = hashlib.sha1(json.dumps(all_tex).encode()).hexdigest()
if not mjson.exists() or json.loads(mjson.read_text()).get("_key") != key:
    (BUILD / "tex-untagged.json").write_text(json.dumps(all_tex))
    subprocess.run(["node", str(ROOT / "scripts/tex2svg.js"), str(BUILD / "tex-untagged.json"), str(BUILD / "math-out.json")],
                   check=True, env={"MJ_HOME": str(ROOT / "tools/node_modules"), "PATH": "/usr/bin:/usr/local/bin"})
    d = json.loads((BUILD / "math-out.json").read_text()); d["_key"] = key
    mjson.write_text(json.dumps(d))
MATH = json.loads(mjson.read_text())

def eq_html(tex_raw):
    tex, tag = split_tag(tex_raw)
    svg = MATH[tex]
    svg = svg.replace('role="img"', f'role="img" aria-label="{esc(tex)}"', 1)
    return svg, tag

# ============================================================ 3. structure, ids, registry
REG = {}   # id -> chapter num
def reg(id_, n):
    if id_ in REG and REG[id_] != n:
        REPORT["duplicate ids"].append(id_)
    REG[id_] = n

def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", plain(s).lower()).strip("-")[:48]

for n, ch in CH.items():
    soup = BeautifulSoup(ch["raw"], "html.parser")
    art = soup.find("article")
    ch["soup"] = soup
    # equations
    for div in art.select("div.eq"):
        m = div.select_one("div.m")
        src = m.decode_contents()
        tm = TEX_RE.search(src)
        if not tm:
            REPORT["equation without TeX"].append(f"ch{n}")
            continue
        svg, tag = eq_html(tm.group(1))
        m.clear()
        m.append(BeautifulSoup(svg, "html.parser"))
        if tag:
            div["id"] = f"eq-{tag}"; reg(div["id"], n)
            no = soup.new_tag("span", attrs={"class": "eqno"}); no.string = f"({tag})"
            div.append(no)
        div["class"] = ["eq"]
    # sections
    secs = []
    for h in art.select("div.chapter-body h2, div.chapter-body h3"):
        num = h.select_one("span.n")
        if num and re.fullmatch(r"\d+(\.\d+)+", num.get_text(strip=True)):
            hid = "s" + num.get_text(strip=True)
        elif num:   # e.g. 22.A1
            hid = "x" + num.get_text(strip=True)
        else:
            hid = h.get("id") or f"c{n}-{slug(h.get_text())}"
            if hid in REG:
                hid = f"{hid}-{len(REG)}"
        h["id"] = hid; reg(hid, n)
        if h.name == "h2":
            title = h.get_text(" ", strip=True)
            if num:
                title = title[len(num.get_text(strip=True)):].strip()
            secs.append({"id": hid, "n": num.get_text(strip=True) if num else "", "t": title, "level": 2})
        elif num:
            secs.append({"id": hid, "n": num.get_text(strip=True), "t": h.get_text(" ", strip=True)[len(num.get_text(strip=True)):].strip(), "level": 3})
    ch["sections"] = secs
    # figures, tables, panels
    for fig in art.select("figure"):
        no = fig.select_one("figcaption span.no")
        if no:
            fid = "fig-" + no.get_text(strip=True).replace("Fig.", "").strip()
            fig["id"] = fid; reg(fid, n)
    cap = art.select_one("header.opener p.cap span.no")
    if cap:
        ch["opener_fig_id"] = "fig-" + cap.get_text(strip=True).replace("Fig.", "").strip()
        reg(ch["opener_fig_id"], n)
    for t in art.select("div.tbl"):
        no = t.select_one("p.tcap span.no")
        if no:
            t["id"] = "tab-" + no.get_text(strip=True).replace("Table", "").strip(); reg(t["id"], n)
        tab = t.find("table")
        if tab is not None:
            row = tab.find("tr")
            tab["data-cols"] = str(sum(int(c.get("colspan", 1)) for c in row.find_all(["th", "td"]))) if row else "0"
        if tab is not None and "stack" in (tab.get("class") or []):
            tab["class"] = [c for c in tab["class"] if c != "stack"] + ["data"]
    for p in art.select("div.panel"):
        lbl = p.select_one("span.lbl")
        if not lbl: continue
        m = re.match(r"(Worked Example|Definition|Box)\s+(\d+\.\d+)", lbl.get_text(" ", strip=True))
        if m:
            pre = {"Worked Example": "we", "Definition": "def", "Box": "box"}[m.group(1)]
            p["id"] = f"{pre}-{m.group(2)}"; reg(p["id"], n)
    # reference lists
    for h in art.select("h2.sec"):
        if h.get_text(strip=True).lower().startswith(("references", "sources")):
            sib = h.find_next_sibling()
            while sib is not None and sib.name != "h2":
                if sib.name in ("ul", "ol", "p"):
                    sib["class"] = (sib.get("class") or []) + ["refs-item"] if sib.name == "p" else (sib.get("class") or []) + ["refs"]
                sib = sib.find_next_sibling()
    reg(f"ch{two(n)}", n)

# numbering consistency (QA)
for n, ch in CH.items():
    art = ch["soup"].find("article")
    for kind, sel, rx in (("figure", "figcaption span.no", r"Fig\.\s*(\d+)\.(\d+)"), ("table", "p.tcap span.no", r"Table\s*(\d+)\.(\d+)")):
        nums = []
        for el in art.select(sel):
            m = re.search(rx, el.get_text())
            if not m:
                REPORT[f"{kind} label not parsed"].append(el.get_text()); continue
            if int(m.group(1)) != n:
                REPORT[f"{kind} number outside its chapter"].append(f"ch{n}: {el.get_text()}")
            nums.append(int(m.group(2)))
        if len(nums) != len(set(nums)):
            REPORT[f"duplicate {kind} numbers"].append(f"ch{n}: {nums}")
        if nums and sorted(nums) != list(range(min(nums), min(nums) + len(nums))):
            REPORT[f"{kind} numbering gaps"].append(f"ch{n}: {nums}")
        if nums != sorted(nums):
            REPORT[f"{kind} numbers out of reading order"].append(f"ch{n}: {nums}")

# ============================================================ 4. cross-references
XREF = [
    (re.compile(r"\b(?:Figures?|Figs?\.)\s+(\d{1,2}\.\d{1,2})\b(?!\.\d)"), "fig-{}"),
    (re.compile(r"\bTables?\s+(\d{1,2}\.\d{1,2})\b(?!\.\d)"), "tab-{}"),
    (re.compile(r"\b(?:Equations?|Eqs?\.?)\s+\((\d{1,2}\.\d{1,2})\)"), "eq-{}"),
    (re.compile(r"\bWorked Examples?\s+(\d{1,2}\.\d{1,2})\b"), "we-{}"),
    (re.compile(r"\bDefinition\s+(\d{1,2}\.\d{1,2})\b"), "def-{}"),
    (re.compile(r"\bBox\s+(\d{1,2}\.\d{1,2})\b"), "box-{}"),
    (re.compile(r"\bSections?\s+(\d{1,2}\.\d{1,2}(?:\.\d{1,2})?)\b(?!\.\d)"), "s{}"),
    (re.compile(r"\b(?:Chapters?|Ch\.)\s+(\d{1,2})\b(?![.,]\d)"), "chNN"),
]
SKIP_PARENTS = {"a", "h1", "h2", "h3", "script", "style", "svg"}
def skip_node(node):
    for p in node.parents:
        if p.name in SKIP_PARENTS: return True
        cls = p.get("class") or []
        if any(c in cls for c in ("no", "n", "lbl", "eqno", "gref", "tag", "ev")): return True
    return False

def linkify(soup, n, href_for):
    stats = collections.Counter()
    art = soup.find("article")
    for node in list(art.find_all(string=True)):
        if not isinstance(node, NavigableString) or "\uE000" in node or skip_node(node):
            continue
        text = str(node)
        spans = []
        for rx, pat in XREF:
            for m in rx.finditer(text):
                num = m.group(1)
                tid = f"ch{int(num):02d}" if pat == "chNN" else pat.format(num)
                if tid in REG:
                    spans.append((m.start(), m.end(), tid))
                    stats["resolved"] += 1
                else:
                    stats["unresolved"] += 1
                    REPORT["unresolved cross-references"].append(f"ch{n}: '{m.group(0)}'")
        if not spans: continue
        spans.sort(); merged = []; last = -1
        for s in spans:
            if s[0] >= last:
                merged.append(s); last = s[1]
        frag = []; pos = 0
        for s, e, tid in merged:
            frag.append(html.escape(text[pos:s], quote=False))
            frag.append(f'<a class="xref" href="{href_for(tid, n)}">{html.escape(text[s:e], quote=False)}</a>')
            pos = e
        frag.append(html.escape(text[pos:], quote=False))
        node.replace_with(BeautifulSoup("".join(frag), "html.parser"))
    return stats

# ============================================================ 5. shared fragments
def chapter_label(n):
    return "Exercises" if n == 22 else "Glossary" if n == 23 else f"Chapter {n}"

def opener_parts(n, ch):
    """Return dict of opener pieces (strings) from the source header."""
    hdr = ch["soup"].find("header", class_="opener")
    out = {"fig": "", "tag": "", "cap": "", "intro": "", "toc": ""}
    if hdr is None: return out
    fig = hdr.select_one("div.op-fig")
    if fig:
        t = fig.select_one("span.tag")
        out["tag"] = str(t) if t else ""
        if t: t.extract()
        out["fig"] = fig.decode_contents()
    cap = hdr.select_one("p.cap")
    out["cap"] = str(cap) if cap else ""
    intro = hdr.select_one("div.op-intro")
    out["intro"] = str(intro) if intro else ""
    toc = hdr.select_one("ol.op-toc")
    out["toc"] = str(toc) if toc else ""
    return out

def body_html(ch):
    b = ch["soup"].select_one("div.chapter-body")
    return b.decode_contents()

def count_stats():
    s = collections.Counter()
    for n, ch in CH.items():
        a = ch["soup"].find("article")
        s["figures"] += len(a.select("figure"))
        s["tables"] += len(a.select("div.tbl"))
        s["equations"] += len(a.select("div.eq"))
        s["worked"] += len(a.select("div.panel.we"))
        s["definitions"] += len(a.select("div.panel.def"))
        s["cases"] += len(a.select("section.case"))
        if n == 22: s["questions"] = len(a.select("ol.qs2 > li")) + len(a.select("h3.sub"))
        if n == 23: s["glossary"] = len(a.select("dl.glossary .gl"))
    return s
STATS = count_stats()

# ============================================================ 6. PDF edition
def build_pdf():
    from playwright.sync_api import sync_playwright
    out = DIST / "pdf"; out.mkdir(parents=True, exist_ok=True)
    work = BUILD / "print";
    if work.exists(): shutil.rmtree(work)
    work.mkdir(parents=True)
    shutil.copytree(THEMES / "fonts", work / "fonts")
    soups = {}
    for n, ch in CH.items():
        s = BeautifulSoup(str(ch["soup"]), "html.parser")
        linkify(s, n, lambda tid, cur: f"#{tid}")
        soups[n] = s

    def page_rules():
        r = []
        title = BOOK["title"]
        for c in BOOK["chapters"]:
            n = c["num"]; lab = f"{two(n)} · {c['title']}" if n <= 21 else c["title"]
            r.append(f'@page c{two(n)} {{ @top-right {{ content: "{esc(lab)}"; font: 500 6.8pt/1 "IBM Plex Mono",monospace; letter-spacing:.04em; text-transform:uppercase; color:#5e5e5e; vertical-align:bottom; padding-bottom:4mm }} '
                     f'@top-left {{ content: "{esc(title)}"; font: 400 6.8pt/1 "Inter",sans-serif; color:#8a8a8a; vertical-align:bottom; padding-bottom:4mm }} }}')
            r.append(f'@page c{two(n)}:left {{ @top-left {{ content: "{esc(lab)}"; font: 500 6.8pt/1 "IBM Plex Mono",monospace; letter-spacing:.04em; text-transform:uppercase; color:#5e5e5e }} '
                     f'@top-right {{ content: "{esc(title)}"; font: 400 6.8pt/1 "Inter",sans-serif; color:#8a8a8a }} }}')
            r.append(f".chapter.c{two(n)} > .chapter-body{{page:c{two(n)}}}")
        return "\n".join(r)

    def toc_html(pages):
        parts = []
        for part in BOOK["parts"]:
            parts.append(f'<div class="part">{esc(part["label"])}</div>')
            for n in part["chapters"]:
                c = CH[n]["meta"]
                pid = f"ch{two(n)}"
                parts.append(f'<div class="tch"><span class="no">{two(n)}</span><a href="#{pid}">{esc(c["title"])}</a>'
                             f'<span class="pg">{pages.get(pid, "000")}</span></div>')
                for s in CH[n]["sections"]:
                    if s["level"] == 2 and s["n"]:
                        parts.append(f'<div class="tsec"><span class="n">{esc(s["n"])}</span><a href="#{s["id"]}">{esc(s["t"])}</a>'
                                     f'<span class="pg">{pages.get(s["id"], "000")}</span></div>')
        return "\n".join(parts)

    def chapter_block(n):
        ch = CH[n]; c = ch["meta"]; s = soups[n]
        op = opener_parts(n, {"soup": BeautifulSoup(str(s), "html.parser")})
        head = (f'<div class="op-head"><div class="lab"><b>{esc(chapter_label(n))}</b><br>{esc(c["part"])}</div>'
                f'<div class="op-num">{two(n)}</div></div>'
                f'<h1 class="ch-title">{esc(c["title"])}</h1>'
                + (f'<p class="op-deck">{c["deck"]}</p>' if c.get("deck") else ""))
        stage = ""
        if op["fig"]:
            stage = (f'<div class="stage" id="{ch.get("opener_fig_id","")}"><div class="plate">{op["fig"]}</div>'
                     f'<div class="tagpos">{op["tag"]}</div></div>{op["cap"]}')
        opener = f'<header class="opener" id="ch{two(n)}">{head}{stage}{op["intro"]}{op["toc"]}</header>'
        body = s.select_one("div.chapter-body").decode_contents()
        return f'<section class="chapter c{two(n)} ch{n}">{opener}<div class="chapter-body">{body}</div></section>'

    css = (THEMES / "fonts.css").read_text() + "\n" + (THEMES / "print.css").read_text() + "\n" + page_rules()

    def assemble(pages):
        b = BOOK
        cover_svg = SVGS_OPENER_FIRST()
        front = f"""
<section class="cover"><div class="art">{STRATA_SVG()}</div>
<div class="top"><span class="kx">{KMARK(22)}{WORDMARK(15)}</span><span>{esc(b['edition'])} · {esc(b['date'])}</span></div>
<div class="titles"><div class="kick">A Kerogenix textbook · University edition</div><div class="h1">Petroleum Geology,<br>Mineralogy and <span>Petrography</span></div><p class="sub">An integrated university textbook, from source rock to reservoir and from prospect to well.</p></div>
<div class="foot"><div class="whobox"><img class="uni" src="{IMG('uni-nouakchott.jpg')}" alt="University of Nouakchott"><div class="who">{esc(b['author'])}<span>{esc(b['author_role'])}<br>{esc(b.get('affiliation',''))}</span></div></div><div class="ed">21 chapters · exercises · glossary<br>Chinguetti · GTA · Brent · Forties · Johan Sverdrup</div></div>
<div class="ribbon"><span>{BOOK_URL}</span><span class="tl">Every drop has a story. Learn to read it.</span><span class="qr">{QR_SVG()}</span></div></section>
<section class="titlepage"><div><div class="kx-tp">{KMARK(16, ink="#0b0b0c", blue="#0007cb")}{WORDMARK(11, ink="#0b0b0c")}</div><div class="kicker">A Kerogenix textbook · {esc(b['edition'])}</div><h1>{esc(b['title'])}</h1><p class="sub">{esc(b['subtitle'])}</p><div class="rule"></div>
<div class="who">{esc(b['author'])}<span>{esc(b['author_role'])}</span></div></div>
<div class="tp-foot"><img class="uni" src="{IMG('uni-nouakchott.jpg')}" alt="University of Nouakchott"><div class="ed">{esc(b.get('affiliation',''))}<br>{esc(b['date'])}</div></div></section>
<section class="front about"><h1 class="fm" id="about-the-author">About the author</h1><div class="about-grid"><img class="portrait" src="{IMG('author.jpg')}" alt="Portrait of {esc(b['author'])}">
<div><p class="name">{esc(b['author'])}</p><p class="role">{esc(b['author_role'])} · {esc(b.get('affiliation',''))}</p><p>{esc(AUTHOR_BIO)}</p>
<div class="about-logos"><img src="{IMG('uni-nouakchott.jpg')}" alt="University of Nouakchott"><span>{KMARK(14, ink="#0b0b0c", blue="#0007cb")}{WORDMARK(11, ink="#0b0b0c")}</span></div></div></div></section>
{IMPRINT_HTML()}
<section class="front"><h1 class="fm" id="contents">Contents</h1><div class="toc">{toc_html(pages)}</div></section>
{HOWTO_HTML()}
"""
        chapters = "\n".join(chapter_block(n) for n in sorted(CH))
        back = COLOPHON_HTML()
        doc = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>{esc(b['title'])}</title>
<meta name="author" content="{esc(b['author'])}"><style>{css}</style></head><body>{front}{chapters}{back}</body></html>"""
        return restore_svg(doc)

    def render(doc, path):
        p = work / "book.html"; p.write_text(doc, encoding="utf-8")
        with sync_playwright() as pw:
            br = pw.chromium.launch()
            pg = br.new_page(); pg.set_default_timeout(0)
            pg.goto(p.as_uri(), wait_until="load", timeout=600000)
            pg.evaluate("document.fonts.ready")
            pg.pdf(path=str(path), prefer_css_page_size=True, print_background=True, outline=True, tagged=True)
            br.close()

    def outline_pages(pdf):
        import pypdf
        r = pypdf.PdfReader(str(pdf))
        res = []
        def walk(items):
            for it in items:
                if isinstance(it, list): walk(it)
                else: res.append((it.title, r.get_destination_page_number(it) + 1))
        walk(r.outline)
        return res, len(r.pages)

    # heading order in the document (must match outline order)
    def heading_ids(doc):
        s = BeautifulSoup(doc, "html.parser")
        return [(h.get("id"), h.get_text(" ", strip=True)) for h in s.find_all(["h1", "h2", "h3", "h4", "h5", "h6"])]

    t0 = time.time()
    doc1 = assemble({})
    p1 = work / "pass1.pdf"
    render(doc1, p1)
    ol, npages = outline_pages(p1)
    hids = heading_ids(doc1)
    pages = {}
    if len(ol) != len(hids):
        REPORT["outline/heading mismatch"].append(f"{len(ol)} outline vs {len(hids)} headings")
    for (hid, htxt), (otitle, pg) in zip(hids, ol):
        if hid: pages[hid] = pg
    # chapter page = page of its h1 (inside header id=chNN): map from h1 ids
    s1 = BeautifulSoup(doc1, "html.parser")
    for hdr in s1.select("header.opener"):
        h1 = hdr.find("h1")
        idx = [i for i, (hid, t) in enumerate(hids) if t == h1.get_text(" ", strip=True)]
        if idx: pages[hdr["id"]] = ol[idx[0]][1] if idx[0] < len(ol) else "?"
    doc2 = assemble(pages)
    final = out / PDF_NAME
    p2 = work / "pass2.pdf"
    render(doc2, p2)
    ol2, npages2 = outline_pages(p2)
    if npages2 != npages or [x[1] for x in ol2] != [x[1] for x in ol]:
        REPORT["pagination changed between passes"].append(f"{npages}->{npages2}")
        pages2 = {}
        for (hid, htxt), (otitle, pg) in zip(hids, ol2):
            if hid: pages2[hid] = pg
        for hdr in s1.select("header.opener"):
            pages2[hdr["id"]] = pages.get(hdr["id"])
        doc2 = assemble(pages2); render(doc2, p2)
    # metadata + compact bookmarks (chapters > sections; subsections kept)
    import pypdf
    r = pypdf.PdfReader(str(p2)); w = pypdf.PdfWriter(clone_from=r)
    w.add_metadata({"/Title": BOOK["title"], "/Subject": BOOK["subtitle"], "/Author": BOOK["author"],
                    "/Creator": "pgmp build (shared source -> Chromium)", "/Keywords": "petroleum geology; mineralogy; petrography; textbook"})
    w.page_mode = "/UseOutlines"
    # bookmark titles: Chromium drops spaces at line breaks; rewrite from the heading texts (same order)
    from pypdf.generic import NameObject, TextStringObject
    s2 = BeautifulSoup(doc2, "html.parser")
    titles = []
    for h in s2.find_all(["h1", "h2", "h3", "h4", "h5", "h6"]):
        t = re.sub(r"\s+", " ", h.get_text(" ", strip=True))
        hdr = h.find_parent("header", class_="opener")
        if h.name == "h1" and hdr is not None:
            n = int(hdr["id"][2:]); t = (f"Chapter {n} · " if n <= 21 else f"{n} · ") + t
        titles.append(t)
    def walk_ol(node, acc):
        while node is not None:
            node = node.get_object(); acc.append(node)
            if "/First" in node: walk_ol(node["/First"], acc)
            node = node.get("/Next")
        return acc
    root_ol = w._root_object.get("/Outlines")
    items = walk_ol(root_ol.get_object()["/First"], []) if root_ol is not None else []
    if len(items) == len(titles):
        for it, t in zip(items, titles):
            it[NameObject("/Title")] = TextStringObject(t)
        # collapse subsection levels so the panel opens on chapters
        for it in items:
            if "/Count" in it and int(it["/Count"]) > 0: it[NameObject("/Count")] = type(it["/Count"])(-abs(int(it["/Count"])))
    else:
        REPORT["bookmark title rewrite skipped"].append(f"{len(items)} items vs {len(titles)} headings")
    tmp = work / "final-uncompressed.pdf"
    with open(tmp, "wb") as f: w.write(f)
    if final.exists(): final.unlink()
    if shutil.which("qpdf"): subprocess.run(["qpdf", "--object-streams=generate", "--compress-streams=y", "--recompress-flate", "--compression-level=9",
                    str(tmp), str(final)], check=False)
    if not final.exists():
        try:
            import pikepdf  # same compression as qpdf when the qpdf CLI is not installed
            with pikepdf.open(tmp) as pdf:
                pdf.save(final, object_stream_mode=pikepdf.ObjectStreamMode.generate, compress_streams=True, recompress_flate=True)
        except ImportError:
            shutil.copy(tmp, final)
    (work / "book-print.html").write_text(doc2, encoding="utf-8")
    json.dump({"pages": npages2, "toc_pages": pages}, open(BUILD / "pdf-pages.json", "w"), indent=1)
    print(f"PDF: {final} · {npages2} pages · {time.time()-t0:.0f}s")

def SVGS_OPENER_FIRST():
    # cover artwork: the Chapter 1 schematic (original, anticlinal trap), shown inside the orange stage
    s = CH[1]["soup"].select_one("header.opener div.op-fig")
    m = re.search("\uE000SVG\\d+\uE001", str(s))
    return m.group(0) if m else ""

SOURCE_KEY = [
    ("[P]", "Peer-reviewed primary paper"), ("[R]", "Review paper, book or handbook"),
    ("[G]", "Geological survey or institutional report"), ("[I]", "Institutional or regulator data and web pages"),
    ("[O]", "Operator publication"), ("[C]", "Conference paper or abstract"), ("[S]", "Secondary source or trade press"),
    ("[K]", "Standard textbook knowledge, not tied to a single cited source"), ("[CALC]", "Calculated in this book"),
    ("S01, C10-01", "Source numbers in the chapter's own source list"),
]
EVIDENCE_KEY = [
    ("OBS", "Observation reported in the source"), ("INT", "Interpretation (the source's or this book's)"),
    ("OP", "Operator statement, dated"), ("REG", "Regulator or official record"),
]
PROV_KEY = [
    ("Original · Conceptual", "Drawn for this book from concepts in the cited literature; no published figure copied"),
    ("Hypothetical · Educational", "Invented teaching values; not field data"),
    ("Data · Real", "Published values re-plotted for this book; units and categories as published"),
    ("Adapted · After …", "Redrawn after the named source, which is credited in the caption"),
]

def IMPRINT_HTML():
    b = BOOK
    return f"""<section class="front"><h1 class="fm" id="publication">Publication information</h1><div class="imprint">
<p><strong>{esc(b['title'])}</strong><br>{esc(b['subtitle'])}</p>
<p>{esc(b['edition'])}, {esc(b['date'])}. {esc(b['author_role'])}: {esc(b['author'])}.</p>
<h3>Scope</h3><p>Twenty-one chapters cover petroleum geology from the composition and origin of petroleum, sedimentary basins, source rocks and maturation, through reservoir rocks, facies, stratigraphy, traps, migration and geochemistry, to exploration, seismic interpretation, prospect evaluation, well preparation, drilling, mud logging, sampling and rock description, well logs, reporting and HSE, ending with integrated case studies. Chapter 22 gathers the review questions and answer keys; Chapter 23 is the English–French glossary.</p>
<h3>Editions</h3><p>This print edition and the digital (HTML) edition are generated from one shared source text. Corrections are made once, in the source, and both editions are rebuilt from it.</p>
<h3>Figures</h3><p>Every figure carries a provenance tag. Original and hypothetical figures were drawn for this book. Figures marked <em>Data · Real</em> re-plot published values and credit their sources; no published figure is reproduced. Values marked hypothetical are invented for teaching and are not field data.</p>
<h3>Units and conventions</h3><p>SI units are given first, with field units in brackets. Probabilistic volumes follow the exceedance convention: P90 is the low estimate. Dated facts are given “as of” the date of their source.</p>
<h3>Typography</h3><p>Set in the Kerogenix typefaces: Source Serif 4 for text, Inter for headings, Cormorant Garamond for display lines and IBM Plex Mono for labels (all SIL Open Font License), with Noto Sans Greek and DejaVu Sans for Greek letters and symbols. Equations typeset with MathJax.</p>
<h3>Disclaimer</h3><p>Worked examples and exercises use hypothetical values unless stated otherwise. Operational, safety and regulatory statements describe the cited documents at their stated dates; readers must follow current regulations, standards and operator procedures.</p>
</div></section>"""

def HOWTO_HTML():
    rows = lambda key: "".join(f"<tr><td>{esc(a)}</td><td>{esc(b)}</td></tr>" for a, b in key)
    return f"""<section class="front"><h1 class="fm" id="how-to-use">How to use this book</h1><div class="imprint">
<p>Each chapter opens with its scope, learning objectives and section list, and closes with a summary, connections to other chapters, review questions at three levels and references. Key terms are listed in the margin with their French equivalents. Worked examples are numbered within each chapter, as are figures, tables and equations; cross-references in the text are live links in both editions.</p>
<h3>Evidence tags on case-study facts</h3><table class="keytable">{rows(EVIDENCE_KEY)}</table>
<h3>Source-type codes in citations</h3><table class="keytable">{rows(SOURCE_KEY)}</table>
<h3>Figure provenance tags</h3><table class="keytable">{rows(PROV_KEY)}</table>
<h3>Case studies</h3><p>Chinguetti (offshore Mauritania) is the principal case; Greater Tortue Ahmeyim (Mauritania–Senegal) is the regional gas case; Brent is the main North Sea comparison, with Forties and Johan Sverdrup as supporting cases. Chapter 21 integrates them.</p>
</div></section>"""

def COLOPHON_HTML():
    return f"""<section class="colophon"><div class="ribbon">Read it, test it, then take it to the well</div>
<div class="mark">{KMARK(26, ink="#0b0b0c", blue="#0007cb")}</div><p>Published free by Kerogenix · {BOOK_URL}</p><p>{esc(BOOK['title'])} · {esc(BOOK['edition'])} · {esc(BOOK['date'])}</p>
<p>Built from the shared source text: {STATS['figures']} numbered figures, {STATS['tables']} tables, {STATS['equations']} equations and {STATS['worked']} worked examples.</p></section>"""

EMBLEM_SVG = """<svg class="mark" viewBox="0 0 176 121" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">
<defs><clipPath id="emc"><path d="M58 30 L132 22 Q140 21 141 29 L146 82 Q147 90 139 91 L64 99 Q56 100 55 92 L50 39 Q49 31 58 30Z"/></clipPath>
<linearGradient id="emg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#ff9b51"/><stop offset="1" stop-color="#ff6c02"/></linearGradient></defs>
<path d="M58 30 L132 22 Q140 21 141 29 L146 82 Q147 90 139 91 L64 99 Q56 100 55 92 L50 39 Q49 31 58 30Z" fill="#0c0c0c"/>
<g clip-path="url(#emc)" stroke="#3a2412" stroke-width="1.2">""" + "".join(f'<line x1="{x}" y1="10" x2="{x-60}" y2="110"/>' for x in range(60, 230, 7)) + """</g>
<path d="M58 30 L132 22 Q140 21 141 29 L146 82 Q147 90 139 91 L64 99 Q56 100 55 92 L50 39 Q49 31 58 30Z" fill="none" stroke="url(#emg)" stroke-width="2.4"/>
<path d="M62 36 L128 29 Q134 28.5 134.6 34.5 L138.6 80 Q139 86 133 86.6 L68 93 Q62 93.6 61.4 87.6 L57.4 42 Q57 36.5 62 36Z" fill="none" stroke="#ff9b51" stroke-width=".9" opacity=".75"/>
<path d="M58 30 L132 22 Q140 21 141 29" fill="none" stroke="#ffe2cc" stroke-width="1.4" opacity=".9"/>
<text x="98" y="68" text-anchor="middle" font-family="Inter, sans-serif" font-weight="600" font-size="24" letter-spacing="-1.2" fill="#ff9b51" transform="rotate(-5 98 64)">PG</text>
</svg>"""

if __name__ == "__main__" and DO_PDF:
    build_pdf()

# ============================================================ 7. HTML edition
exec((ROOT / "scripts" / "build_html.py").read_text(encoding="utf-8")) if DO_HTML else None

# ============================================================ 8. report
rep = {k: v for k, v in REPORT.items()}
(BUILD / "build-report.json").write_text(json.dumps(rep, indent=1, ensure_ascii=False))
print("build report:", {k: len(v) for k, v in rep.items()})
