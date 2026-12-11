# Petroleum Geology, Mineralogy and Petrography

An integrated university textbook in two editions, a print PDF and a website, built from one shared source.

- **Website:** `site/` (served as is; see *Deploying* below)
- **Print edition:** `site/Petroleum-Geology-Mineralogy-Petrography.pdf` (A4, 504 pages)
- **Production and QA report:** `reports/production-and-QA-report.md`

## Repository layout

```
content/          THE MANUSCRIPT: edit here, nowhere else
  book.json       title, author, edition, part and chapter order, chapter titles and decks
  chapters/       ch01.html … ch23.html: text, figures (inline SVG), equations (TeX)
themes/           design only: print.css (PDF), web.css + web.js (website), fonts
scripts/          build.py (both editions), QA scripts, publish_site.sh,
                  01–05_*.py + make_source.sh: the one-time migration from the reviewed edition
site/             the built website that Vercel serves (generated; do not edit by hand)
legacy/           reviewed edition of 28 Nov 2026, kept unchanged for traceability
reports/          QA report, cleanup change log, register of removed verification flags
tools/            package.json for the Node build dependencies (Kerogenix fonts via Fontsource, MathJax)
vercel.json       serves site/ with no build step
```

## Deploying (Vercel)

Import this repository as a new Vercel project and click **Deploy**. `vercel.json` already tells
Vercel to serve `site/` with no install or build step. Every push to `main` redeploys.

## Changing the book

1. Edit `content/chapters/chNN.html` or `content/book.json`.
2. One-time setup:
   ```sh
   npm install --prefix tools
   pip install playwright pypdf beautifulsoup4 qrcode pikepdf && playwright install chromium
   ```
   The build also uses `qpdf` and Poppler (`pdftotext`, `pdffonts`) for compression and checks.
3. Rebuild, check and refresh the website folder:
   ```sh
   sh scripts/publish_site.sh
   ```
4. Commit and push; Vercel redeploys.

Both editions come from the same files, so a correction cannot reach one edition and not the other.
Numbers for figures, tables, equations and sections are read from the source, cross-references in the
text become links automatically, and the PDF contents page numbers are computed from the typeset pages.

Do **not** run `scripts/make_source.sh` after editing `content/`: it regenerates the source from the
legacy file and would discard your edits. It is kept so the migration can be audited.

## Kerogenix branding

Since December 2026 the book is published by [Kerogenix](https://kerogenix.vercel.app) and follows its brand book:
Ink and Bone colours with a rare Orange accent, Source Serif 4 for text, Inter for headings, Cormorant Garamond
for display lines and IBM Plex Mono for labels. The brand layer sits at the end of `themes/print.css` and
`themes/web.css`; the cover art, K logo and QR code come from `scripts/kerogenix_brand.py`. The website is also
published inside Kerogenix at `kerogenix.vercel.app/book/`.
