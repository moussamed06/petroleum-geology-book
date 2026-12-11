# Kerogenix brand pieces shared by both editions (cover, mark, QR). Loaded by build.py.
import random, qrcode, base64, pathlib

BOOK_URL = "kerogenix.vercel.app/book"

def KMARK(w=32, ink="#f4f1ea", blue="#1f2bff", drop="#ff5600"):
    """The Kerogenix K: blue surface square, wellbore stem, dipping strata arm, sidetrack to an orange drop."""
    return f"""<svg viewBox="0 0 70 101" width="{w}" height="{w*101/70:.1f}" aria-hidden="true"><rect x="0" y="0" width="16" height="16" fill="{blue}"/>
<path d="M8 16 V92" stroke="{ink}" stroke-width="7" stroke-linecap="square" fill="none"/><path d="M20 50 L58 6" stroke="{ink}" stroke-width="5" stroke-linecap="square"/>
<path d="M20 37 L48 5" stroke="{ink}" stroke-width="2.4" stroke-linecap="square" opacity=".55"/><path d="M30 59 L64 20" stroke="{ink}" stroke-width="2.4" stroke-linecap="square" opacity=".55"/>
<path d="M11 50 C22 50 30 56 38 66 L50 80" stroke="{ink}" stroke-width="7" stroke-linecap="square" fill="none"/>
<path d="M60 74 C60 74 51 85 51 91 A9 9 0 0 0 69 91 C69 85 60 74 60 74 Z" fill="{drop}"/></svg>"""

def WORDMARK(size_pt=13, ink="#f4f1ea"):
    return f'<span class="kx-word" style="font:500 {size_pt}pt/1 var(--sans);letter-spacing:-.04em;color:{ink}">Kerogen<span style="color:#ff5600">ix</span></span>'

def QR_SVG(data="https://" + BOOK_URL + "/", fg="#f4f1ea"):
    q = qrcode.QRCode(border=0); q.add_data(data); q.make(fit=True); m = q.get_matrix(); n = len(m)
    cells = "".join(f'<rect x="{x}" y="{y}" width="1.02" height="1.02"/>' for y, row in enumerate(m) for x, v in enumerate(row) if v)
    return f'<svg viewBox="0 0 {n} {n}" aria-hidden="true"><g fill="{fg}">{cells}</g></svg>'

def STRATA_SVG(seed=7):
    """Cover artwork: dark strata in cross-section, an anticline holding a pitch-black oil layer with
    gold glints, and one lit well drilled from a lattice derrick into the crest."""
    rnd = random.Random(seed); W, H = 210, 150
    def curve(y0, amp):
        pts = []
        for i in range(0, 43):
            x = i * 5; bump = amp * 2.718 ** (-((x - 120) / 38) ** 2)
            pts.append((x, y0 - bump + rnd.uniform(-.25, .25)))
        return pts
    def path(top, bot):
        d = "M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in top) + " L" + " L".join(f"{x:.1f} {y:.1f}" for x, y in reversed(bot)) + " Z"
        return d
    out = []
    shades = ["#151517", "#101012", "#18181a", "#0e0e10", "#141416", "#111113", "#19191b", "#0f0f11", "#161618", "#121214"]
    tops = [curve(30 + i * 11, i * 3.1) for i in range(13)]
    tops[0] = [(x, 30) for x, _ in tops[0]]
    for i in range(12):
        out.append(f'<path d="{path(tops[i], tops[i+1])}" fill="{shades[i % len(shades)]}"/>')
        d = "M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in tops[i])
        out.append(f'<path d="{d}" fill="none" stroke="#f4f1ea" stroke-opacity="{.3 if i == 0 else .1}" stroke-width=".35"/>')
    # oil: pitch black lens in the crest of the reservoir layer, above a flat oil-water contact
    R = 6; top = tops[R]; bot = tops[R + 1]; owc = min(y for _, y in top) + 13
    lens_top = [(x, y) for x, y in top if y < owc]
    lens_bot = [(x, min(yb, owc)) for (x, y), (_, yb) in zip(top, bot) if y < owc]
    out.append(f'<path d="{path(lens_top, lens_bot)}" fill="#000"/>')
    d = "M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in lens_top)
    out.append(f'<path d="{d}" fill="none" stroke="#ffc882" stroke-opacity=".35" stroke-width=".3"/>')
    for x, y0 in lens_top:
        for _ in range(2):
            if rnd.random() < .5:
                gx = x + rnd.uniform(0, 5); gy = y0 + rnd.uniform(1, max(1.2, owc - y0 - 1))
                if gy < owc - .6:
                    out.append(f'<ellipse cx="{gx:.1f}" cy="{gy:.1f}" rx="{rnd.uniform(.5,1.6):.1f}" ry=".16" fill="#ffc882" opacity="{rnd.uniform(.3,.8):.2f}"/>')
    crest = min(top, key=lambda p: p[1]); wx = 120
    out.append(f'<g stroke="#f4f1ea" stroke-width=".45" fill="none" opacity=".85"><path d="M{wx-5} 30 L{wx} 8 L{wx+5} 30 M{wx-3.9} 25 L{wx+3.9} 25 M{wx-2.8} 20 L{wx+2.8} 20 M{wx-1.7} 15 L{wx+1.7} 15 M{wx-5} 30 L{wx+3.9} 25 L{wx-2.8} 20 L{wx+1.7} 15"/></g>')
    out.append(f'<line x1="{wx}" y1="30" x2="{wx}" y2="{crest[1]+3:.1f}" stroke="#ffc882" stroke-width="2.2" opacity=".12"/>')
    out.append(f'<line x1="{wx}" y1="30" x2="{wx}" y2="{crest[1]+3:.1f}" stroke="#f4f1ea" stroke-width=".6"/>')
    out.append(f'<rect x="{wx-2}" y="5" width="4" height="4" fill="#1f2bff"/>')
    return (f'<svg viewBox="0 0 {W} {H}" preserveAspectRatio="xMidYMax slice" aria-hidden="true">'
            '<defs><linearGradient id="oil" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#050505"/><stop offset=".5" stop-color="#000"/><stop offset="1" stop-color="#030303"/></linearGradient></defs>'
            "".join(out) + "</svg>")

_IMG = pathlib.Path(__file__).resolve().parent.parent / "themes" / "img"
def IMG(name):
    """An image from themes/img as a data URI, so both editions embed it without copying files."""
    data = (_IMG / name).read_bytes(); mime = "image/png" if name.endswith(".png") else "image/jpeg"
    return f"data:{mime};base64," + base64.b64encode(data).decode()

AUTHOR_BIO = ("Moussa Mohamed Sid’Ahmed is the founder of Kerogenix, the free guide for petroleum engineering students, "
              "and directed this textbook. He is based in Mauritania and is affiliated with the University of Nouakchott.")
