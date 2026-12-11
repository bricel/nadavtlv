#!/usr/bin/env python3
"""Static site builder for GitHub Pages.

src/layout.html + src/pages/*.html (hand-written pages)
+ src/data/*.json and src/articles/*.html (properties, articles, listings)
  ->  <repo root>/**/index.html

Page source = front matter ("key: value" lines) + "---" + HTML body.
Optional "<page>.head.html" next to a page is injected into <head>.
In bodies: {{root}} is the relative path to the site root, and the macros
{{article_cards: latest 4}}, {{property_cards: sale 5}}, {{sticky_nav: all}}, {{gallery: ...}}
expand from the data files.

Run:  python3 build.py
"""
import html
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "src"
PAGES = SRC / "pages"
# Share images use files the pages already show, so they exist wherever media_base points.
DEFAULT_OG_IMAGE = "wp-content/uploads/2023/07/NP_HERO_02-1200x560.jpg"

def load_json(name):
    return json.loads((SRC / "data" / name).read_text(encoding="utf-8"))


ARTICLES = {a["slug"]: a for a in load_json("articles.json")}          # insertion order = newest first
_props = load_json("properties.json")
PROPERTIES = _props["items"]
PROPERTY_LISTS = _props["lists"]                                        # all / sale / sold, newest first
LISTINGS = load_json("listings.json")
# "media_base": where wp-content/uploads images are served from, e.g. "https://<bucket>.s3.<region>.amazonaws.com/".
# Empty = serve them from this repo. Fonts (uploads/omgf) always stay local, so no CORS setup is needed.
CONFIG = load_json("config.json")
# "site_url": the public address the site is served from (canonical, og:url, og:image, structured data).
SITE = CONFIG.get("site_url", "https://www.nadavtlv.co.il/").rstrip("/") + "/"
# "noindex": true keeps search engines from indexing a temporary copy next to the live site.
ROBOTS = "noindex, nofollow" if CONFIG.get("noindex") else "index, follow, max-image-preview:large, max-snippet:-1, max-video-preview:-1"
MEDIA_BASE = CONFIG.get("media_base", "").strip()
# "tracking": false leaves out the client's Google Tag Manager (and the pixels it loads), e.g. on a temporary copy.
TRACKING = CONFIG.get("tracking", True)
GTM_HEAD = (SRC / "gtm-head.html").read_text(encoding="utf-8") if TRACKING else ""
GTM_BODY = (SRC / "gtm-body.html").read_text(encoding="utf-8") if TRACKING else ""
if MEDIA_BASE and not MEDIA_BASE.endswith("/"):
    MEDIA_BASE += "/"
LOCAL_UPLOADS = re.compile(r"(?:\./|(?:\.\./)+)wp-content/uploads/(?!omgf/)")
PROPERTIES_PER_PAGE, ARTICLES_PER_PAGE = 14, 8
ARTICLE_VARIANTS = {0: "large", 5: "medium"}                            # position on a listing page -> card style

ARTICLE_TPL = """\
<div class="vc_row wpb_row vc_row-fluid vc_row--full"><div class="wpb_column vc_column_container vc_col-sm-12"><div class="vc_column-inner"><div class="wpb_wrapper">
  <section id="hero" style="background-image:url('{{root}}wp-content/uploads/2020/05/single.jpg')" class="section__hero section__parallax section__parallax--md">
    <h1>%(h1)s</h1>
  </section>
  <div style="clear:both;display:block;height:100px"></div>
</div></div></div></div>
<div class="vc_row wpb_row vc_row-fluid section__post"><div class="wpb_column vc_column_container vc_col-sm-12"><div class="vc_column-inner"><div class="wpb_wrapper">
  %(subtitle)s
  <div class="wpb_text_column wpb_content_element"><div class="wpb_wrapper">
%(body)s
  </div></div>
</div></div></div></div>
<div class="vc_row wpb_row vc_row-fluid section__articles vc_custom_1597662078220"><div class="wpb_column vc_column_container vc_col-sm-12"><div class="vc_column-inner"><div class="wpb_wrapper">
  <h2 style="text-align:center" class="vc_custom_heading section-title vc_custom_1594226522119">כתבות נוספות</h2>
  {{article_cards: %(more)s}}
  <div class="text-center"><a class="btn btn--grey btn-lg" href="{{root}}articles/"><span>לכל הכתבות</span></a></div>
</div></div></div></div>
"""

