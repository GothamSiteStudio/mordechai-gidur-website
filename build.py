import html as html_lib
import json
import re
from pathlib import Path


def read_json(path: str):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def write_file(path: Path, content: str):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def esc_attr(value) -> str:
    """Escape a value that will be placed inside an HTML attribute (quotes included)."""
    return html_lib.escape("" if value is None else str(value), quote=True)


def replace_placeholder(page: str, key: str, value) -> str:
    """Replace {key}. Values that land inside a tag are HTML-escaped so a quote
    in the copy (תמ"א, for example) cannot close the attribute."""
    token = "{" + key + "}"
    if token not in page:
        return page
    raw = "" if value is None else str(value)
    escaped = esc_attr(raw)
    out = []
    i = 0
    while True:
        j = page.find(token, i)
        if j < 0:
            out.append(page[i:])
            break
        head = page[:j]
        in_tag = head.rfind("<") > head.rfind(">")
        out.append(page[i:j])
        out.append(escaped if in_tag else raw)
        i = j + len(token)
    return "".join(out)


def apply_replacements(page: str, mapping: dict) -> str:
    for key, value in mapping.items():
        name = key[1:-1] if key.startswith("{") and key.endswith("}") else key
        page = replace_placeholder(page, name, value)
    return page


def breadcrumb_jsonld(crumbs):
    """crumbs: list of (name, absolute url or None). The current page may omit url."""
    items = []
    for i, (name, url) in enumerate(crumbs, start=1):
        item = {"@type": "ListItem", "position": i, "name": name}
        if url:
            item["item"] = url
        items.append(item)
    block = {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": items,
    }
    return ('    <script type="application/ld+json">\n    '
            + json.dumps(block, ensure_ascii=False, indent=4).replace("\n", "\n    ")
            + "\n    </script>")


SITE = "https://mordechaigidur.co.il"
OG_IMAGE_DEFAULT = f"{SITE}/pictures/hero-fence-site.jpeg"


def service_url(filename: str) -> str:
    """Clean, root-relative URL for a service page (no .html). e.g. iskurit.html -> /services/iskurit"""
    name = filename[:-5] if filename.endswith(".html") else filename
    return f"/services/{name}"


def city_url(filename: str) -> str:
    """Clean, root-relative URL for a city page (no .html). e.g. tel-aviv.html -> /service-areas/tel-aviv"""
    name = filename[:-5] if filename.endswith(".html") else filename
    return f"/service-areas/{name}"


def post_url(slug: str) -> str:
    """Clean, root-relative URL for a blog post (no .html)."""
    return f"/blog/{slug}"


# ---------- Contextual internal auto-linking ----------
# The first mention of a topic inside real body prose becomes a descriptive link to that
# topic's page. Deliberately conservative: never inside an existing <a>, never inside a
# heading/summary/caption, never inside a tag or attribute, at most one link per target
# per page and at most AUTOLINK_LIMIT links added per page.
_HEB = "א-ת"
AUTOLINK_LIMIT = 5

LINK_TOPICS = [
    # The services hub had no topic of its own and drew 0 impressions in 28 days: its
    # title was a restatement of "גידור אתרי בנייה", the term the homepage was given on
    # 2026-07-28, so Google had no separate intent to rank it for. Meanwhile
    # "עבודות גידור" is the site's only orphan intent - 83 impressions at 26.7 in 28d
    # (2026-07-10..2026-08-06), 82 of them landing on the homepage, zero clicks, no page
    # of its own. The hub is what that query is asking for, so it takes the term here
    # too and the prose mentions stop pointing nowhere in particular.
    # Nests with nothing: bare "גידור" is not a topic, so no phrase splits in two.
    ("/services/", ["עבודות גידור"]),
    ("/services/iskurit", ["גדרות איסכורית", "איסכורית"]),
    ("/services/panel", ["גדר פאנל", "גדרות פאנל", "גידור פאנל", "פאנלים מודולריים"]),
    ("/services/reshet", ["גדר רשת", "גדרות רשת"]),
    ("/services/temporary-fencing", ["השכרת גדרות", "השכרת גדר", "גידור זמני", "גדר זמנית"]),
    ("/services/gates", ["שערים לאתרי בנייה", "שערים לאתרי בניה", "שערי הזזה", "שער הזזה",
                         "מחסום זרוע", "שערים"]),
    ("/services/passages", ["מעברי הולכי רגל", "מעבר להולכי רגל", "מעברים בטוחים",
                            "מעבר מקורה", "מנהרת מעבר"]),
    ("/services/tree-protection", ["הגנת עצים", "הגנה על עצים", "כלובי הגנה", "כלוב הגנה"]),
    ("/services/branding", ["מיתוג גדרות", "מיתוג הגדר", "מיתוג גדר", "חיפוי יוטה"]),
    # Bare "שילוט" moved to /blog/safety-signage-construction (see below). The three
    # qualified phrases stay here: each starts at the same offset as the bare term, so
    # the exact-start tie is broken by length and this page still wins them.
    ("/services/signage", ["שילוט בטיחות", "שילוט אזהרה", "שלטי אזהרה", "שילוט תקני"]),
    ("/blog/gidur-price-guide", ["כמה עולה גידור", "עלות הגידור", "מחיר הגידור",
                                 "מחירי הגידור", "מחירי גידור", "עלויות הגידור"]),
    # Absorbed /blog/fencing-standards-safety on 2026-08-09. That page was a strict
    # content subset of this one and drew 0 impressions in 90 days while this page drew
    # 417 at pos 14.5; its four standards phrases now point here so the anchors keep
    # working and stop feeding a suppressed duplicate.
    ("/blog/construction-fencing-law", ["תקנות הבטיחות בעבודה", "תקנות הבטיחות",
                                        "חובת הגידור", "חובת גידור", "דרישות החוק",
                                        "תקני הבטיחות", "תקני בטיחות", "עמידה בתקנים",
                                        "התקנים הישראליים"]),
    # Takes the two bare head terms of the signage cluster. 28d GSC, every query where
    # both pages surface, this page vs /services/signage:
    #   "שילוט לאתרי בניה"  72 imp @ 28.9  vs  48 @ 67.4
    #   "שלט באתר בניה"     47 imp @ 16.2  vs   5 @ 75.2
    #   "שלטים לאתרי בניה"  51 imp @ 31.3  vs   4 @ 68.3
    #   "שלט לאתר בניה"     40 imp @ 23.5  vs   3 @ 70.0
    # ~302 impressions at 16-34 here against ~76 at 58-75 there. Bare "שילוט" matches
    # inside "שילוט לאתרי בניה" / "שילוט על בניין" etc., so it is the term that decides
    # where the cluster's prose mentions point - it belongs to the page Google ranks.
    # "שלטים" added for the same reason (83 impressions on "שלטים ל..." phrasings, all
    # landing here). "שלטי אזהרה" is unaffected: the guard is (?<![א-ת])...(?![א-ת]),
    # so "שלטי" cannot match inside "שלטים".
    ("/blog/safety-signage-construction", ["שילוט חובה", "שלטי בטיחות",
                                           "שילוט", "שלטים"]),
    # The signage cluster (~330 impressions/28d) was carried by one page. 28d GSC:
    # "שלט באתר בניה" 47 impressions at 16.17 and "שלט לאתר בניה" 40 at 23.45, both
    # on /blog/safety-signage-construction, while /services/signage sits at 70-75 on
    # the same terms. This guide takes the project-sign half of the cluster (the
    # planning-and-building requirement) so the two pages stop competing for it.
    # None of these phrases nests inside another owner's phrase - /services/signage
    # owns "שילוט אזהרה", safety-signage owns bare "שילוט", "שלטים" and "שלטי בטיחות"
    # - so no phrase splits into two adjacent anchors.
    ("/blog/construction-site-project-sign", ["שלט הפרויקט", "שלט אתר הבנייה",
                                              "שלט אתר בנייה"]),
    ("/blog/temporary-mesh-fence", ["גדר רשת זמנית", "גדרות רשת ניידות"]),
    # "גדר פח" sat on /services/iskurit, which Google ranks 48.2 for it, while this
    # guide ranks 8.96 on 125 impressions - the best position on the site for a real
    # head term. One owner per head term, and it is the page Google already chose.
    # It won no anchor on the service page either way (self_url excluded it there),
    # so this is a latent-correctness fix: it decides where the NEXT mention points.
    # "גדר פח איסכורית" is listed so it matches whole - without it the two owners
    # would split one phrase into two adjacent anchors. "פח איסכורית" is deliberately
    # NOT listed: it would hand the word איסכורית itself to this page.
    ("/blog/metal-sheet-fence", ["גדר פח איסכורית", "גדר פח", "גדרות פח"]),
    # Same move as "גדר פח" above, on the site's two biggest commercial terms.
    # 28d GSC: "גדר איסכורית" 195 impressions - this guide holds 180 of them at
    # position 12.97, while /services/iskurit sits at 58.5; "גידור איסכורית" 145
    # impressions, 127 of them here at 14.43.
    # CORRECTED 2026-09-11. This block used to say the service page was stuck on a
    # stale crawl behind a legacy hyphenated-domain canonical, so anchors could not
    # fix it. Both halves were false: URL Inspection on 2026-08-12 read lastCrawlTime
    # 2026-07-31 and googleCanonical == userCanonical on this host, and
    # mordechai-gidur.co.il does not resolve at all (NXDOMAIN). The service page is
    # crawled and earning (28d to 2026-09-08: 348 impressions, 3 clicks, pos 38.2,
    # up from 166 at 43.7). The ownership call still stands on Google's own choice
    # (this guide 12.0 vs the service page 56.0 on "גדר איסכורית"), but neither term
    # is buyer demand: 28d to 2026-09-08, "גדר איסכורית" 301 impressions, 89%
    # desktop, active all 28 days, CV 0.22, 0 clicks; "גידור איסכורית" 160, 100%
    # desktop, CV 0.21, 0 clicks. That is a rank tracker, so re-pointing these two
    # phrases between pages moves a tracker's reading, not a customer.
    # One owner per head term, and it is the page Google already chose.
    # The bare "איסכורית" and the plural "גדרות איסכורית" deliberately STAY on the
    # service page: bare "איסכורית" is the commercial one-word term (32 impressions,
    # position 37.3, all on the service page) and the plural draws none at all.
    # Precedence is earliest match position, so "גדר איסכורית" beats the bare
    # "איסכורית" nested inside it and no phrase splits into two adjacent anchors.
    ("/blog/iskurit-vs-panel", ["גדר איסכורית", "גידור איסכורית",
                                "איסכורית או פאנל", "בחירת סוג הגדר"]),
]

