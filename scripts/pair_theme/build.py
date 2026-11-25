#!/usr/bin/env python3
"""Assemble a site's static pages from this theme's partials and the site's pages/.

NDT4 requires the site header, footer, global menu and icon sprite in the markup
of every page. Each consuming repository keeps only its own pages/, data/ and
render.py; the chrome lives here once, so a change to the footer is one change
rather than one per repository.

Everything that differs between the sites is configuration, read from site.json
at the root of the consuming repository:

    {
      "name":      "<site name>",
      "tagline":   "<parent unit>",          // optional
      "email":     "<contact address>",
      "base":      "https://<host>/",
      "og_image":  "assets/.../share.webp",
      "breadcrumbs":   [{"name": "...", "url": "..."}],
      "nav":           [["index.html", "Home"]],
      "related_links": [{"name": "...", "url": "..."}]   // optional
    }

The consuming repository calls this through a short scripts/build_site.py shim,
so `python3 scripts/build_site.py` keeps working exactly as it did before.
"""
import datetime, html, json, os, sys


def esc(s):
    return html.escape(str(s), quote=True)


class Site:
    def __init__(self, root, theme):
        self.root, self.theme = root, theme
        with open(os.path.join(root, "site.json"), encoding="utf-8") as fh:
            cfg = json.load(fh)
        missing = [k for k in ("name", "email", "base", "og_image", "nav") if k not in cfg]
        if missing:
            sys.exit("site.json is missing: %s" % ", ".join(missing))
        self.cfg = cfg
        self.nav = [tuple(x) for x in cfg["nav"]]

    def P(self, *a):
        return os.path.join(self.root, *a)

    def read_theme(self, *a):
        with open(os.path.join(self.theme, *a), encoding="utf-8") as fh:
            return fh.read()

    # -- the bits the partials ask for -------------------------------------
    def tagline(self):
        t = self.cfg.get("tagline")
        return ('          <p class="site-tagline">%s</p>' % esc(t)) if t else ""

    def breadcrumbs(self):
        return "\n".join(
            '        <li><a href="%s">%s</a></li>' % (esc(b["url"]), esc(b["name"]))
            for b in self.cfg.get("breadcrumbs") or [])

    def related_links(self):
        links = self.cfg.get("related_links") or []
        if not links:
            return ""
        # .footer-org-links is the kit's own slot inside .footer-contacts, and
        # .footer-links carries its link treatment. No custom CSS.
        return ('        <nav class="footer-org-links" aria-label="Related sites">\n'
                '          <ul class="footer-links list-unstyled">\n'
                + "\n".join('            <li><a href="%s">%s</a></li>'
                            % (esc(l["url"]), esc(l["name"])) for l in links)
                + '\n          </ul>\n        </nav>\n')

    def nav_html(self, current, mobile=False, fixed=False):
        out = []
        for i, (href, label) in enumerate(self.nav):
            active = href == current
            if fixed:
                # The sticky bar repeats the primary links, so every id has to
                # differ from the one in the header above it.
                a = '<a href="%s"%s>%s</a>' % (
                    href, ' aria-current="page" class="current"' if active else "", label)
                out.append('            <li id="primary_fixed_%d"%s>%s</li>' % (
                    i, ' class="active"' if active else "", a))
            elif mobile:
                cls = []
                if i == 0:
                    cls.append("first")
                if i == len(self.nav) - 1:
                    cls.append("last")
                if active:
                    cls.append("active")
                a = '<a href="%s"%s>%s</a>' % (
                    href, ' aria-current="page" class="current"' if active else "", label)
                out.append('        <li%s>%s</li>' % (
                    ' class="%s"' % " ".join(cls) if cls else "", a))
            else:
                a = '<a href="%s"%s>%s</a>' % (
                    href, ' aria-current="page"' if active else "", label)
                out.append('              <li%s>%s</li>' % (
                    ' class="active"' if active else "", a))
        return "\n".join(out)

    def write_sitemap(self, urls):
        """A sitemap and robots.txt so crawlers (and the QA review) find every page."""
        today = datetime.date.today().isoformat()
        entries = "\n".join(
            "  <url><loc>%s</loc><lastmod>%s</lastmod></url>" % (u, today) for u in urls)
        with open(self.P("sitemap.xml"), "w", encoding="utf-8") as fh:
            fh.write('<?xml version="1.0" encoding="UTF-8"?>\n'
                     '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
                     "%s\n</urlset>\n" % entries)
        with open(self.P("robots.txt"), "w", encoding="utf-8") as fh:
            fh.write("User-agent: *\nAllow: /\nSitemap: %ssitemap.xml\n" % self.cfg["base"])


