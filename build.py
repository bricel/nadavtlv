#!/usr/bin/env python3
"""Static site builder for GitHub Pages.

src/layout.html + src/pages/**/*.html  ->  <repo root>/**/index.html

Page source = front matter ("key: value" lines) + "---" + HTML body.
Optional "<page>.head.html" next to a page is injected into <head>.
In bodies: {{root}} is the relative path to the site root, and the macros
{{article_cards: ...}}, {{property_cards: ...}}, {{slides: ...}}, {{gallery: ...}}
expand from the data below.

Run:  python3 build.py
"""
import html
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "src"
PAGES = SRC / "pages"
UP = "wp-content/uploads/"
SITE = "https://www.nadavtlv.co.il/"
DEFAULT_OG_IMAGE = SITE + UP + "2023/07/NP_HERO_02-1024x683.jpg"

# slug: (title, excerpt, image under wp-content/uploads, alt)
ARTICLES = {
    "winter_apartment_maintenance": (
        "החורף כבר כאן – איך נשמור על הדירה שלנו מפני נזקי החורף?",
        "איטום הגג, ניקוז, חלונות, אוורור וביטוח: מה כדאי לבדוק בדירה כדי למנוע נזקי רטיבות והצפות בחורף",
        "2020/10/beach-storm-1024x727.jpg", "שדרוג דירה לפני החורף"),
    "purchase_tax_2027": (
        "מס רכישה – מה חשוב לדעת לקראת שנת 2027?",
        "מדרגות מס הרכישה לדירה יחידה ולדירה נוספת, כמה זה יוצא על דירה של 4 מיליון ₪ בתל אביב, ומה עשוי…",
        "2020/11/tax-1024x727.jpg", "מס רכישה"),
    "tabou": (
        "מושע? חברה משכנת? טאבו? איך זה משפיע על העסקה שלנו",
        "טאבו, רמ״י, חברה משכנת או מושע: איך סוג הרישום של הנכס משפיע על המחיר, על המשכנתא ועל העסקה כולה",
        "2020/11/shutterstock_536978137-1024x717.jpg", "רישום נכסים"),
    "improvement-levy": (
        'היטלי השבחה ? "הקללה" של מוכרי הדירות בתל אביב',
        'היטל השבחה, מה זה? מי צריך לשלם אותו ומתי? והאם יש דרך "לחמוק" מהיטלי השבחה?',
        "2020/11/Untitled-design-1-1024x727.jpg", "היטל השבחה"),
    "tama-38-rova5": (
        'תמ"א 38 בשכונת לב העיר בתל אביב',
        'תמ"א 38 בלב העיר תל אביב או בכינויה "העיר הלבנה"',
        "2020/10/yellow-house-1024x727.jpg", "תמ״א 38"),
    "tax-shevah": (
        "מס שבח מזה ?? מדריך קצר ופשוט …",
        "מתכננים לרכוש דירה, בונים את התצקיב שלכם לפני הרכישה , חושב לקחת בחשבון את ההוצאה הלא מבוטלת של מס הרכישה",
        "2020/11/shutterstock_536978137-1024x717.jpg", "מס שבח"),
    "tax18": (
        'עליית המע"מ 2025',
        'כיצד עליית המע"מ בשנת 2025 תשפיע עלינו ועל שוק הדירות בפרט',
        "2024/12/Unknown-1.jpeg", "עליית המע״מ"),
    "real-estate-tax-2024": (
        "כל הפרטים החשובים על מס רכישה 2024",
        "מתכננים לרכוש דירה, בונים את התצקיב שלכם לפני הרכישה , חושב לקחת בחשבון את ההוצאה הלא מבוטלת של מס הרכישה",
        "2020/11/tax-1024x727.jpg", "מס רכישה 2024"),
}