_AUTOLINK_SKIP_TAGS = ("h1", "h2", "h3", "h4", "h5", "h6", "summary", "th", "figcaption")
_TAG_RE = re.compile(r"<[^>]*>")


def _autolink_text(text, patterns, added, limit):
    """Link the first eligible mention inside one plain-text node."""
    if not text.strip():
        return text
    out = ""
    cursor = 0
    while len(added) < limit:
        best = None
        for url, pat in patterns.items():
            if url in added:
                continue
            m = pat.search(text, cursor)
            if m is None:
                continue
            if (best is None or m.start() < best[0].start()
                    or (m.start() == best[0].start() and len(m.group(0)) > len(best[0].group(0)))):
                best = (m, url)
        if best is None:
            break
        m, url = best
        out += text[cursor:m.start()] + f'<a href="{url}">{m.group(0)}</a>'
        cursor = m.end()
        added.append(url)
    return out + text[cursor:]


_HREF_RE = re.compile(r'<a\b[^>]*?href\s*=\s*"([^"#?]*)', re.I)


def existing_links(*html_blocks):
    """Internal hrefs already present in the given HTML, so we never link the same
    target twice on one page (some JSON prose already carries hand-written links)."""
    found = set()
    for block in html_blocks:
        if block:
            found.update(h.rstrip("/") or "/" for h in _HREF_RE.findall(block) if h.startswith("/"))
    return found


def autolink(html: str, self_url: str = "", skip_urls=(), limit: int = AUTOLINK_LIMIT):
    """Add first-mention contextual links to a block of already-rendered body prose."""
    skip = {u.rstrip("/") or "/" for u in skip_urls} | set(skip_urls)
    skip |= existing_links(html)
    topics = [(u, ph) for u, ph in LINK_TOPICS if u != self_url and u not in skip]
    if not topics or limit <= 0:
        return html
    # The Hebrew-letter guards must wrap the WHOLE alternation, otherwise a longer
    # alternative can match mid-word (e.g. "שילוט בטיחות" inside "שילוט בטיחותי") and
    # the anchor would cut a word in half.
    patterns = {
        url: re.compile(f"(?<![{_HEB}])(?:"
                        + "|".join(re.escape(p) for p in sorted(phrases, key=len, reverse=True))
                        + f")(?![{_HEB}])")
        for url, phrases in topics
    }

    parts = []
    added = []
    a_depth = 0
    skip_depth = 0
    pos = 0
    for m in _TAG_RE.finditer(html):
        chunk = html[pos:m.start()]
        parts.append(_autolink_text(chunk, patterns, added, limit)
                     if (a_depth == 0 and skip_depth == 0) else chunk)
        tag = m.group(0)
        parts.append(tag)
        name = re.match(r"</?\s*([a-zA-Z0-9]+)", tag)
        if name and not tag.endswith("/>"):
            n = name.group(1).lower()
            closing = tag.startswith("</")
            if n == "a":
                a_depth = max(0, a_depth + (-1 if closing else 1))
            elif n in _AUTOLINK_SKIP_TAGS:
                skip_depth = max(0, skip_depth + (-1 if closing else 1))
        pos = m.end()
    tail = html[pos:]
    parts.append(_autolink_text(tail, patterns, added, limit)
                 if (a_depth == 0 and skip_depth == 0) else tail)
    return "".join(parts)


def _render_link_list(links, indent=8, icon="fas fa-link"):
    """links = [{"url", "label", "note"?}] -> styled <ul class="article-list">."""
    if not links:
        return ""
    pad = " " * indent
    parts = [f'{pad}<ul class="article-list">']
    for link in links:
        note = f' · {link["note"]}' if link.get("note") else ""
        parts.append(f'{pad}    <li><i class="{icon}" aria-hidden="true"></i> '
                     f'<a href="{link["url"]}">{link["label"]}</a>{note}</li>')
    parts.append(f"{pad}</ul>")
    return "\n".join(parts)


# ---------- Shared content blocks (tables, figures) ----------
# Official per-meter prices from the client's Facebook ad (Dec 2026).
# The cards state a length bracket, "המחיר למטר", the amount, and "כולל התקנה".
# They are not labeled by fence type. The ad headline is "כל סוגי הגידור".
# (label, price ILS per meter, min meters, max meters or None)
PRICE_TIERS = (
    ("מ-50 מטר עד 100 מטר", "110", 50, 100),
    ("מ-100 מטר עד 150 מטר", "100", 100, 150),
    ("מ-150 מטר ומעלה", "80", 150, None),
)


def _render_price_cards(indent=8):
    """The three advertised prices, in the ad's own words."""
    pad = " " * indent
    inner = pad + "    "
    cards = []
    for label, price, _min_m, _max_m in PRICE_TIERS:
        cards.append(
            f"""{inner}<article class="price-card">
{inner}    <p class="price-range">{label}</p>
{inner}    <p class="price-label">המחיר למטר</p>
{inner}    <p class="price-amount">{price} <span class="price-currency">₪</span></p>
{inner}    <p class="price-includes">כולל התקנה</p>
{inner}</article>"""
        )
    return f"{pad}<div class=\"price-board\">\n" + "\n".join(cards) + f"\n{pad}</div>"