def main(root=None, theme=None, render=None):
    root = root or os.getcwd()
    theme = theme or os.environ.get("THEME_DIR") or os.path.join(root, ".theme")
    if not os.path.isdir(os.path.join(theme, "partials")):
        sys.exit("No theme at %s -- run scripts/fetch_theme.sh (or set THEME_DIR)." % theme)
    if render is None:
        import render                                  # the consuming repo's own
    site = Site(root, theme)
    cfg, BASE = site.cfg, site.cfg["base"]

    head = site.read_theme("partials", "head.html")
    sprite = site.read_theme("partials", "sprite.svg").strip()
    skiplinks = site.read_theme("partials", "skiplinks.html").strip()
    header = site.read_theme("partials", "header.html")
    footer = site.read_theme("partials", "footer.html")
    menu = site.read_theme("partials", "globalmenu.html")
    tail = site.read_theme("partials", "tail.html")
    year = str(datetime.date.today().year)

    header = (header.replace("{{SITE_NAME}}", esc(cfg["name"]))
                    .replace("{{SITE_TAGLINE}}", site.tagline()))
    footer = (footer.replace("{{BREADCRUMBS}}", site.breadcrumbs())
                    .replace("{{SITE_NAME}}", esc(cfg["name"]))
                    .replace("{{RELATED_LINKS}}", site.related_links())
                    .replace("{{SITE_EMAIL}}", esc(cfg["email"])))
    head = (head.replace("{{SITE_NAME}}", esc(cfg["name"]))
                .replace("{{OG_IMAGE}}", cfg["og_image"]))

    pages, built = [], []
    for name in sorted(os.listdir(site.P("pages"))):
        if not name.endswith(".html"):
            continue
        with open(site.P("pages", name), encoding="utf-8") as fh:
            raw = fh.read()
        try:
            fm_raw, body = raw.split("\n---\n", 1)
            fm = json.loads(fm_raw)
        except Exception as exc:
            sys.exit("pages/%s: bad front matter (%s)" % (name, exc))

        canonical = BASE if name == "index.html" else BASE + name
        page = (
            head.replace("{{TITLE}}", fm["title"])
                .replace("{{DESCRIPTION}}", render.expand(fm["description"]))
                .replace("{{CANONICAL}}", canonical)
                .replace("{{BASE}}", BASE)
            + sprite + "\n"
            + skiplinks + "\n"
            + '<div class="%s" id="wrapper">\n' % fm.get(
                "wrapper", "wrapper page--full-width nav-top--false")
            + header.replace("{{NAV}}", site.nav_html(name))
                    .replace("{{NAVFIXED}}", site.nav_html(name, fixed=True)) + "\n"
            + render.expand(body.strip()) + "\n"
            + footer.replace("{{YEAR}}", year) + "\n"
            + "</div><!-- .wrapper -->\n"
            + menu.replace("{{MOBILENAV}}", site.nav_html(name, mobile=True)) + "\n"
            + tail.replace("{{PAGESCRIPT}}", fm.get("script", ""))
        )
        with open(site.P(name), "w", encoding="utf-8") as fh:
            fh.write(page)
        built.append(name)
        if name != "404.html":
            pages.append(canonical)

    site.write_sitemap(pages)
    print("built: " + ", ".join(built))