PROPERTY_TPL = """\
<div class="vc_row wpb_row vc_row-fluid vc_row--full vc_custom_1594226522119"><div class="wpb_column vc_column_container vc_col-sm-12"><div class="vc_column-inner"><div class="wpb_wrapper">
  <section id="slider-property" class="hero-slider" data-peek="350">
    <div data-glide-el="track" class="glide__track">
      <div class="glide__slides">
%(slides)s
      </div>
      <div class="slider__bullets glide__bullets" data-glide-el="controls[nav]"></div>
      <div class="glide__arrows" data-glide-el="controls">
        <button class="glide__arrow glide__arrow--left" data-glide-dir="&lt;" aria-label="הקודם"><i class="fa fa-chevron-left" aria-hidden="true"></i></button>
        <button class="glide__arrow glide__arrow--right" data-glide-dir="&gt;" aria-label="הבא"><i class="fa fa-chevron-right" aria-hidden="true"></i></button>
      </div>
    </div>
  </section>
</div></div></div></div>

<section id="section__asset-info" class="section__asset-info">
  <div class="container">
    <div class="row my-5">
      <div class="col-md-8">
        <div class="asset-info__header">
          <small>%(label)s</small>
          <h2>%(h2)s</h2>
          %(description)s
        </div>
        <hr class="my-5">
        <div class="asset-info__body">
          <table class="table asset-info__table"><tbody>
%(rows)s
          </tbody></table>
        </div>
        <hr>
        <div class="asset-info__footer">
          <div class="asset-info__price"><span class="asset-info__price--key">מחיר</span> <span class="asset-info__price--val">%(price)s</span></div>
          <a href="https://wa.me/972507334443" target="_blank" rel="noopener" class="btn btn--asset wa wa--property">Whatsapp <i class="fab fa-whatsapp"></i></a>
        </div>
        <hr class="mb-5">
        <div class="asset-info__map">%(embeds)s</div>
      </div>
      <div class="col-md-4 asset-info__contact">
        <div class="asset-info__contact-form"><div class="wpcf7">
          <form class="wpcf7-form js-wa-form" aria-label="פנייה לגבי הנכס" data-subject="שלום נדב, אני מתעניין/ת בנכס: %(h2)s">
            <p class="asset-info__contact-title">מעוניינים בנכס?</p>
            <p class="asset-info__contact-subtitle">השאירו פרטים ונחזור אליכם בהקדם</p>
            <div class="form-group mb-4"><input class="form-control" required placeholder="שם מלא" type="text" name="fullname" aria-label="שם מלא"></div>
            <div class="form-group mb-4"><input class="form-control" placeholder="אימייל" type="email" name="email" aria-label="אימייל"></div>
            <div class="form-group mb-4"><input class="form-control" placeholder="טלפון" type="tel" name="phone" aria-label="טלפון"></div>
            <div class="form-group text-center"><input class="btn btn--black btn--submit btn-sm my-2" type="submit" value="שליחה"></div>
          </form>
        </div></div>
      </div>
    </div>
  </div>
</section>
"""

LATEST_ARTICLES = """\
<section id="articles" class="section__articles py-5">
  <div class="container">
    <h2 class="section-title mb-5">כתבות וטיפים</h2>
    <div class="row mb-2">
      {{article_cards: latest 4}}
    </div>
    <div class="text-center"><a class="btn btn--grey btn-lg" href="{{root}}articles/" title="לכל הכתבות"><span>לכל הכתבות</span></a></div>
  </div>
</section>
"""


def e(text):
    return html.escape(text, quote=True)


def items(args):
    """'a, b:variant' -> [('a', ''), ('b', 'variant')]"""
    out = []
    for part in args.split(","):
        part = part.strip()
        if part:
            name, _, variant = part.partition(":")
            out.append((name.strip(), variant.strip()))
    return out


