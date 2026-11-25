# pair-theme

The shared Notre Dame Web Theme (NDT4) chrome for the `nd-pair` sites.

Extracted from **`nd-pair/correll`**, which is the layout Notre Dame Creative
approved and gave a subdomain in October 2026. That repository is the reference:
changes to the chrome are made here, proven against `correll` first, and only
then taken up by the others. Nothing in here should drift from what was
approved.

## What lives here

```
partials/    head, skiplinks, header, globalmenu, footer, tail, sprite.svg
scripts/
  pair_theme/build.py   the builder: partials + a site's pages/ -> static pages
  a11y_check.js         axe plus per-glyph pixel contrast over photographs
.github/actions/
  a11y/                 install the checker and sweep a staged site
  commit-refresh/       commit a crawl and the pages built from it, and push
```

## What stays in each site

`pages/`, `data/`, `assets/`, `render.py`, `styles.css`, the crawl scripts, the
workflows, `CNAME` — and `site.json`, which is everything the chrome needs to
know about the site:

```json
{
  "name": "Correll Laboratory",
  "tagline": "Aerospace and Mechanical Engineering",
  "email": "<contact address>",
  "base": "https://correlllab.nd.edu/",
  "og_image": "assets/hero/battery.webp",
  "breadcrumbs": [{ "name": "College of Engineering", "url": "https://engineering.nd.edu/" }],
  "nav": [["index.html", "Home"], ["people.html", "People"]],
  "related_links": [{ "name": "iNDustry Labs", "url": "https://industrylabs.nd.edu/" }]
}
```

`tagline` and `related_links` are optional; omit them and the markup they fill
is simply absent.

## How a site consumes it

`theme.lock` pins a tag. `scripts/fetch_theme.sh` unpacks that tag into
`.theme/`, which is gitignored, and CI runs it straight after checkout.
`scripts/build_site.py` in the site is a shim, so `python3 scripts/build_site.py`
still means what it always meant.

A pinned tarball rather than a submodule: the bump is a one-line diff you can
read in review, clones and CI checkouts need no `--recursive`, and a build is
reproducible from the lock file alone.

To work on the theme and a site together, point the build at a local checkout:

```bash
THEME_DIR=../pair-theme python3 scripts/build_site.py
```

## Changing the chrome

1. Change it here.
2. Build `correll` against the checkout with `THEME_DIR` and diff the output.
   A chrome change that is meant to be invisible must produce byte-identical
   pages; that diff is the test.
3. Tag, then bump `theme.lock` in each site, one at a time.

## Not in v1.0.0

`styles.css` is still per-site. The six publication-list rules that `correll`
and `web` share, and the person-card avatar spacer, belong here eventually — but
v1.0.0 was proven by rebuilding `correll` and getting byte-identical pages, and
moving CSS would have put that proof out of reach. It is the obvious v1.1.0.
