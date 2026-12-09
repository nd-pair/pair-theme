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
      "related_links": [{"name": "...", "url": "..."}],  // optional
      "home":      "../",                    // optional; where the site title and
                                             //   footer name link (default index.html)
      "logo":      {"sprite": "assets/logo.svg", "id": "logo-x",
                    "width": 256, "height": 60},  // optional; see below
      "gate":      true                      // optional; members' gate, see below
    }

Optional keys change nothing when absent: a site.json without them builds
byte-identical pages to v1.0.0.

"logo" switches the header to the kit's own With Logo layout
(webtheme.nd.edu, Collections / Site Header / With Logo): the approved unit
logo takes the site title's place, the academic mark moves to the right on the
same plane, and the two are never locked up -- which is what the University's
centres-and-institutes rules ask for. "sprite" is a file in the consuming repo
holding one <symbol id="..."> whose text is painted with var(--logo-text); the
site may set --logo-text in its styles.css, as the kit's own story does. A
"sprite" path missing from the site is looked up in the theme, which ships
assets/pair-logo.svg.

"gate" adds the members' gate (gate.js, shipped here) ahead of the site's
app.js, and copies gate.js to the site root. One session key for every gated
site, so a visitor who has answered it once is not asked again on the same
origin.

Front matter may also carry "nav_current" (which nav href is marked current,
for a page that is not itself in the nav), "head" / "body_start" (markup for
the end of <head> and the start of <body>), and "app": false to leave out the
site's app.js (for a page that loads its scripts in order through "script").

Other repositories (fcn, michiana-manufacturing) frame their own generated
pages with Site.frame(), so every PAIR page shares one header, nav and footer.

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
        self.home = cfg.get("home", "index.html")
        self._chrome = None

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

    def site_title(self):
        """The site title link's content: the name, or the approved logo."""
        logo = self.cfg.get("logo")
        if not logo:
            return esc(self.cfg["name"])
        return ('<svg width="%d" height="%d" aria-hidden="true"><use xlink:href="#%s"></use></svg>'
                '<span class="visually-hidden">%s</span>'
                % (logo["width"], logo["height"], esc(logo["id"]), esc(self.cfg["name"])))

    def logo_symbol(self):
        logo = self.cfg.get("logo")
        if not logo:
            return ""
        # The site's own file first, then the theme's (the PAIR logo ships here,
        # so the three PAIR sites cannot drift apart).
        path = self.P(logo["sprite"])
        if not os.path.exists(path):
            path = os.path.join(self.theme, logo["sprite"])
        with open(path, encoding="utf-8") as fh:
            sym = fh.read().strip()
        if 'id="%s"' % logo["id"] not in sym:
            sys.exit("%s has no <symbol id=\"%s\">" % (logo["sprite"], logo["id"]))
        return sym + "\n"

    def chrome(self):
        """The partials with everything site-wide already filled in."""
        if self._chrome:
            return self._chrome
        cfg = self.cfg
        c = {k: self.read_theme("partials", k + ".html")
             for k in ("head", "skiplinks", "header", "footer", "globalmenu", "tail")}
        c["sprite"] = (self.read_theme("partials", "sprite.svg").strip()
                       .replace("{{LOGO_SYMBOL}}", self.logo_symbol()))
        c["skiplinks"] = c["skiplinks"].strip()
        c["header"] = (c["header"].replace("{{SITE_TITLE}}", self.site_title())
                                  .replace("{{HEADER_GROUP}}", " header-group--logo" if cfg.get("logo") else "")
                                  .replace("{{HOME}}", esc(self.home))
                                  .replace("{{SITE_TAGLINE}}", self.tagline()))
        c["footer"] = (c["footer"].replace("{{BREADCRUMBS}}", self.breadcrumbs())
                                  .replace("{{SITE_NAME}}", esc(cfg["name"]))
                                  .replace("{{HOME}}", esc(self.home))
                                  .replace("{{RELATED_LINKS}}", self.related_links())
                                  .replace("{{SITE_EMAIL}}", esc(cfg["email"]))
                                  .replace("{{YEAR}}", str(datetime.date.today().year)))
        c["head"] = (c["head"].replace("{{SITE_NAME}}", esc(cfg["name"]))
                              .replace("{{OG_IMAGE}}", cfg["og_image"]))
        c["tail"] = c["tail"].replace(
            "{{GATE}}", '<script src="gate.js"></script>\n' if cfg.get("gate") else "")
        self._chrome = c
        return c

    def frame(self, name, fm, body):
        """One complete page: the chrome around a page's <main>.

        name  the output file name, used for the canonical URL and the current nav item
        fm    front matter: title, description, and optionally wrapper, script,
              nav_current, head, body_start, app
        body  the page's <main>, already expanded
        """
        c, BASE = self.chrome(), self.cfg["base"]
        canonical = BASE if name == "index.html" else BASE + name
        current = fm.get("nav_current", name)
        return (
            c["head"].replace("{{TITLE}}", fm["title"])
                     .replace("{{DESCRIPTION}}", fm["description"])
                     .replace("{{CANONICAL}}", canonical)
                     .replace("{{BASE}}", BASE)
                     .replace("{{HEAD_EXTRA}}", fm.get("head", ""))
                     .replace("{{BODY_START}}", fm.get("body_start", ""))
            + c["sprite"] + "\n"
            + c["skiplinks"] + "\n"
            + '<div class="%s" id="wrapper">\n' % fm.get(
                "wrapper", "wrapper page--full-width nav-top--false")
            + c["header"].replace("{{NAV}}", self.nav_html(current))
                         .replace("{{NAVFIXED}}", self.nav_html(current, fixed=True)) + "\n"
            + body.strip() + "\n"
            + c["footer"] + "\n"
            + "</div><!-- .wrapper -->\n"
            + c["globalmenu"].replace("{{MOBILENAV}}", self.nav_html(current, mobile=True)) + "\n"
            + c["tail"].replace("{{APPJS}}", '<script src="app.js"></script>\n' if fm.get("app", True) else "")
                       .replace("{{PAGESCRIPT}}", fm.get("script", ""))
        )

    def copy_gate(self):
        """gate.js lives in the theme; a gated site gets a copy at its root."""
        if self.cfg.get("gate"):
            import shutil
            shutil.copy(os.path.join(self.theme, "assets", "gate.js"), self.P("gate.js"))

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
    BASE = site.cfg["base"]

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
        fm["description"] = render.expand(fm["description"])
        with open(site.P(name), "w", encoding="utf-8") as fh:
            fh.write(site.frame(name, fm, render.expand(body.strip())))
        built.append(name)
        if name != "404.html":
            pages.append(BASE if name == "index.html" else BASE + name)

    site.copy_gate()
    site.write_sitemap(pages)
    print("built: " + ", ".join(built))