def article_card(slug, variant, root):
    a = ARTICLES[slug]
    col = "vc_col-lg-12 col" if variant else "vc_col-lg-6 col-lg-6"
    card = f"card card--{variant}" if variant else "card"
    img = f'<img loading="lazy" decoding="async" src="{root}{a["img"]}" alt="{e(a.get("alt", ""))}">' if a.get("img") else ""
    return (
        f'<div class="{col} col-article"><div class="{card}">'
        f'<div class="card-img">{img}</div>'
        f'<div class="card-body"><small class="card__top">מאמר</small>'
        f'<h4 class="card__title">{e(a["title"])}</h4><p class="card__content">{e(a["excerpt"])}</p>'
        f'<div class="card__btn"><a href="{root}article/{slug}/" class="btn btn--article">למאמר המלא…</a></div>'
        f"</div></div></div>")


def article_cards(args, root):
    """'latest 4' or 'slug, slug:large'"""
    m = re.fullmatch(r"latest (\d+)", args.strip())
    picked = [(s, "") for s in list(ARTICLES)[: int(m.group(1))]] if m else items(args)
    return "\n".join(article_card(slug, variant, root) for slug, variant in picked if slug in ARTICLES)


def excerpt_of(p):
    if p.get("excerpt"):
        return p["excerpt"]
    text = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", p.get("description_html", "")))).strip()
    return text if len(text) <= 85 else text[:85].rsplit(" ", 1)[0] + "…"


def property_card(slug, horz, root):
    p = PROPERTIES[slug]
    col = "vc_col-md-6 col-md-6" if horz else "vc_col-md-4 col-md-4"
    card = "card card__property--" + ("horz" if horz else "vert") + (" card__sold" if p.get("sold") else "")
    url = f"{root}properties/{slug}/"
    details = "".join(f'<li class="card__details--{k}">{e(v)}</li>' for k, v in p["details"])
    excerpt = f'<p class="card__content">{e(excerpt_of(p))}</p>' if horz else ""
    img = f'<img loading="lazy" decoding="async" src="{root}{p["img"]}" alt="{e(p["title"])}">' if p.get("img") else ""
    return (
        f'<div class="{col} col-property"><div class="{card}">'
        f'<div class="card-img"><a href="{url}">{img}</a></div>'
        f'<div class="card-body"><small class="card__top">{e(p["label"])}</small>'
        f'<h4 class="card__title">{e(p["title"])}</h4>'
        f'<ul class="card__details list-unstyled">{details}</ul>{excerpt}'
        f'<div class="card__btn"><a href="{url}" class="btn btn--black">לפרטים נוספים</a></div>'
        f"</div></div></div>")


def property_grid(slugs, root):
    """The theme's grid: the first two cards are wide, the rest are three per row."""
    return "\n".join(property_card(slug, i < 2, root) for i, slug in enumerate(slugs))


def property_cards(args, root):
    """'sale 5' -> the newest 5 properties of that list"""
    key, n = args.split()
    return property_grid(PROPERTY_LISTS[key][: int(n)], root)


def sticky_nav(args, root):
    active = args.strip()
    def a(key, label, href):
        cls = ' class="active"' if key == active else ""
        return f'<a href="{root}{href}"{cls}>{label} ({len(PROPERTY_LISTS[key])})</a>'
    return ('<section class="navbar__sticky"><div class="container">'
            + a("all", "כל הנכסים", "properties-all/") + a("sale", "מכירה", "properties-sale/")
            + a("sold", "נכסים שנמכרו", "properties-sold/") + "</div></section>")


def gallery(args, root):
    """'2020/05/clients-4, ...' -> client gallery tiles (-560x560.jpg)"""
    out = []
    for name, _ in items(args):
        src = f"{root}wp-content/uploads/{name}-560x560.jpg"
        out.append(
            '<div class="col-lg-3 col-md-6 col-sm-6 col-xs-6 image"><div class="img-wrapper">'
            f'<a href="{src}"><img decoding="async" loading="lazy" src="{src}" class="img-responsive" alt="לקוחות"></a>'
            '<div class="img-overlay"><i class="fa fa-search-plus" aria-hidden="true"></i></div></div></div>')
    return "\n".join(out)