def _price_offer(label, price, min_m, max_m):
    quantity = {"@type": "QuantitativeValue", "minValue": min_m, "unitCode": "MTR"}
    if max_m is not None:
        quantity["maxValue"] = max_m
    return {
        "@type": "Offer",
        "name": f"גידור, {label}",
        "description": f"המחיר למטר {price} ₪, {label}, כולל התקנה",
        "price": price,
        "priceCurrency": "ILS",
        "eligibleQuantity": quantity,
        "priceSpecification": {
            "@type": "UnitPriceSpecification",
            "price": price,
            "priceCurrency": "ILS",
            "unitText": "מטר",
            "referenceQuantity": {
                "@type": "QuantitativeValue",
                "value": 1,
                "unitCode": "MTR",
            },
        },
    }


def _official_offers():
    return [_price_offer(*tier) for tier in PRICE_TIERS]


def _offer_schema_block(service_name):
    """Service + Offer/priceSpecification for the three advertised prices only."""
    block = {
        "@context": "https://schema.org",
        "@type": "Service",
        "name": service_name,
        "provider": {"@id": f"{SITE}/#business"},
        "areaServed": "ישראל",
        "offers": _official_offers(),
    }
    return ('    <script type="application/ld+json">\n    '
            + json.dumps(block, ensure_ascii=False, indent=4).replace("\n", "\n    ")
            + "\n    </script>")


def _offers_suffix():
    """JSON fragment inserted into an existing Service node."""
    rendered = json.dumps(_official_offers(), ensure_ascii=False, indent=8)
    # Keep the array indented as a property value inside the Service object.
    return ",\n        \"offers\": " + rendered.replace("\n", "\n        ")


def _append_paragraphs(html, paragraphs, price_cards, pad, indent):
    items = list(paragraphs or [])
    if price_cards and items:
        html.append(f"{pad}<p>{items[0]}</p>")
        html.append(_render_price_cards(indent))
        items = items[1:]
    elif price_cards:
        html.append(_render_price_cards(indent))
    for paragraph in items:
        html.append(f"{pad}<p>{paragraph}</p>")


def _render_table(table, indent=8):
    """Render a styled data table. table = {"headers": [...], "rows": [[...], ...]}"""
    pad = " " * indent
    inner = pad + "    "
    parts = [f'{pad}<div class="table-wrap">', f'{inner}<table class="article-table">']
    headers = table.get("headers", [])
    if headers:
        parts.append(f'{inner}    <thead><tr>' + "".join(f"<th>{h}</th>" for h in headers) + "</tr></thead>")
    parts.append(f'{inner}    <tbody>')
    for row in table.get("rows", []):
        parts.append(f'{inner}        <tr>' + "".join(f"<td>{c}</td>" for c in row) + "</tr>")
    parts.append(f'{inner}    </tbody>')
    parts.append(f'{inner}</table>')
    parts.append(f'{pad}</div>')
    return "\n".join(parts)


def _webp_sibling(src: str) -> str:
    """Root-relative .webp next to a raster, when that file exists. Otherwise empty."""
    if not src or src.startswith(("data:", "http://", "https://")):
        return ""
    clean = src.split("?", 1)[0].split("#", 1)[0]
    rel = clean.lstrip("/")
    if not rel:
        return ""
    candidate = Path(rel).with_suffix(".webp")
    if not candidate.is_file():
        return ""
    return ("/" if clean.startswith("/") else "") + candidate.as_posix()


def _image_size(src: str):
    """Pixel size of a local JPEG or PNG, so content images can reserve space. None if unknown."""
    if not src or src.startswith(("data:", "http://", "https://")):
        return None
    path = Path(src.split("?", 1)[0].split("#", 1)[0].lstrip("/"))
    if not path.is_file():
        return None
    data = path.read_bytes()
    if data.startswith(b"\x89PNG\r\n\x1a\n") and len(data) >= 24:
        import struct
        return struct.unpack(">II", data[16:24])
    if data[:2] != b"\xff\xd8":
        return None
    import struct
    i = 2
    while i + 9 < len(data):
        if data[i] != 0xFF:
            i += 1
            continue
        marker = data[i + 1]
        if marker in (0xC0, 0xC1, 0xC2):
            height, width = struct.unpack(">HH", data[i + 5:i + 9])
            return width, height
        if marker in (0xD8, 0xD9):
            i += 2
            continue
        if i + 4 > len(data):
            break
        seglen = struct.unpack(">H", data[i + 2:i + 4])[0]
        i += 2 + seglen
    return None


def _variant_url(webp_url: str, width: int) -> str:
    """Root-relative resized sibling, e.g. hero.webp -> hero-480.webp, when the file exists."""
    if not webp_url:
        return ""
    clean = webp_url.split("?", 1)[0].split("#", 1)[0]
    path = Path(clean.lstrip("/"))
    variant = path.with_name(f"{path.stem}-{width}.webp")
    if not variant.is_file():
        return ""
    return "/" + variant.as_posix()


def _webp_srcset(src: str) -> str:
    """srcset of the webp plus any generated 480/800/960 widths. Empty when there is no webp."""
    webp = _webp_sibling(src)
    if not webp:
        return ""
    size = _image_size(src)
    full_w = size[0] if size else None
    parts = []
    for width in (480, 800, 960):
        if full_w and width >= full_w:
            continue
        url = _variant_url(webp, width)
        if url:
            parts.append(f"{url} {width}w")
    if full_w:
        parts.append(f"{webp} {full_w}w")
    else:
        parts.append(webp)
    return ", ".join(parts)


def _img_markup(src, alt, title, attrs="", sizes=""):
    """img, wrapped in picture/webp when a sibling .webp exists. The jpeg/png stays the fallback.
    alt/title/src are escaped so a quote in the copy cannot break the tag."""
    img = (f'<img src="{esc_attr(src)}" alt="{esc_attr(alt)}" title="{esc_attr(title)}"{attrs}>')
    srcset = _webp_srcset(src)
    if not srcset:
        return img
    size_attr = f' sizes="{esc_attr(sizes)}"' if sizes else ""
    return (f'<picture><source srcset="{esc_attr(srcset)}"{size_attr} type="image/webp">'
            f'{img}</picture>')


def _render_figure(image, indent=8):
    """Render a content image. image = {"src", "alt", "title"?, "caption"?}"""
    pad = " " * indent
    title = image.get("title", image["alt"])
    caption = image.get("caption")
    dims = ""
    if image.get("width") and image.get("height"):
        dims = f' width="{image["width"]}" height="{image["height"]}"'
    else:
        size = _image_size(image["src"])
        if size:
            dims = f' width="{size[0]}" height="{size[1]}"'
    img = _img_markup(image["src"], image["alt"], title,
                      f'{dims} loading="lazy" decoding="async"',
                      sizes="(max-width: 768px) 92vw, 720px")
    parts = [f'{pad}<figure class="article-figure">',
             f'{pad}    {img}']
    if caption:
        parts.append(f'{pad}    <figcaption>{caption}</figcaption>')
    parts.append(f'{pad}</figure>')
    return "\n".join(parts)


