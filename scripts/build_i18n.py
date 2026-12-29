#!/usr/bin/env python3
"""Build the static multilingual subsite from templates/index.html.

Usage:
  python3 scripts/build_i18n.py --check en     # list untranslated Chinese strings
  python3 scripts/build_i18n.py --lang en      # build one language
  python3 scripts/build_i18n.py --all          # build every available language
  python3 scripts/build_i18n.py --all --site https://example.com/  # canonical/hreflang/sitemap 用指定站点地址

Source of truth:
  templates/index.html  Chinese + English bilingual template
  i18n/en.json          Chinese -> English
  i18n/<lang>.json      English -> target (built from the English DOM)
"""
from __future__ import annotations

import argparse
import copy
import json
import os
import re
import sys
from bs4 import BeautifulSoup, Comment, NavigableString, Tag

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = "https://ywanb3-ai.github.io/qianzhi-haiou-h5/"
TEMPLATE = os.path.join(ROOT, "templates", "index.html")

# code, html lang, directory, select label, og locale
LANGS = [
    ("zh", "zh-CN", "", "中文", "zh_CN"),
    ("en", "en", "en", "English", "en_US"),
    ("ja", "ja", "ja", "日本語", "ja_JP"),
    ("ko", "ko", "ko", "한국어", "ko_KR"),
    ("es", "es", "es", "Español", "es_ES"),
    ("pt", "pt-BR", "pt", "Português", "pt_BR"),
    ("fr", "fr", "fr", "Français", "fr_FR"),
    ("de", "de", "de", "Deutsch", "de_DE"),
]
LANG_BY_CODE = {x[0]: x for x in LANGS}
ZH = re.compile(r"[\u4e00-\u9fff]")


def load_template() -> BeautifulSoup:
    with open(TEMPLATE, encoding="utf-8") as f:
        return BeautifulSoup(f.read(), "lxml")


def load_json(name: str) -> dict:
    path = os.path.join(ROOT, "i18n", name)
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def clean(text: str) -> str:
    return " ".join(text.split())


def prepare(soup: BeautifulSoup) -> None:
    """Remove bilingual scaffolding so the DOM is ready for one language."""
    for c in soup.find_all(string=lambda x: isinstance(x, Comment)):
        c.extract()

    # Keep the Latin wordmark; remove all other .en translations.
    for el in soup.select(".en"):
        if el.find_parent(class_="wordmark"):
            continue
        el.decompose()

    # Kicker: keep only the accent word; drop "· ABOUT" style Latin labels.
    for k in soup.select(".kicker"):
        zh = k.find("span", class_="zh")
        if not zh:
            continue
        for child in list(k.contents):
            if child is zh:
                continue
            if isinstance(child, NavigableString):
                child.extract()
            else:
                child.decompose()

    # Facts labels: "公司名称<br>Company Name" -> "公司名称".
    for k in soup.select(".facts .k"):
        first = None
        for child in list(k.contents):
            if isinstance(child, NavigableString) and not first and child.strip():
                first = child
                continue
            if child is first:
                continue
            if isinstance(child, NavigableString):
                child.extract()
            else:
                child.decompose()

    # The video fallback leaves a standalone Chinese full stop.
    for node in soup.find_all(string=lambda x: str(x).strip() == "。"):
        node.replace_with(".")

    # Nav overlay meta: keep the first line only.
    for p in soup.select(".nav-overlay .meta"):
        first = None
        for child in list(p.contents):
            if isinstance(child, NavigableString) and not first and child.strip():
                first = child
                continue
            if child is first:
                continue
            if isinstance(child, NavigableString):
                child.extract()
            else:
                child.decompose()

    # Remove trailing <br> left by removed .en values.
    for box in soup.select(".facts .v, .contact .v, .k"):
        children = [c for c in box.contents if not (isinstance(c, NavigableString) and not c.strip())]
        while children and isinstance(children[-1], Tag) and children[-1].name == "br":
            children[-1].decompose()
            children = [c for c in box.contents if not (isinstance(c, NavigableString) and not c.strip())]