# Detail keys map to the theme's card__details--<key> icons.
PROPERTIES = {
    "haavoda21": dict(
        title="דירת 4 חד' משופצת עם מרפסת שמש, העבודה 21", img="2026/11/1-2-900x682.jpeg",
        details=[("location", "לב תל אביב"), ("area", '87 מ"ר'), ("rooms", "4 חדרים"),
                 ("floor", "קומה קרקע"), ("balcony", "מרפסת שמש")],
        excerpt="למכירה בשכונת לב העיר, ברחוב העבודה 21: דירת 4 חדרים משופצת, כ-87 מ״ר, בקומת קרקע…"),
    "frug28": dict(
        title="דירת 3 חד' משופצת עם מרפסת שמש, פרוג 28", img="2026/11/11-900x900.jpeg",
        details=[("location", "צפון הישן תל אביב"), ("area", '77 מ"ר'), ("rooms", "3 חדרים"),
                 ("floor", "קומה 3"), ("balcony", "מרפסת שמש")],
        excerpt="למכירה בבלעדיות בצפון הישן באחד הרחובות המבוקשים מרחק הליכה לים ברחוב פרוג 28 דירת 3…"),
    "barkokhba10": dict(
        title="דירת 4 חד' מוארת ושמורה מאוד, בר כוכבא 10", img="2026/11/1-900x900.jpeg",
        details=[("location", "תל אביב"), ("area", '107 מ"ר'), ("rooms", "4 חדרים"), ("floor", "קומה 2"),
                 ("parking", "חניה"), ("elevator", "מעלית")]),
    "tavor33": dict(
        title="דירת 2.5 חד' עם נוף פתוח בנחלת בנימין, התבור 33", img="2026/10/1-5-900x900.jpeg",
        details=[("location", "נחלת בנימין"), ("area", '60 מ"ר'), ("rooms", "2.5 חדרים"),
                 ("floor", "קומה 3"), ("balcony", "מרפסת שמש")]),
    "melettch": dict(
        title="דירת 4 חד' חדשה בלב העיר מלצט 59", img="2026/10/תוכנית-דירה-8-900x709.jpeg",
        details=[("location", "לב העיר"), ("area", '91 מ"ר'), ("rooms", "4 חדרים"), ("floor", "קומה 3"),
                 ("elevator", "מעלית"), ("balcony", "מרפסת שמש")]),
    "mazest67-copy": dict(
        sold=True, title="בלב העיר ברחוב מרכז בעלי מלאכה 24 דירת 2 חדרים", img="2026/07/1-900x900.jpeg",
        details=[("location", "לב תל אביב"), ("area", '53 מ"ר'), ("rooms", "2 חדרים")],
        excerpt="למכירה בבלעדיות בשכונת לב העיר תל אביב, באזור שינקין ברחוב קטן ושקט, בסמוך לגינת שינקין,…"),
    "gordon45": dict(
        sold=True, title="דירת 4 חד' יפייפיה בצפון הישן | גורדון 45", img="2026/05/2-1-900x900.jpeg",
        details=[("location", "הצפון הישן"), ("area", '70 מ"ר'), ("rooms", "4 חדרים"), ("floor", "קומה 2"),
                 ("balcony", "מרפסת שמש")],
        excerpt="למכירה בבלעדיות בצפון הישן גורדון 45 בבניין לשימור עם המון אופי דירת 4 חדרים ניתן…"),
    "leanb3": dict(
        sold=True, title="סמטת לאן ב' – דירה עם אנרגיות מדהימות", img="2025/09/2-1-900x900.jpeg",
        details=[("location", "לב העיר"), ("area", '68 מ"ר'), ("rooms", "3 חדרים"), ("floor", "קומה 3"),
                 ("parking", "חניה"), ("elevator", "מעלית"), ("storage", "מחסן"), ("balcony", "מרפסת שמש")]),
    "merkazbaaleimelaha25": dict(
        sold=True, title="בשכונה הכי שווה שיש ברחוב מרכז בעלי המלאכה 25", img="2026/03/5-900x900.jpeg",
        details=[("location", "לב העיר"), ("area", '74 מ"ר'), ("rooms", "3 חדרים"), ("floor", "קומה 3"),
                 ("parking", "חניה"), ("elevator", "מעלית")]),
    "hagihon11": dict(
        sold=True, title="למכירה בבלעדיות ברחוב הגיחון, בשכונת יפו א׳", img="2026/04/2-1-900x900.jpeg",
        details=[("location", "יפו"), ("area", '58 מ"ר'), ("rooms", "2 חדרים"), ("floor", "קומה 2"),
                 ("parking", "חניה"), ("elevator", "מעלית")]),
}