def _render_hero_figure(image, indent=24):
    """Above-the-fold service hero image: explicit dimensions, high fetch priority, no lazy loading."""
    if not image:
        return ""
    pad = " " * indent
    title = image.get("title", image["alt"])
    caption = image.get("caption")
    dims = ""
    if image.get("width") and image.get("height"):
        dims = f' width="{image["width"]}" height="{image["height"]}"'
    else:
        size = _image_size(image["src"])
        if size:
            dims = f' width="{size[0]}" height="{size[1]}"'
    img = _img_markup(image["src"], image["alt"], title,
                      f'{dims} fetchpriority="high" decoding="async"',
                      sizes="(max-width: 768px) 100vw, 800px")
    parts = [f'{pad}<figure class="article-figure service-hero-figure">',
             f'{pad}    {img}']
    if caption:
        parts.append(f'{pad}    <figcaption>{caption}</figcaption>')
    parts.append(f'{pad}</figure>')
    return "\n".join(parts)


def _hero_preload(src):
    """Preload tag for the page's LCP image; empty when the page has no hero image.
    Prefers a responsive webp srcset so a phone does not download the full-size file."""
    if not src:
        return ""
    webp = _webp_sibling(src)
    href = webp or src
    srcset = _webp_srcset(src) if webp else ""
    if srcset:
        return (f'    <link rel="preload" as="image" href="{esc_attr(href)}" type="image/webp" '
                f'imagesrcset="{esc_attr(srcset)}" imagesizes="(max-width: 768px) 100vw, 800px" '
                f'fetchpriority="high">')
    return f'    <link rel="preload" as="image" href="{esc_attr(href)}" fetchpriority="high">'


def _hero_background_style(src: str) -> str:
    """Darkened cover image. The second background-image adds webp via image-set and
    repeats the gradient, so a browser that drops image-set keeps the jpeg declaration."""
    gradient = "linear-gradient(rgba(0,0,0,0.55), rgba(0,0,0,0.55))"
    plain = f"{gradient}, url('{src}')"
    style = f"background-image: {plain}; background-size: cover; background-position: center;"
    webp = _webp_sibling(src)
    if not webp:
        return style
    layered = (f"{gradient}, image-set(url('{webp}') type('image/webp'), "
               f"url('{src}') type('image/jpeg'))")
    return (f"background-image: {plain}; background-image: {layered}; "
            f"background-size: cover; background-position: center;")


# ---------- City page content blocks (enriched local content) ----------
def _render_city_sections(sections, indent=8):
    pad = " " * indent
    html = []
    for s in sections:
        html.append(f'{pad}<h2>{s["heading"]}</h2>')
        _append_paragraphs(html, s.get("paragraphs", []), s.get("price_cards"), pad, indent)
        if s.get("list"):
            html.append(f'{pad}<ul class="article-list">')
            for it in s["list"]:
                html.append(f'{pad}    <li><i class="fas fa-check" aria-hidden="true"></i> {it}</li>')
            html.append(f'{pad}</ul>')
        if s.get("table"):
            html.append(_render_table(s["table"], indent))
        if s.get("image"):
            html.append(_render_figure(s["image"], indent))
    return "\n".join(html)


def _render_city_recommended(recommended, city_name, indent=8):
    if not recommended:
        return ""
    pad = " " * indent
    parts = [f'{pad}<h2>שירותי הגידור המומלצים ב{city_name}</h2>',
             f'{pad}<ul class="article-list">']
    for r in recommended:
        parts.append(
            f'{pad}    <li><i class="fas fa-check" aria-hidden="true"></i> '
            f'<a href="{service_url(r["filename"])}"><strong>{r["label"]}</strong></a> · {r["reason"]}</li>'
        )
    parts.append(f'{pad}</ul>')
    return "\n".join(parts)


def _render_city_faq(faq, indent=8):
    if not faq:
        return ""
    pad = " " * indent
    parts = [f'{pad}<h2>שאלות נפוצות: גידור אתרי בנייה</h2>', f'{pad}<div class="blog-faq">']
    for f in faq:
        parts.append(f'{pad}    <details class="blog-faq-item">')
        parts.append(f'{pad}        <summary>{f["q"]}</summary>')
        parts.append(f'{pad}        <div class="blog-faq-answer"><p>{f["a"]}</p></div>')
        parts.append(f'{pad}    </details>')
    parts.append(f'{pad}</div>')
    return "\n".join(parts)


def _city_faq_schema(faq):
    if not faq:
        return ""
    import json as _json
    block = {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [
            {"@type": "Question", "name": f["q"],
             "acceptedAnswer": {"@type": "Answer", "text": f["a"]}}
            for f in faq
        ],
    }
    return ('    <script type="application/ld+json">\n    '
            + _json.dumps(block, ensure_ascii=False, indent=4).replace("\n", "\n    ")
            + "\n    </script>")


def _nearby_cities(pages, index, count=5):
    """Cities to cross-link from the page at `index`: same region first, then a stable
    round-robin over the rest so every city receives a comparable number of inbound links."""
    page = pages[index]
    picked = [p for i, p in enumerate(pages)
              if i != index and p["region"] == page["region"]][:count]
    picked_names = {p["filename"] for p in picked}
    step = 1
    while len(picked) < count and step < len(pages):
        cand = pages[(index + step) % len(pages)]
        if cand["filename"] != page["filename"] and cand["filename"] not in picked_names:
            picked.append(cand)
            picked_names.add(cand["filename"])
        step += 1
    return picked[:count]


def _render_nearby_cities(pages, index, indent=8):
    page = pages[index]
    near = _nearby_cities(pages, index)
    if not near:
        return ""
    pad = " " * indent
    same_region = any(c["region"] == page["region"] for c in near)
    if same_region:
        heading = f'אזורי שירות נוספים בסביבת {page["city_name"]}'
        lead = ('הצוותים שלנו עובדים גם ביישובים הסמוכים, ולעיתים קרובות באותו שבוע עבודה. '
                'אם הפרויקט שלכם מתפרס על יותר מאתר אחד, נשמח לתאם גידור לכולם יחד:')
    else:
        heading = "אזורי שירות נוספים ברחבי הארץ"
        lead = (f'מעבר ל{page["city_name"]} אנחנו מגדרים אתרי בנייה בכל הארץ. '
                'אם יש לכם פרויקטים נוספים ביישובים אחרים, אפשר לתאם את כולם מול אותו צוות:')
    links = [{"url": city_url(c["filename"]),
              "label": f'גידור אתרי בנייה ב{c["city_name"]}',
              "note": c["region"]} for c in near]
    return (f"{pad}<h2>{heading}</h2>\n{pad}<p>{lead}</p>\n"
            + _render_link_list(links, indent, icon="fas fa-map-marker-alt"))


def _render_city_related_posts(posts, index, count=3, indent=8):
    """Three guides per city page, rotated so all posts get inbound links."""
    if not posts:
        return ""
    pad = " " * indent
    chosen = [posts[(index * count + k) % len(posts)] for k in range(min(count, len(posts)))]
    links = [{"url": post_url(p["slug"]), "label": p["title"], "note": p["read_time"]}
             for p in chosen]
    return (f'{pad}<h2>מדריכים שיעזרו לכם לבחור</h2>\n'
            f'{pad}<p>ריכזנו בבלוג מדריכים מקצועיים שמסבירים איך בוחרים גדר, מה עולה גידור אתר '
            f'ומה מחייבות התקנות. שווה לקרוא לפני שסוגרים ספק:</p>\n'
            + _render_link_list(links, indent, icon="fas fa-book-open"))


def _render_city_helpful_links(city_name, indent=8):
    # NB: /service-areas/ is deliberately absent, the breadcrumb at the top of every
    # city page already links it, and we keep to one link per target per page.
    pad = " " * indent
    links = [
        {"url": "/services/", "label": "כל שירותי הגידור שלנו",
         "note": "איסכורית, פאנל, רשת, שערים, מעברים, מיתוג ושילוט"},
        {"url": "/blog/", "label": "הבלוג: מדריכים ומידע מקצועי",
         "note": "מחירים, תקנים, בטיחות ובחירת סוג גדר"},
    ]
    return (f'{pad}<h2>קישורים שימושיים</h2>\n'
            f'{pad}<p>לפני שמזמינים גידור ב{city_name} כדאי להשוות בין הפתרונות ולוודא '
            f'שהאתר עומד בדרישות. שלושת העמודים האלה מרכזים את כל מה שצריך:</p>\n'
            + _render_link_list(links, indent))


