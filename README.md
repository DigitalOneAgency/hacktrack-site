# HackTrack

Public site files for https://hacktrack.com.au, served by GitHub Pages from the `main` branch.

Everything at the top level is generated. Do not edit it by hand.

- `tools/source-index.html` and `tools/source-feed.xml` are the source page and feed.
- `python3 tools/site.py tools/source-index.html tools/source-feed.xml .` rebuilds the home page, one page per incident, `feed.xml`, `sitemap.xml` and `robots.txt`. It needs Python 3 and Node.
- `og.png` (share image), `CNAME` and `.nojekyll` are static.