ARTICLE_TPL = """\
<div class="vc_row wpb_row vc_row-fluid vc_row--full"><div class="wpb_column vc_column_container vc_col-sm-12"><div class="vc_column-inner"><div class="wpb_wrapper">
  <section id="hero" style="background-image:url('{{root}}wp-content/uploads/2020/05/single.jpg')" class="section__hero section__parallax section__parallax--md">
    <h1>%(h1)s</h1>
  </section>
  <div style="clear:both;display:block;height:100px"></div>
</div></div></div></div>
<div class="vc_row wpb_row vc_row-fluid section__post"><div class="wpb_column vc_column_container vc_col-sm-12"><div class="vc_column-inner"><div class="wpb_wrapper">
  <h4 style="color:#285755;text-align:right" class="vc_custom_heading">%(subtitle)s</h4>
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


def article_cards(args, root):
    out = []
    for slug, variant in items(args):
        title, excerpt, img, alt = ARTICLES[slug]
        col = "vc_col-lg-12 col" if variant else "vc_col-lg-6 col-lg-6"
        card = f"card card--{variant}" if variant else "card"
        out.append(
            f'<div class="{col} col-article"><div class="{card}">'
            f'<div class="card-img"><img loading="lazy" decoding="async" src="{root}{UP}{img}" alt="{e(alt)}"></div>'
            f'<div class="card-body"><small class="card__top">מאמר</small>'
            f'<h4 class="card__title">{e(title)}</h4><p class="card__content">{e(excerpt)}</p>'
            f'<div class="card__btn"><a href="{root}article/{slug}/" class="btn btn--article">למאמר המלא…</a></div>'
            f"</div></div></div>")
    return "\n".join(out)


def property_cards(args, root):
    out = []
    for slug, variant in items(args):
        p = PROPERTIES[slug]
        horz = variant == "horz"
        col = "vc_col-md-6 col-md-6" if horz else "vc_col-md-4 col-md-4"
        card = "card card__property--" + ("horz" if horz else "vert") + (" card__sold" if p.get("sold") else "")
        label = "נכסים שנמכרו" if p.get("sold") else "מכירה"
        url = f"{root}properties/{slug}/"
        details = "".join(f'<li class="card__details--{k}">{e(v)}</li>' for k, v in p["details"])
        excerpt = f'<p class="card__content">{e(p["excerpt"])}</p>' if horz and p.get("excerpt") else ""
        out.append(
            f'<div class="{col} col-property"><div class="{card}">'
            f'<div class="card-img"><a href="{url}"><img loading="lazy" decoding="async" src="{root}{UP}{p["img"]}" alt="{e(p["title"])}"></a></div>'
            f'<div class="card-body"><small class="card__top">{label}</small>'
            f'<h4 class="card__title">{e(p["title"])}</h4>'
            f'<ul class="card__details list-unstyled">{details}</ul>{excerpt}'
            f'<div class="card__btn"><a href="{url}" class="btn btn--black">לפרטים נוספים</a></div>'
            f"</div></div></div>")
    return "\n".join(out)


def slides(args, root):
    """'2026/11 | 2-2, 3-2, 11-1:1141x560' -> slider slides (default thumb size 1024x560, .jpeg)"""
    folder, _, names = args.partition("|")
    folder = folder.strip()
    out = []
    for name, size in items(names):
        size = size or "1024x560"
        out.append(
            f'<div class="hero-slider__slide slide" style="background-image:url(\'{root}{UP}{folder}/{name}-{size}.jpeg\')">'
            f'<a href="{root}{UP}{folder}/{name}.jpeg" class="hero-slider__clickarea" aria-label="הגדלת תמונה"></a></div>')
    return "\n".join(out)


def gallery(args, root):
    """'2020/05/clients-4, ...' -> client gallery tiles (-560x560.jpg)"""
    out = []
    for name, _ in items(args):
        src = f"{root}{UP}{name}-560x560.jpg"
        out.append(
            '<div class="col-lg-3 col-md-6 col-sm-6 col-xs-6 image"><div class="img-wrapper">'
            f'<a href="{src}"><img decoding="async" loading="lazy" src="{src}" class="img-responsive" alt="לקוחות"></a>'
            '<div class="img-overlay"><i class="fa fa-search-plus" aria-hidden="true"></i></div></div></div>')
    return "\n".join(out)


MACROS = {"article_cards": article_cards, "property_cards": property_cards, "slides": slides, "gallery": gallery}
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


def build():
    layout = (SRC / "layout.html").read_text(encoding="utf-8")
    built = []
    for path in sorted(PAGES.rglob("*.html")):
        if path.name.endswith(".head.html"):
            continue
        rel = path.relative_to(PAGES).with_suffix("")
        out_dir = rel.parent if rel.name == "index" else rel
        depth = len(out_dir.parts)
        root = "../" * depth or "./"
        meta, body = parse(path)

        if meta.get("type") == "article":
            body = ARTICLE_TPL % dict(h1=e(ARTICLES[rel.name][0]), subtitle=e(meta["subtitle"]),
                                      body=body, more=meta["more"])

        head_file = path.with_name(path.stem + ".head.html")
        url_path = "" if depth == 0 else out_dir.as_posix() + "/"
        nav = meta.get("nav", "")
        ctx = {
            "root": root,
            "title": e(meta["title"]),
            "description": e(meta["description"]),
            "og_title": e(meta.get("og_title", meta["title"])),
            "og_image": SITE + UP + meta["og_image"] if "og_image" in meta else DEFAULT_OG_IMAGE,
            "og_type": "website" if depth == 0 else "article",
            "url": SITE + url_path,
            "body_class": meta.get("body_class", "page"),
            "head_extra": head_file.read_text(encoding="utf-8").rstrip() if head_file.exists() else "",
        }
        for key in ("home", "about", "properties", "articles"):
            ctx["cur_" + key] = " current-menu-item" if nav == key else ""
        ctx["content"] = render(body, ctx)

        out = ROOT / out_dir / "index.html"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(render(layout, ctx), encoding="utf-8")
        built.append(out.relative_to(ROOT).as_posix())
    print("built:\n  " + "\n  ".join(built))


if __name__ == "__main__":
    build()