# ---------- City pages ----------
def build_city_pages():
    pages = read_json("data.json")
    posts = sorted(read_json("data_blog.json"), key=lambda p: p["date"], reverse=True)
    template = Path("template_city.html").read_text(encoding="utf-8")
    output_dir = Path("service-areas")
    output_dir.mkdir(exist_ok=True)

    for index, page in enumerate(pages):
        canonical = f"{SITE}/service-areas/{page['filename'][:-5]}"
        faq = page.get("faq", [])
        recommended = page.get("recommended", [])
        extra_sections = _render_city_sections(page.get("sections", []))
        recommended_block = _render_city_recommended(recommended, page["city_name"])
        faq_block = _render_city_faq(faq)
        faq_schema = _city_faq_schema(faq)
        nearby_cities = _render_nearby_cities(pages, index)
        related_posts = _render_city_related_posts(posts, index)
        helpful_links = _render_city_helpful_links(page["city_name"])
        # Keep to one link per target per page: anything the curated blocks on this page
        # already link must not be auto-linked again in the prose.
        curated = existing_links(recommended_block, nearby_cities, related_posts,
                                 helpful_links, faq_block)
        # Only show the CTA once the page actually has enriched content below the intro.
        cta_block = CTA_BOX if (page.get("sections") or faq) else ""

        # Contextual first-mention links across the page's own prose (intro + sections).
        prose = autolink(
            f'<p>{page["unique_paragraph_1"]}</p>\n<p>{page["unique_paragraph_2"]}</p>\n'
            + extra_sections,
            skip_urls=curated,
        )
        para_1, rest = prose.split("</p>\n", 1)
        para_2, extra_sections = rest.split("</p>\n", 1)
        unique_paragraph_1 = para_1[3:]
        unique_paragraph_2 = para_2[3:]

        breadcrumb = breadcrumb_jsonld([
            ("דף הבית", f"{SITE}/"),
            ("אזורי שירות", f"{SITE}/service-areas/"),
            (page["city_name"], canonical),
        ])
        new_content = apply_replacements(template, {
            "extra_sections": extra_sections,
            "recommended_block": recommended_block,
            "nearby_cities": nearby_cities,
            "related_posts": related_posts,
            "helpful_links": helpful_links,
            "faq_block": faq_block,
            "cta_block": cta_block,
            "faq_schema": faq_schema,
            "breadcrumb_jsonld": breadcrumb,
            "canonical": canonical,
            "og_image": OG_IMAGE_DEFAULT,
            "city_name": page["city_name"],
            "region": page["region"],
            "seo_desc_start": page["seo_desc_start"],
            "unique_paragraph_1": unique_paragraph_1,
            "unique_paragraph_2": unique_paragraph_2,
        })

        filename = output_dir / page["filename"]
        write_file(filename, new_content)
        print(f"Created city page: {filename}")


# ---------- Service pages ----------
def _render_links(items, indent=0, exclude=None):
    pad = " " * indent
    lines = []
    for item in items:
        if exclude and item["filename"] == exclude:
            continue
        lines.append(f'{pad}<li><a href="{service_url(item["filename"])}">{item["service_name"]}</a></li>')
    return "\n".join(lines)


def _render_benefits(items, indent=0):
    pad = " " * indent
    return "\n".join(f'{pad}<li><i class="fas fa-check" aria-hidden="true"></i> {text}</li>' for text in items)


def _render_list(items, indent=0):
    pad = " " * indent
    return "\n".join(f"{pad}<li>{text}</li>" for text in items)


def _render_specs(items, indent=0):
    pad = " " * indent
    row_pad = pad + "    "
    rows = []
    for spec in items:
        rows.append(
            f"""{pad}<div class="spec-row">
{row_pad}<span class="spec-label">{spec["label"]}</span>
{row_pad}<span class="spec-value">{spec["value"]}</span>
{pad}</div>"""
        )
    return "\n".join(rows)


def _render_related(items, indent=0):
    pad = " " * indent
    card_pad = pad + "    "
    cards = []
    for rel in items:
        cards.append(
            f"""{pad}<a href="{service_url(rel["filename"])}" class="related-service-card">
{card_pad}<i class="{rel["icon"]}" aria-hidden="true"></i>
{card_pad}<h4>{rel["title"]}</h4>
{pad}</a>"""
        )
    return "\n".join(cards)


def _render_service_city_links(svc, cities, index, per_service=10, indent=16):
    """Service -> city cross-links, rotated so every city page is covered across the services."""
    if not cities:
        return ""
    pad = " " * indent
    offset = (index * per_service) % len(cities)
    chosen = [cities[(offset + k) % len(cities)] for k in range(min(per_service, len(cities)))]
    name = svc["service_name"]
    links = [{"url": city_url(c["filename"]), "label": f'{name} ב{c["city_name"]}',
              "note": c["region"]} for c in chosen]
    return f"""{pad}<h2 class="section-title">{name} בכל רחבי הארץ</h2>
{pad}<p>אנחנו מספקים {name} לאתרי בנייה בפריסה ארצית, עם צוותי התקנה שמגיעים לאתר בהתראה קצרה.
{pad}    אלה חלק מהיישובים שבהם אנחנו עובדים באופן שוטף:</p>
{_render_link_list(links, indent, icon="fas fa-map-marker-alt")}
{pad}<p>לא מצאתם את היישוב שלכם? ריכזנו את הרשימה המלאה בעמוד <a href="/service-areas/">אזורי השירות</a>,
{pad}    ולמידע מקצועי לפני קבלת החלטה כדאי לעיין ב<a href="/blog/">בלוג המקצועי</a> שלנו.</p>"""