def translate(soup: BeautifulSoup, mapping: dict, kicker_map: dict, missing: set[str], source: str = 'zh') -> None:
    for k in soup.select(".kicker .zh"):
        t = clean(k.get_text(" ", strip=True))
        if t in kicker_map:
            k.string = kicker_map[t]
        elif t:
            missing.add(t)

    for node in list(soup.find_all(string=True)):
        parent = node.parent
        if parent is None or parent.name in ("script", "style", "title"):
            continue
        if parent.find_parent(class_="wordmark") or parent.find_parent(class_="kicker"):
            continue
        if not isinstance(parent, Tag):
            continue
        if parent.name in ('html', 'head'):
            continue
        t = clean(str(node))
        if not t or t == 'html':
            continue
        if source == 'zh':
            if not ZH.search(t):
                continue
        else:
            if not re.search(r'[A-Za-z]', t):
                continue
            if t in ('Google Play', 'Apple App Store', 'qzhoai@163.com'):
                continue
        if t in mapping:
            node.replace_with(mapping[t])
        else:
            missing.add(t)


def translate_attrs(soup: BeautifulSoup, attrs: dict, missing: set[str], source: str = 'zh') -> None:
    for el in soup.find_all(True):
        for a in ("alt", "aria-label", "title"):
            v = el.get(a)
            if not v:
                continue
            t = clean(v)
            if source == 'zh':
                if not ZH.search(t):
                    continue
            else:
                if not re.search(r'[A-Za-z]', t):
                    continue
            if t in attrs:
                el[a] = attrs[t]
            else:
                missing.add(t)


def add_switcher(soup: BeautifulSoup, lang: str, prefix: str) -> None:
    nav_inner = soup.select_one(".nav-inner")
    toggle = soup.select_one(".nav-toggle")
    if not nav_inner or not toggle:
        return
    actions = soup.new_tag("div")
    actions["class"] = "nav-actions"
    toggle.insert_before(actions)
    actions.append(toggle.extract())

    wrap = soup.new_tag("div")
    wrap["class"] = "lang-switch"
    label = soup.new_tag("label")
    label["class"] = "sr-only"
    label["for"] = "langSelect"
    label.string = "Language"
    wrap.append(label)

    sel = soup.new_tag("select")
    sel["id"] = "langSelect"
    sel["class"] = "lang-select"
    sel["aria-label"] = "Language"
    sel["onchange"] = "if(this.value)location.href=this.value"
    for code, _, directory, label_text, _ in LANGS:
        if code not in available_langs() and code != "zh":
            continue
        opt = soup.new_tag("option")
        opt["value"] = (prefix + directory + "/") if directory else (prefix or "./")
        opt.string = label_text
        if code == lang:
            opt["selected"] = "selected"
        sel.append(opt)
    wrap.append(sel)
    actions.insert(0, wrap)


def available_langs() -> set[str]:
    out = {"zh"}
    for code, *_ in LANGS:
        if code == "zh":
            continue
        if os.path.exists(os.path.join(ROOT, "i18n", f"{code}.json")):
            out.add(code)
    return out


def localize_media(soup: BeautifulSoup, lang: str) -> None:
    if lang == "zh":
        return
    video = soup.select_one(".film-frame video")
    if video:
        video["poster"] = "assets/img/xiaoqintong-promo-poster-en.jpg"
    for source in soup.select(".film-frame source"):
        if source.get("src", "").endswith("xiaoqintong-promo.mp4"):
            source["src"] = "assets/video/xiaoqintong-promo-en.mp4"
    for a in soup.select('.film-frame a[href]'):
        if a.get("href", "").endswith("xiaoqintong-promo.mp4"):
            a["href"] = "assets/video/xiaoqintong-promo-en.mp4"
    dims = {"home": (1080, 1920), "notes": (1080, 2080), "result": (1080, 1820)}
    for name in ("home", "notes", "result"):
        for img in soup.select(f'img[src$="xiaoqintong-shot-{name}.jpg"]'):
            img["src"] = f"assets/img/xiaoqintong-shot-{name}-en.jpg"
            img["width"], img["height"] = map(str, dims[name])