def pagination(base, page, total, root):
    if total < 2:
        return ""
    href = lambda n: f"{root}{base}/" + ("" if n == 1 else f"page/{n}/")
    links = []
    if page > 1:
        links.append(f'<a class="prev page-numbers" href="{href(page - 1)}">« הקודם</a>')
    for n in range(1, total + 1):
        links.append(f'<span aria-current="page" class="page-numbers current">{n}</span>' if n == page
                     else f'<a class="page-numbers" href="{href(n)}">{n}</a>')
    if page < total:
        links.append(f'<a class="next page-numbers" href="{href(page + 1)}">הבא »</a>')
    return ('<div class="row section__pagination"><nav class="navigation pagination" aria-label="עמודים">'
            f'<div class="nav-links">{" ".join(links)}</div></nav></div>')


def chunks(seq, size):
    return [seq[i:i + size] for i in range(0, len(seq), size)] or [[]]


# ---------- generated pages: each yields (output dir parts, meta, body) ----------

def article_pages():
    for slug, a in ARTICLES.items():
        if "h1" not in a:
            continue
        body = (SRC / "articles" / f"{slug}.html").read_text(encoding="utf-8")
        subtitle = f'<h4 style="color:#285755;text-align:right" class="vc_custom_heading">{e(a["subtitle"])}</h4>' if a.get("subtitle") else ""
        more = ", ".join(a.get("more") or [s for s in ARTICLES if s != slug][:4])
        meta = dict(title=a["meta_title"], description=a.get("description", ""), body_class="single single-post", nav="")
        if a.get("img"):
            meta["og_image"] = a["img"]
        yield ("article", slug), meta, ARTICLE_TPL % dict(h1=e(a["h1"]), subtitle=subtitle, body=body, more=more)


def property_pages():
    for slug, p in PROPERTIES.items():
        if "h2" not in p:
            continue
        slides = "\n".join(
            f'<div class="hero-slider__slide slide" style="background-image:url(\'{{{{root}}}}{thumb}\')">'
            f'<a href="{{{{root}}}}{full or thumb}" class="hero-slider__clickarea" aria-label="הגדלת תמונה"></a></div>'
            for thumb, full in p.get("slides", []) if thumb)
        rows = []
        for i, row in enumerate(p.get("table", [])):
            tds = "".join(f'<td><span class="asset-info__table--key">{e(k)}</span><span class="asset-info__table--val">{e(v)}</span></td>' for k, v in row)
            if i == 0 and p.get("features"):
                feats = "".join(f'<span class="asset-info__table--{k}">{e(v)}</span>' for k, v in p["features"])
                tds += f'<td class="asset-info__table--features" rowspan="{len(p["table"])}">{feats}</td>'
            rows.append(f"<tr>{tds}</tr>")
        embeds = "".join(f'<iframe title="{e(title or p["h2"])}" width="600" height="450" style="border:0" allowfullscreen loading="lazy" '
                         f'referrerpolicy="strict-origin-when-cross-origin" src="{e(src)}"></iframe>' for src, title in p.get("embeds", []))
        body = PROPERTY_TPL % dict(slides=slides, label=e(p.get("label_page") or p.get("label", "")), h2=e(p["h2"]),
                                   description=p.get("description_html", ""), rows="\n".join(rows), price=e(p.get("price", "")), embeds=embeds)
        meta = dict(title=p["meta_title"], description=p.get("description", ""), body_class="single single-property", nav="")
        if p.get("img"):
            meta["og_image"] = p["img"]
        yield ("properties", slug), meta, body