def build_service_pages():
    services = read_json("data_services.json")
    cities = read_json("data.json")
    template = Path("template_service.html").read_text(encoding="utf-8")
    output_dir = Path("services")
    output_dir.mkdir(exist_ok=True)

    primary_menu = [s for s in services if s.get("menu_group") == "primary"]
    secondary_menu = [s for s in services if s.get("menu_group") != "primary"]
    footer_services = services[:6]

    for svc_index, svc in enumerate(services):
        menu_primary_links = _render_links(primary_menu, indent=32)
        menu_secondary_links = _render_links(secondary_menu, indent=32)
        benefits_list = _render_benefits(svc["benefits"], indent=24)
        uses_list = _render_list(svc["uses"], indent=24)
        spec_rows = _render_specs(svc["specs"], indent=28)
        sidebar_links = _render_links(services, indent=28, exclude=svc["filename"])
        footer_service_links = _render_links(footer_services, indent=24)
        related_cards = _render_related(svc["related"], indent=20)
        # Optional enriched content + FAQ (durable, JSON-driven; mirrors city pages).
        extra_sections = _render_city_sections(svc.get("sections", []))
        faq_block = _render_city_faq(svc.get("faq", []))
        faq_schema = _city_faq_schema(svc.get("faq", []))
        hero_image = svc.get("hero_image")
        hero_figure = _render_hero_figure(hero_image)
        top_cta = _render_top_cta(svc.get("cta_top"), indent=24).rstrip("\n")
        hero_preload = _hero_preload(hero_image["src"] if hero_image else "")
        city_links = _render_service_city_links(svc, cities, svc_index)

        # One link per target per page: skip the page itself and whatever the curated
        # blocks on this page (related cards, city links, FAQ) already link to.
        self_url = service_url(svc["filename"])
        curated = existing_links(related_cards, city_links, faq_block) | {"/services/"}
        prose = autolink(
            f'<p>{svc["intro_paragraph"]}</p>\n<p>{svc["uses_intro"]}</p>\n' + extra_sections,
            self_url=self_url, skip_urls=curated,
        )
        para_1, rest = prose.split("</p>\n", 1)
        para_2, extra_sections = rest.split("</p>\n", 1)
        intro_paragraph = para_1[3:]
        uses_intro = para_2[3:]

        breadcrumb = breadcrumb_jsonld([
            ("דף הבית", f"{SITE}/"),
            ("שירותים", f"{SITE}/services/"),
            (svc["service_name"], svc["canonical"]),
        ])
        replacements = {
            "{breadcrumb_jsonld}": breadcrumb,
            "{city_links}": city_links,
            "{hero_figure}": hero_figure,
            "{top_cta}": top_cta,
            "{hero_preload}": hero_preload,
            "{extra_sections}": extra_sections,
            "{faq_block}": faq_block,
            "{faq_schema}": faq_schema,
            "{meta_title}": svc["meta_title"],
            "{meta_description}": svc["meta_description"],
            "{meta_keywords}": svc["meta_keywords"],
            "{canonical}": svc["canonical"],
            # og:image follows the page's own hero where it has one
            "{og_image}": (f"{SITE}" + hero_image["src"]) if hero_image else OG_IMAGE_DEFAULT,
            "{service_name}": svc["service_name"],
            "{schema_description}": svc["schema_description"],
            "{offers_suffix}": _offers_suffix() if svc.get("official_prices") else "",
            "{hero_title}": svc["hero_title"],
            "{hero_subtitle}": svc["hero_subtitle"],
            "{intro_heading}": svc["intro_heading"],
            "{intro_paragraph}": intro_paragraph,
            "{benefits_heading}": svc["benefits_heading"],
            "{benefits_list}": benefits_list,
            "{uses_heading}": svc["uses_heading"],
            "{uses_intro}": uses_intro,
            "{uses_list}": uses_list,
            "{specs_heading}": svc["specs_heading"],
            "{spec_rows}": spec_rows,
            "{cta_heading}": svc["cta_heading"],
            "{cta_text}": svc["cta_text"],
            "{related_heading}": svc["related_heading"],
            "{related_cards}": related_cards,
            "{menu_primary_links}": menu_primary_links,
            "{menu_secondary_links}": menu_secondary_links,
            "{sidebar_links}": sidebar_links,
            "{footer_service_links}": footer_service_links,
        }

        new_content = template
        pending = {k: v for k, v in replacements.items() if k != "{og_image}"}
        new_content = apply_replacements(new_content, pending)

        # og:image last, so a service with no hero_image can still share the first
        # picture the finished page actually shows rather than the site default.
        og_image = replacements["{og_image}"]
        if og_image == OG_IMAGE_DEFAULT:
            first = re.search(r'src="(?:\.\./|/)?(pictures/[^"]+\.(?:jpe?g|png|webp))"', new_content)
            if first:
                og_image = f"{SITE}/{first.group(1)}"
        new_content = replace_placeholder(new_content, "og_image", og_image)

        filename = output_dir / svc["filename"]
        write_file(filename, new_content)
        print(f"Created service page: {filename}")


# ---------- Blog ----------
def _render_article_sections(sections):
    html = []
    for s in sections:
        html.append(f'                    <h2>{s["heading"]}</h2>')
        _append_paragraphs(html, s.get("paragraphs", []), s.get("price_cards"),
                           "                    ", 20)
        if s.get("list"):
            html.append('                    <ul class="article-list">')
            for it in s["list"]:
                html.append(f'                        <li><i class="fas fa-check" aria-hidden="true"></i> {it}</li>')
            html.append('                    </ul>')
        if s.get("table"):
            html.append(_render_table(s["table"], indent=20))
        if s.get("image"):
            html.append(_render_figure(s["image"], indent=20))
    return "\n".join(html)


def _render_faq(faq):
    if not faq:
        return ""
    parts = ['                    <h2>שאלות נפוצות</h2>', '                    <div class="blog-faq">']
    for f in faq:
        parts.append('                        <details class="blog-faq-item">')
        parts.append(f'                            <summary>{f["q"]}</summary>')
        parts.append(f'                            <div class="blog-faq-answer"><p>{f["a"]}</p></div>')
        parts.append('                        </details>')
    parts.append('                    </div>')
    return "\n".join(parts)


def _render_sources(sources):
    if not sources:
        return ""
    parts = [
        '                    <h2>מקורות ולמידע נוסף</h2>',
        '                    <p class="sources-note">המידע הרגולטורי במאמר מבוסס על המקורות הרשמיים הבאים. אין באמור תחליף לייעוץ בטיחות פרטני או לעיון בנוסח המחייב של התקנות:</p>',
        '                    <ul class="article-list">',
    ]
    for s in sources:
        parts.append(
            f'                        <li><i class="fas fa-external-link-alt" aria-hidden="true"></i> '
            f'<a href="{s["url"]}" target="_blank" rel="nofollow noopener">{s["name"]}</a></li>'
        )
    parts.append('                    </ul>')
    return "\n".join(parts)


def _render_related_sidebar(related):
    links = "\n".join(
        f'                        <li><a href="{r["url"]}">{r["name"]}</a></li>' for r in related
    )
    return links


def _business_node():
    """The one business entity, referenced from the homepage, city pages and blog.
    areaServed is exactly the cities that have a page in data.json. No opening hours
    and no aggregateRating: neither is backed by a figure we are willing to mark up."""
    cities = read_json("data.json")
    return {
        "@type": "GeneralContractor",
        "@id": f"{SITE}/#business",
        "name": "מרדכי גידור אתרי בניה",
        "alternateName": "מרדכי סיונוב גידור אתרי בניה",
        "description": "קבלן גידור אתרי בניה בפריסה ארצית: גדרות איסכורית, פאנל, רשת זמנית, שערים, מעברים בטוחים ושילוט. ביטוח קבלני מלא ועמידה בתקנים.",
        "url": f"{SITE}/",
        "telephone": "+972-50-757-5570",
        "email": "m0507575570@gmail.com",
        "taxID": "302951967",
        "address": {
            "@type": "PostalAddress",
            "streetAddress": "הנרקיס 20",
            "addressLocality": "טרום",
            "postalCode": "99730",
            "addressRegion": "מחוז ירושלים",
            "addressCountry": "IL",
        },
        "geo": {
            "@type": "GeoCoordinates",
            "latitude": 31.8673,
            "longitude": 35.0521,
        },
        "hasMap": "https://maps.app.goo.gl/dttms77swx2Qmiqv5",
        "areaServed": [{"@type": "City", "name": c["city_name"]} for c in cities],
        "sameAs": [
            "https://maps.app.goo.gl/dttms77swx2Qmiqv5",
            "https://www.facebook.com/profile.php?id=100025245623848",
        ],
        "logo": {"@type": "ImageObject", "url": f"{SITE}/logo.svg"},
        "image": f"{SITE}/pictures/hero-fence-site.jpeg",
    }