def add_head(soup: BeautifulSoup, lang: str, meta: dict) -> None:
    code, html_lang, directory, _, og_locale = LANG_BY_CODE[lang]
    page_url = SITE + (directory + "/" if directory else "")
    soup.html["lang"] = html_lang
    soup.html["dir"] = "ltr"

    title = soup.title
    if title:
        title.string = meta["title"]

    def set_meta(attr: str, key: str, value: str) -> None:
        el = soup.find("meta", attrs={attr: key})
        if el:
            el["content"] = value

    set_meta("name", "description", meta["description"])
    set_meta("property", "og:title", meta["ogTitle"])
    set_meta("property", "og:description", meta["ogDescription"])
    set_meta("property", "og:image:alt", meta["ogImageAlt"])
    og_image = SITE + ("assets/img/xiaoqintong-og-en.jpg" if lang != "zh" else "assets/img/xiaoqintong-og.jpg")
    set_meta("property", "og:image", og_image)
    set_meta("name", "twitter:image", og_image)
    set_meta("property", "og:locale", og_locale)
    set_meta("property", "og:type", "website")

    # canonical
    old = soup.find("link", rel="canonical")
    if old:
        old.decompose()
    link = soup.new_tag("link")
    link["rel"] = "canonical"
    link["href"] = page_url
    soup.head.append(link)

    # hreflang
    for old in soup.find_all("link", attrs={"rel": "alternate"}):
        old.decompose()
    for c, hl, d, _, _ in LANGS:
        if c not in available_langs():
            continue
        l = soup.new_tag("link")
        l["rel"] = "alternate"
        l["hreflang"] = hl
        l["href"] = SITE + (d + "/" if d else "")
        soup.head.append(l)
    l = soup.new_tag("link")
    l["rel"] = "alternate"
    l["hreflang"] = "x-default"
    l["href"] = SITE
    soup.head.append(l)


def localize_jsonld(soup: BeautifulSoup, lang: str, meta: dict) -> None:
    _, _, directory, _, _ = LANG_BY_CODE[lang]
    page_url = SITE + (directory + "/" if directory else "")
    for script in soup.find_all("script", attrs={"type": "application/ld+json"}):
        try:
            data = json.loads(script.string or "{}")
        except json.JSONDecodeError:
            continue
        typ = data.get("@type")
        if typ == "Organization":
            data["name"] = meta["orgName"]
            data["alternateName"] = meta.get("orgAlternate", "Qianzhi Haiou")
            data["description"] = meta["orgDescription"]
            data["url"] = SITE
            if "address" in data:
                data["address"]["addressLocality"] = meta["addressLocality"]
                data["address"]["addressRegion"] = meta.get("addressRegion", "Shandong")
        elif typ == "SoftwareApplication":
            data["name"] = meta["appName"]
            data["description"] = meta["appDescription"]
            data["url"] = page_url + "#products"
            data["inLanguage"] = [x[1] for x in LANGS]
            if "brand" in data:
                data["brand"]["name"] = meta.get("brandName", "Qianzhi Haiou")
        elif typ == "VideoObject":
            data["name"] = meta["videoName"]
            data["description"] = meta["videoDescription"]
            suffix = "" if lang == "zh" else "-en"
            data["thumbnailUrl"] = SITE + f"assets/img/xiaoqintong-promo-poster{suffix}.jpg"
            data["contentUrl"] = SITE + f"assets/video/xiaoqintong-promo{suffix}.mp4"
            data["embedUrl"] = page_url + "#products"
            if "publisher" in data:
                data["publisher"]["name"] = meta["orgName"]
        script.string = json.dumps(data, ensure_ascii=False, indent=2)


def rewrite_assets(soup: BeautifulSoup, prefix: str) -> None:
    if not prefix:
        return
    for el in soup.find_all(True):
        for a in ("src", "href", "poster"):
            v = el.get(a)
            if v and v.startswith("assets/"):
                el[a] = prefix + v


def build_dom(lang: str) -> BeautifulSoup:
    soup = load_template()
    prepare(soup)
    if lang == "zh":
        return soup
    data = load_json("en.json")
    missing: set[str] = set()
    translate(soup, data["text"], data["kickers"], missing)
    translate_attrs(soup, data.get("attrs", {}), missing)
    if missing:
        raise SystemExit("en.json missing: " + json.dumps(sorted(missing), ensure_ascii=False, indent=2))
    localize_jsonld(soup, "en", data["meta"])
    return soup