def listing_pages():
    for key in ("all", "sale", "sold"):
        base = f"properties-{key}"
        info = LISTINGS[base]
        pages = chunks(PROPERTY_LISTS[key], PROPERTIES_PER_PAGE)
        for n, slugs in enumerate(pages, 1):
            body = f"""\
<section id="hero" class="section__hero section__parallax section__parallax--sm section__parallax--assets">
  <div class="row"><div class="col"><div class="container"><h1>{e(info["h1"])}</h1></div></div></div>
</section>
{{{{sticky_nav: {key}}}}}
<section id="{info["section_id"]}" class="section__assets pt-5 pb-3">
  <div class="container">
    <h3 class="section__assets-title">{e(info["heading"])}</h3>
    <div class="row">
PROPERTY_GRID
    </div>
    PAGINATION
  </div>
</section>
""" + LATEST_ARTICLES
            out = (base,) if n == 1 else (base, "page", str(n))
            root = "../" * len(out)
            body = body.replace("PROPERTY_GRID", property_grid(slugs, root)).replace("PAGINATION", pagination(base, n, len(pages), root))
            yield out, dict(title=info["title"], description=info["description"], nav="properties"), body

    info = LISTINGS["articles"]
    listed = [s for s, a in ARTICLES.items() if not a.get("unlisted")]
    pages = chunks(listed, ARTICLES_PER_PAGE)
    for n, slugs in enumerate(pages, 1):
        out = ("articles",) if n == 1 else ("articles", "page", str(n))
        root = "../" * len(out)
        cards = "\n".join(article_card(s, ARTICLE_VARIANTS.get(i, ""), root) for i, s in enumerate(slugs))
        body = f"""\
<section id="hero" class="section__hero section__parallax section__parallax--md section__parallax--blog">
  <div class="row"><div class="col"><div class="container"><h1>{e(info["h1"])}</h1></div></div></div>
</section>
<section id="articles" class="section__articles py-5">
  <div class="container">
    <div class="row mb-4">
{cards}
    </div>
    {pagination("articles", n, len(pages), root)}
  </div>
</section>
"""
        yield out, dict(title=info["title"], description=info["description"], nav="articles", body_class="blog"), body


MACROS = {"article_cards": article_cards, "property_cards": property_cards, "sticky_nav": sticky_nav, "gallery": gallery}
TOKEN = re.compile(r"\{\{\s*(\w+)\s*(?::\s*([^}]*?))?\s*\}\}")


def render(text, ctx):
    def sub(m):
        name, args = m.group(1), m.group(2)
        if name in MACROS and args is not None:
            return MACROS[name](args, ctx["root"])
        if name in ctx:
            return ctx[name]
        raise KeyError(f"unknown template token {m.group(0)!r}")
    return TOKEN.sub(sub, text)


def parse(path):
    head, sep, body = path.read_text(encoding="utf-8").partition("\n---\n")
    if not sep:
        raise ValueError(f"{path}: missing front matter separator '---'")
    meta = {}
    for line in head.splitlines():
        if line.strip():
            key, _, value = line.partition(":")
            meta[key.strip()] = value.strip()
    return meta, body


def source_pages():
    for path in sorted(PAGES.rglob("*.html")):
        if path.name.endswith(".head.html"):
            continue
        rel = path.relative_to(PAGES).with_suffix("")
        meta, body = parse(path)
        head_file = path.with_name(path.stem + ".head.html")
        if head_file.exists():
            meta["head_extra"] = head_file.read_text(encoding="utf-8").rstrip()
        yield (() if rel.name == "index" and not rel.parent.parts else rel.parts), meta, body


def build():
    layout = (SRC / "layout.html").read_text(encoding="utf-8")
    count = 0
    for producer in (source_pages, listing_pages, property_pages, article_pages):
        for parts, meta, body in producer():
            root = "../" * len(parts) or "./"
            nav = meta.get("nav", "")
            ctx = {
                "root": root,
                "title": e(meta["title"]),
                "description": e(meta.get("description", "")),
                "og_title": e(meta.get("og_title", meta["title"])),
                "og_image": (MEDIA_BASE or SITE) + meta.get("og_image", DEFAULT_OG_IMAGE),
                "og_type": "article" if parts else "website",
                "url": SITE + "".join(p + "/" for p in parts),
                "body_class": meta.get("body_class", "page"),
                "head_extra": meta.get("head_extra", "").replace("{{site}}", SITE),
                "robots": ROBOTS,
                "gtm_head": GTM_HEAD,
                "gtm_body": GTM_BODY,
            }
            for key in ("home", "about", "properties", "articles"):
                ctx["cur_" + key] = " current-menu-item" if nav == key else ""
            ctx["content"] = render(body, ctx)
            out = ROOT.joinpath(*parts) / "index.html"
            out.parent.mkdir(parents=True, exist_ok=True)
            page = render(layout, ctx)
            if MEDIA_BASE:
                page = LOCAL_UPLOADS.sub(MEDIA_BASE + "wp-content/uploads/", page)
            out.write_text(page, encoding="utf-8")
            count += 1
    print(f"built {count} pages")


if __name__ == "__main__":
    build()