def _post_schema(post, url):
    blocks = [{
        "@context": "https://schema.org",
        "@type": "BlogPosting",
        "headline": post["title"],
        "description": post["excerpt"],
        "image": f"{SITE}/pictures/{post['image']}",
        "datePublished": post["date"],
        "dateModified": post.get("date_modified", post["date"]),
        "author": _business_node(),
        "publisher": _business_node(),
        "mainEntityOfPage": url,
    }, {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "דף הבית", "item": f"{SITE}/"},
            {"@type": "ListItem", "position": 2, "name": "בלוג", "item": f"{SITE}/blog/"},
            {"@type": "ListItem", "position": 3, "name": post["title"], "item": url},
        ],
    }]
    if post.get("faq"):
        blocks.append({
            "@context": "https://schema.org",
            "@type": "FAQPage",
            "mainEntity": [
                {"@type": "Question", "name": f["q"],
                 "acceptedAnswer": {"@type": "Answer", "text": f["a"]}}
                for f in post["faq"]
            ],
        })
    if post.get("official_prices"):
        blocks.append({
            "@context": "https://schema.org",
            "@type": "Service",
            "name": "גידור אתרי בניה",
            "provider": {"@id": f"{SITE}/#business"},
            "areaServed": "ישראל",
            "offers": _official_offers(),
        })
    import json as _json
    return "\n".join(
        '    <script type="application/ld+json">\n    '
        + _json.dumps(b, ensure_ascii=False, indent=4).replace("\n", "\n    ")
        + "\n    </script>"
        for b in blocks
    )


CTA_BOX = """                    <div class="cta-box">
                        <h3>צריכים גידור לאתר הבנייה שלכם?</h3>
                        <p>נשמח לייעץ ולהכין הצעת מחיר מותאמת, ללא התחייבות.</p>
                        <div class="cta-buttons">
                            <a href="tel:0507575570" class="btn btn-primary"><i class="fas fa-phone-alt" aria-hidden="true"></i> 050-757-5570</a>
                            <a href="https://wa.me/972507575570" class="btn btn-secondary-dark" target="_blank"><i class="fab fa-whatsapp" aria-hidden="true"></i> וואטסאפ</a>
                        </div>
                    </div>"""


def _render_top_cta(cta, indent=20):
    """Above-the-fold quote-request box. cta = {"heading", "text"}; empty when absent.
    Same markup and classes as the closing CTA, only placed before the body copy."""
    if not cta:
        return ""
    pad = " " * indent
    inner = pad + "    "
    return f"""{pad}<div class="cta-box cta-box-top">
{inner}<h3>{cta["heading"]}</h3>
{inner}<p>{cta["text"]}</p>
{inner}<div class="cta-buttons">
{inner}    <a href="tel:0507575570" class="btn btn-primary"><i class="fas fa-phone-alt" aria-hidden="true"></i> 050-757-5570</a>
{inner}    <a href="https://wa.me/972507575570" class="btn btn-secondary-dark" target="_blank"><i class="fab fa-whatsapp" aria-hidden="true"></i> וואטסאפ</a>
{inner}</div>
{pad}</div>
"""


def _render_post_city_sidebar(cities, index, count=4):
    """Blog post -> city cross-links, rotated so the posts spread across the city cluster."""
    if not cities:
        return ""
    chosen = [cities[(index * count + k) % len(cities)] for k in range(min(count, len(cities)))]
    links = "\n".join(
        f'                            <li><a href="{city_url(c["filename"])}">'
        f'גידור אתרי בנייה ב{c["city_name"]}</a></li>' for c in chosen
    )
    return f"""                    <div class="sidebar-box">
                        <h4>אזורי שירות</h4>
                        <ul class="sidebar-links">
{links}
                            <li><a href="/service-areas/">כל אזורי השירות בארץ</a></li>
                        </ul>
                    </div>
"""


def _render_post_related_posts(posts, index, count=3):
    """Related-articles module. The site had none, so every post sat at ~1 inbound link."""
    if len(posts) < 2:
        return ""
    chosen = [posts[(index + k) % len(posts)] for k in range(1, min(count, len(posts) - 1) + 1)]
    links = "\n".join(
        f'                            <li><a href="{post_url(p["slug"])}">{p["title"]}</a></li>'
        for p in chosen
    )
    return f"""                    <div class="sidebar-box">
                        <h4>מאמרים נוספים בבלוג</h4>
                        <ul class="sidebar-links">
{links}
                        </ul>
                    </div>
"""


def _build_post_content(post, posts=None, cities=None, index=0):
    posts = posts or [post]
    cities = cities or []
    self_url = post_url(post["slug"])
    faq = _render_faq(post.get("faq"))
    sources = _render_sources(post.get("sources"))
    related = _render_related_sidebar(post["related_services"])
    city_box = _render_post_city_sidebar(cities, index)
    posts_box = _render_post_related_posts(posts, index)
    top_cta = _render_top_cta(post.get("cta_top"))
    curated = existing_links(related, city_box, posts_box, faq)
    sections = autolink(_render_article_sections(post["sections"]),
                        self_url=self_url, skip_urls=curated)
    img = f"/pictures/{post['image']}"
    hero_style = _hero_background_style(img)
    return f"""        <nav class="breadcrumbs" aria-label="ניווט משני">
            <div class="container">
                <ol itemscope itemtype="https://schema.org/BreadcrumbList">
                    <li itemprop="itemListElement" itemscope itemtype="https://schema.org/ListItem">
                        <a itemprop="item" href="/"><span itemprop="name">דף הבית</span></a>
                        <meta itemprop="position" content="1" />
                    </li>
                    <li itemprop="itemListElement" itemscope itemtype="https://schema.org/ListItem">
                        <a itemprop="item" href="/blog/"><span itemprop="name">בלוג</span></a>
                        <meta itemprop="position" content="2" />
                    </li>
                    <li itemprop="itemListElement" itemscope itemtype="https://schema.org/ListItem">
                        <span itemprop="name">{post["title"]}</span>
                        <meta itemprop="position" content="3" />
                    </li>
                </ol>
            </div>
        </nav>

        <section class="blog-post-hero" style="{hero_style}">
            <div class="container">
                <span class="blog-category-badge">{post["category"]}</span>
                <h1>{post["title"]}</h1>
                <div class="blog-post-meta">
                    <span><i class="far fa-calendar" aria-hidden="true"></i> {post["date_display"]}</span>
                    <span><i class="far fa-clock" aria-hidden="true"></i> {post["read_time"]}</span>
                </div>
            </div>
        </section>

        <section class="section-padding">
            <div class="container blog-article-layout">
                <article class="article-body">
                    <p class="article-lead">{post["excerpt"]}</p>
{top_cta}{sections}
{faq}
{sources}
{CTA_BOX}
                </article>

                <aside class="blog-sidebar">
                    <div class="sidebar-box">
                        <h4>שירותים רלוונטיים</h4>
                        <ul class="sidebar-links">
{related}
                            <li><a href="/services/">כל שירותי הגידור</a></li>
                        </ul>
                    </div>
{posts_box}{city_box}                    <div class="sidebar-box sidebar-contact">
                        <h4>שיחת ייעוץ חינם</h4>
                        <p><i class="fas fa-phone" aria-hidden="true"></i> <a href="tel:0507575570">050-757-5570</a></p>
                        <p><i class="fas fa-envelope" aria-hidden="true"></i> <a href="mailto:m0507575570@gmail.com">m0507575570@gmail.com</a></p>
                    </div>
                    <div class="sidebar-box">
                        <a href="/blog/" class="btn btn-secondary-dark btn-block"><i class="fas fa-arrow-right" aria-hidden="true"></i> חזרה לכל המאמרים</a>
                    </div>
                </aside>
            </div>
        </section>"""