def build_lang(lang: str, en_dom: BeautifulSoup | None = None) -> None:
    code, _, directory, _, _ = LANG_BY_CODE[lang]
    prefix = "../" if directory else ""
    if lang == "zh":
        soup = load_template()
        data = load_json("zh.json")
    elif lang == "en":
        soup = copy.deepcopy(en_dom)
        data = load_json("en.json")
    else:
        if en_dom is None:
            raise SystemExit("en DOM required")
        soup = copy.deepcopy(en_dom)
        data = load_json(f"{lang}.json")
        missing: set[str] = set()
        translate(soup, data["text"], data["kickers"], missing, source='en')
        translate_attrs(soup, data.get("attrs", {}), missing, source='en')
        if missing:
            raise SystemExit(f"{lang}.json missing: " + json.dumps(sorted(missing), ensure_ascii=False, indent=2))
        localize_jsonld(soup, lang, data["meta"])
    add_head(soup, lang, data["meta"])
    add_switcher(soup, lang, prefix)
    localize_media(soup, lang)
    rewrite_assets(soup, prefix)
    out_dir = os.path.join(ROOT, directory) if directory else ROOT
    os.makedirs(out_dir, exist_ok=True)
    out = os.path.join(out_dir, "index.html")
    html = str(soup)
    if not html.lstrip().lower().startswith("<!doctype"):
        html = "<!DOCTYPE html>\n" + html
    with open(out, "w", encoding="utf-8") as f:
        f.write(html)
    print("wrote", os.path.relpath(out, ROOT))


def write_sitemap() -> None:
    import datetime
    today = datetime.date.today().isoformat()
    urls = []
    for code, hl, directory, _, _ in LANGS:
        if code not in available_langs():
            continue
        loc = SITE + (directory + "/" if directory else "")
        links = []
        for c, h, d, _, _ in LANGS:
            if c not in available_langs():
                continue
            links.append(f'    <xhtml:link rel="alternate" hreflang="{h}" href="{SITE + (d + "/" if d else "")}"/>')
        links.append(f'    <xhtml:link rel="alternate" hreflang="x-default" href="{SITE}"/>')
        urls.append("  <url>\n    <loc>%s</loc>\n    <lastmod>%s</lastmod>\n%s\n  </url>" % (loc, today, "\n".join(links)))
    xml = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">\n' + "\n".join(urls) + "\n</urlset>\n"
    with open(os.path.join(ROOT, "sitemap.xml"), "w", encoding="utf-8") as f:
        f.write(xml)
    with open(os.path.join(ROOT, "robots.txt"), "w", encoding="utf-8") as f:
        f.write("User-agent: *\nAllow: /\nSitemap: %ssitemap.xml\n" % SITE)
    print("wrote sitemap.xml, robots.txt")


def main() -> None:
    global SITE
    ap = argparse.ArgumentParser()
    ap.add_argument("--lang")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--check", metavar="LANG")
    ap.add_argument(
        "--site",
        default=SITE,
        help="canonical base URL used in canonical/hreflang/sitemap (default: %(default)s)",
    )
    args = ap.parse_args()
    SITE = args.site if args.site.endswith("/") else args.site + "/"

    if args.check:
        if args.check != "en":
            raise SystemExit("only --check en is supported")
        data = load_json("en.json")
        soup = load_template()
        prepare(soup)
        missing: set[str] = set()
        translate(soup, data["text"], data["kickers"], missing)
        translate_attrs(soup, data.get("attrs", {}), missing)
        print(json.dumps(sorted(missing), ensure_ascii=False, indent=2))
        return

    en_dom = build_dom("en")
    if args.all:
        for code, *_ in LANGS:
            if code == "en":
                continue
            if code != "zh" and code not in available_langs():
                continue
            build_lang(code, en_dom)
        build_lang("en", en_dom)
        write_sitemap()
    elif args.lang:
        build_lang(args.lang, en_dom)
    else:
        ap.error("use --lang CODE, --all or --check en")


if __name__ == "__main__":
    main()