def _build_index_content(posts):
    cards = []
    for post in posts:
        img = f"/pictures/{post['image']}"
        size = _image_size(img)
        dims = f' width="{size[0]}" height="{size[1]}"' if size else ""
        card_img = _img_markup(img, post["image_alt"], post["image_alt"],
                               f"{dims} loading=\"lazy\" decoding=\"async\"",
                               sizes="(max-width: 700px) 92vw, 380px")
        cards.append(f"""                <article class="blog-card">
                    <a href="/blog/{post['slug']}" class="blog-card-link">
                        <div class="blog-card-image">{card_img}</div>
                        <div class="blog-card-body">
                            <span class="blog-category-badge">{post['category']}</span>
                            <h2 class="blog-card-title">{post['title']}</h2>
                            <p class="blog-card-excerpt">{post['excerpt']}</p>
                            <span class="blog-card-meta"><i class="far fa-calendar" aria-hidden="true"></i> {post['date_display']} · {post['read_time']}</span>
                        </div>
                    </a>
                </article>""")
    cards_html = "\n".join(cards)
    helpful = _render_link_list([
        # 40ee53f tried to hand "גידור אתרי בנייה" from this index to / with exact-match
        # anchors. Measured a week later (28d to 2026-08-04) it did not take: the index
        # went 18.67 -> 21.3 and / went 28.52 -> 34.8, so neither page gained. Google has
        # picked the index for that term twice; the anchor now carries commercial intent
        # to / without handing over the phrase this page is being ranked on.
        {"url": "/", "label": "הזמנת קבלן גידור בפריסה ארצית",
         "note": "הזמנת גידור לאתר, הצעת מחיר וכל השירותים במקום אחד"},
        # The index itself picks up impressions for "גידור איסכורית"; this hands that
        # intent straight to the post that owns the term instead of holding it here.
        {"url": "/blog/iskurit-vs-panel", "label": "גידור איסכורית מול גדר פאנל",
         "note": "המדריך המלא להשוואה ולבחירת סוג הגדר"},
        {"url": "/services/", "label": "כל שירותי הגידור לאתרי בנייה",
         "note": "איסכורית, פאנל, רשת, שערים, מעברים, מיתוג ושילוט"},
        {"url": "/service-areas/", "label": "אזורי השירות שלנו בכל הארץ",
         "note": "רשימת היישובים שבהם אנחנו פועלים"},
        {"url": "/services/iskurit", "label": "התקנת גדר איסכורית לאתר בנייה",
         "note": "אספקה, התקנה, מפרט טכני וגורמי מחיר"},
        {"url": "/services/temporary-fencing", "label": "גידור זמני והשכרת גדרות",
         "note": "אספקה, התקנה ופירוק לכל תקופת הפרויקט"},
    ], indent=16)
    return f"""        <section class="blog-index-hero">
            <div class="container">
                <h1>גידור אתרי בנייה: מדריכים מהשטח</h1>
                <p>כל מה שצריך לדעת לפני גידור אתרי בנייה, במקום אחד: איזו גדר מתאימה לפרויקט, מה משפיע על המחיר למטר, אילו תקני בטיחות חלים ומה החוק מחייב. מחפשים קבלן לפרויקט עצמו? <a href="/">הזמנת גידור לאתר הבנייה שלכם</a>.</p>
            </div>
        </section>

        <section class="section-padding bg-light">
            <div class="container">
                <div class="blog-grid">
{cards_html}
                </div>
            </div>
        </section>

        <section class="section-padding">
            <div class="container">
                <h2 class="section-title">קישורים שימושיים</h2>
                <p>קראתם את המדריכים ואתם מוכנים להתקדם? אלה העמודים שיעזרו לכם לבחור את סוג הגדר
                    ולבדוק שאנחנו פועלים גם באזור הפרויקט שלכם:</p>
{helpful}
            </div>
        </section>"""


def build_blog():
    posts = read_json("data_blog.json")
    posts = sorted(posts, key=lambda p: p["date"], reverse=True)
    cities = read_json("data.json")
    template = Path("template_blog.html").read_text(encoding="utf-8")
    output_dir = Path("blog")
    output_dir.mkdir(exist_ok=True)

    # Individual posts
    for index, post in enumerate(posts):
        url = f"{SITE}/blog/{post['slug']}"
        page = apply_replacements(template, {
            "meta_title": post["meta_title"],
            "meta_description": post["meta_description"],
            "meta_keywords": post["meta_keywords"],
            "canonical": url,
            "hero_preload": _hero_preload(f"/pictures/{post['image']}"),
            "og_image": f"{SITE}/pictures/{post['image']}",
            "schema": _post_schema(post, url),
            "content": _build_post_content(post, posts, cities, index),
            "breadcrumb_jsonld": "",
        })
        write_file(output_dir / f"{post['slug']}.html", page)
        print(f"Created blog post: blog/{post['slug']}.html")

    # Index
    # The BreadcrumbList is its own node: "breadcrumb" belongs to WebPage, not Blog. Same
    # trail the articles render as microdata (f6e9278) and the service-areas hub declares
    # in JSON-LD (fc102d5); the archive was the one listing page with neither.
    index_schema = {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "Blog",
                "name": "הבלוג של מרדכי גידור אתרי בניה",
                "url": f"{SITE}/blog/",
            },
            {
                "@type": "BreadcrumbList",
                "itemListElement": [
                    {"@type": "ListItem", "position": 1, "name": "דף הבית", "item": f"{SITE}/"},
                    {"@type": "ListItem", "position": 2, "name": "בלוג"},
                ],
            },
        ],
    }
    import json as _json
    schema_html = ('    <script type="application/ld+json">\n    '
                   + _json.dumps(index_schema, ensure_ascii=False, indent=4).replace("\n", "\n    ")
                   + "\n    </script>")
    page = template
    # ARCHIVE INTENT, not head-term intent. 391c9a1 aimed this page at the commercial
    # head terms and its prediction MISSED on 2026-09-08: 416 impressions, 0 clicks,
    # pos 31.3 against a <=15 target, and its own falsifier said a ranking this page
    # cannot hold is not a title problem. Worse, the claim cost the articles: on
    # "גידור אתר בניה מחיר" the index ranked 9.8 and /blog/gidur-price-guide 11.5, and
    # on "גידור אתרי בניה מחיר" 12.5 against 15.2 - the card list outranking the 1062-word
    # guide built for the query. Same on the תקנות/חוק family, where the index is a second
    # surface at 22-29 behind /blog/construction-fencing-law at 7.9-9.6. The 2026-08-04
    # justification above also rested on "גידור אתרי בנייה", which query-routing has since
    # quarantined as a 98.1%-desktop sweep. So: name the archive, list what it indexes,
    # and claim neither מחיר nor תקן - both belong to articles Google already ranks.
    page = apply_replacements(page, {
        "meta_title": "מדריכים ומאמרים על גידור אתרי בנייה | מרדכי גידור",
        "meta_description": "כל המדריכים של מרדכי גידור על גידור אתרי בנייה במקום אחד: סוגי גדרות, שילוט לאתר, שערים ומעברים, הגנת עצים ומיתוג על הגדר. 050-757-5570",
        "meta_keywords": "מדריכי גידור, בלוג גידור אתרי בנייה, מאמרים על גידור אתרי בנייה, גדר איסכורית",
        "canonical": f"{SITE}/blog/",
        "og_image": OG_IMAGE_DEFAULT,
        "hero_preload": "",
        "schema": schema_html,
        "content": _build_index_content(posts),
        "breadcrumb_jsonld": "",
    })
    write_file(output_dir / "index.html", page)
    print("Created blog index: blog/index.html")


def _check_published_prices():
    """The homepage is hand-edited. Fail the build if it drifts from the ad prices."""
    home = Path("index.html").read_text(encoding="utf-8")
    missing = []
    for label, price, _min_m, _max_m in PRICE_TIERS:
        if label not in home or f"{price} <span class=\"price-currency\">₪</span>" not in home:
            missing.append(f"{label} / {price}")
        if "כולל התקנה" not in home:
            missing.append("כולל התקנה")
    if "המחיר הסופי תלוי בפרויקט" not in home:
        missing.append("final-price note")
    if missing:
        raise SystemExit("Homepage is missing advertised prices: " + ", ".join(missing))


if __name__ == "__main__":
    build_city_pages()
    build_service_pages()
    build_blog()
    _check_published_prices()
    print("Done! All pages created successfully.")
