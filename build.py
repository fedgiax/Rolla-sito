#!/usr/bin/env python3
"""Generatore statico del sito Rolla. Nessuna dipendenza esterna.

Uso:
  python3 build.py            -> dist/  (versione di produzione, link puliti /it/pagina/)
  python3 build.py --preview  -> preview/ (link relativi a .../index.html, apribile anche da file)

Contenuti: src/pages/<lingua>/<chiave>.html
  Ogni file inizia con un blocco front matter tra righe '---':
    title:        <title> e og:title (max ~60 caratteri)
    description:  meta description (max ~155 caratteri)
    schema:       opzionale, 'Service' per le pagine servizio
    service_name: opzionale, nome del servizio per i dati strutturati
  Nel corpo:
    {{link:chiave}}   -> URL della pagina 'chiave' nella stessa lingua
    {{asset:percorso}} -> URL di un file in assets/
    {{cta}}           -> blocco contatto standard
    {{profile}}       -> pulsante di download del company profile (PDF in site.json > company_profile)
    <details class="faq"><summary>Domanda</summary><div>Risposta</div></details>
       -> viene anche trasformato in dati strutturati FAQPage
Configurazione: src/site.json (dati aziendali, slug, menu, testi interfaccia, redirect).
"""
import json, re, shutil, sys, html
from pathlib import Path
from datetime import date

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "src"
PREVIEW = "--preview" in sys.argv
OUT = ROOT / ("preview" if PREVIEW else "dist")
SITE = json.loads((SRC / "site.json").read_text(encoding="utf-8"))
BASE = SITE["base_url"].rstrip("/")
LANGS = SITE["langs"]
C = SITE["company"]
TODAY = date.today().isoformat()
PHOTOS = json.loads((SRC / "photos.json").read_text(encoding="utf-8"))
_mf = ROOT / "assets" / "photos" / "manifest.json"
MANIFEST = json.loads(_mf.read_text(encoding="utf-8")) if _mf.exists() else {}
SIZES = {"hero": "(max-width:860px) 100vw, 50vw", "wide": "(max-width:1240px) 100vw, 1240px",
         "half": "(max-width:860px) 100vw, 600px", "third": "(max-width:860px) 100vw, 400px",
         "quarter": "(max-width:600px) 100vw, (max-width:1000px) 50vw, 300px"}


def path_of(key, lang):
    slug = SITE["slugs"][key][lang]
    return f"/{lang}/" + (slug + "/" if slug else "")


def rel(from_path, to_path):
    """Link relativo tra due percorsi di directory ('/it/a/' -> '/en/b/')."""
    if not PREVIEW:
        return to_path
    depth = from_path.strip("/").count("/") + 1 if from_path.strip("/") else 0
    target = to_path.lstrip("/")
    if to_path.endswith("/") or to_path == "":
        target += "index.html"
    return "../" * depth + target


def parse(file):
    raw = file.read_text(encoding="utf-8")
    m = re.match(r"---\n(.*?)\n---\n(.*)", raw, re.S)
    meta = {}
    for line in m.group(1).splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            meta[k.strip()] = v.strip()
    return meta, m.group(2)


def strip_tags(s):
    s = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", s, flags=re.S)
    s = re.sub(r"<[^>]+>", " ", s)
    return re.sub(r"\s+", " ", html.unescape(s)).strip()


def faqs(body):
    out = []
    for q, a in re.findall(r'<details class="faq"><summary>(.*?)</summary><div>(.*?)</div></details>', body, re.S):
        out.append({"@type": "Question", "name": strip_tags(q),
                    "acceptedAnswer": {"@type": "Answer", "text": strip_tags(a)}})
    return out




def org_jsonld(lang):
    return {
        "@type": ["Organization", "LocalBusiness"],
        "@id": BASE + "/#org",
        "name": C["name"], "alternateName": "Rolla Metal Technologies", "legalName": C["legal_name"], "url": BASE + "/",
        "logo": BASE + "/assets/img/logo-rolla.png",
        "foundingDate": C["founded"], "vatID": C["vat"],
        "email": C["email"], "telephone": C["phone"],
        "address": {"@type": "PostalAddress", "streetAddress": C["street"], "postalCode": C["postal_code"],
                    "addressLocality": C["locality"], "addressRegion": C["region_code"], "addressCountry": C["country"]},
        "areaServed": ["IT", "DE", "AT", "CH", "FR", "EU"],
        "description": SITE["ui"][lang]["footer_claim"],
        "knowsAbout": ["sheet metal fabrication", "laser cutting", "punching", "deep drawing", "press brake bending",
                       "TIG and MIG welding", "epoxy powder coating", "die and tool making",
                       "design for manufacturing", "assembly of sheet metal components"],
        **({"sameAs": SOCIAL} if SOCIAL else {}),
    }


LINKEDIN = SITE.get("social", {}).get("linkedin", "").strip()
if LINKEDIN and not LINKEDIN.startswith("https://www.linkedin.com/"):
    sys.exit(f"Indirizzo LinkedIn non valido: {LINKEDIN}")
SOCIAL = [u for u in [LINKEDIN] if u]
LI_ICON = ('<svg viewBox="0 0 24 24" width="20" height="20" aria-hidden="true" fill="currentColor"><path d="M20.45 20.45h-3.56v-5.57'
           'c0-1.33-.02-3.04-1.85-3.04-1.86 0-2.14 1.45-2.14 2.94v5.67H9.35V9h3.41v1.56h.05c.48-.9 1.64-1.85 3.37-1.85 3.6 0 4.27 2.37 '
           '4.27 5.46v6.28zM5.34 7.43a2.06 2.06 0 1 1 0-4.13 2.06 2.06 0 0 1 0 4.13zM7.12 20.45H3.56V9h3.56v11.45zM22.22 0H1.77C.79 0 0 '
           '.77 0 1.73v20.54C0 23.23.79 24 1.77 24h20.45c.98 0 1.78-.77 1.78-1.73V1.73C24 .77 23.2 0 22.22 0z"/></svg>')


GTM = SITE.get("gtm", "").strip()
if GTM and not re.fullmatch(r"GTM-[A-Z0-9]+", GTM):
    sys.exit(f"ID Google Tag Manager non valido: {GTM}")


def gtm_head():
    """Consent Mode v2: tutto negato di default; GTM si carica solo dopo il consenso (vedi assets/js/main.js)."""
    if not GTM:
        return ""
    return ("\n<script>window.dataLayer=window.dataLayer||[];function gtag(){dataLayer.push(arguments)}"
            "gtag('consent','default',{ad_storage:'denied',ad_user_data:'denied',ad_personalization:'denied',analytics_storage:'denied'});"
            f"window.ROLLA_GTM='{GTM}';</script>")


def profile_btn(ui, cls):
    """Link di download del company profile, con formato e peso del file."""
    f = SITE.get("company_profile")
    if not f:
        return ""
    mb = (ROOT / "assets" / f).stat().st_size / 1e6
    return (f'<a class="btn {cls} btn-dl" href="{{{{asset:{f}}}}}" download '
            f'data-track="company_profile">{ui["profile_btn"]} <small>({ui["profile_note"]}, {mb:.0f} MB)</small></a>')


def consent_banner(ui, privacy_href):
    """Banner con consensi separati: statistiche (GA4) e marketing (LinkedIn, Meta). Logica in assets/js/main.js."""
    if not GTM:
        return ""
    def opt(key, name, locked=False):
        box = ('<input type="checkbox" checked disabled>' if locked
               else f'<input type="checkbox" data-consent-cat="{key}">')
        return f'<label class="consent-opt">{box}<span><strong>{ui[name]}</strong> {ui[name + "_d"]}</span></label>'
    return (f'<div class="consent" id="consent" role="dialog" aria-live="polite" aria-label="{ui["cookie_prefs"]}" hidden>'
            f'<div class="wrap"><div class="consent-row"><p>{ui["cookie_text"]} <a href="{privacy_href}#cookie">{ui["cookie_more"]}</a></p>'
            f'<div class="btn-row"><button class="btn btn-ghost btn-sm" data-consent="denied">{ui["cookie_reject"]}</button>'
            f'<button class="btn btn-ghost btn-sm" data-consent="custom" aria-expanded="false" aria-controls="consent-opts">{ui["cookie_custom"]}</button>'
            f'<button class="btn btn-accent btn-sm" data-consent="granted">{ui["cookie_accept"]}</button></div></div>'
            f'<div class="consent-opts" id="consent-opts" hidden>{opt("", "cookie_tech", True)}{opt("stat", "cookie_stat")}{opt("mkt", "cookie_mkt")}'
            f'<div class="btn-row"><button class="btn btn-accent btn-sm" data-consent="save">{ui["cookie_save"]}</button></div></div>'
            f'</div></div>')


def verify_tags():
    """Meta di verifica per Google Search Console e Bing Webmaster Tools (codici in src/site.json > verification)."""
    v = SITE.get("verification", {})
    out = ""
    if v.get("google"):
        out += f'\n<meta name="google-site-verification" content="{html.escape(v["google"])}">'
    if v.get("bing"):
        out += f'\n<meta name="msvalidate.01" content="{html.escape(v["bing"])}">'
    return out


def photo(name, cls, lang, A):
    """{{photo:nome|classe}} -> <img> responsive WebP. Classi: hero, wide, half, third, quarter."""
    m = MANIFEST[name]
    alt = html.escape(PHOTOS[name][lang])
    ws = m["widths"]
    srcset = ", ".join(f'{A(f"photos/{name}-{w}.webp")} {w}w' for w in ws)
    mid = ws[1] if len(ws) > 1 else ws[0]
    h = round(m["h"] * mid / m["w"])
    load = 'fetchpriority="high"' if cls == "hero" else 'loading="lazy"'
    return (f'<img class="photo ph-{cls}" src="{A(f"photos/{name}-{mid}.webp")}" srcset="{srcset}" '
            f'sizes="{SIZES.get(cls, SIZES["half"])}" width="{mid}" height="{h}" alt="{alt}" {load} decoding="async">')


def label_tables(body):
    """Aggiunge data-l (intestazione di colonna) alle celle delle tabelle .stack, per la vista mobile."""
    def one(t):
        heads = [strip_tags(h) for h in re.findall(r"<th>(.*?)</th>", t.group(0))]
        def row(r):
            i = iter(heads)
            return re.sub(r"<td>", lambda m: f'<td data-l="{html.escape(next(i, ""))}">', r.group(0))
        return re.sub(r"<tr>(?:(?!</tr>).)*?<td>.*?</tr>", row, t.group(0), flags=re.S)
    return re.sub(r'<table class="stack">.*?</table>', one, body, flags=re.S)


def page_html(lang, key, meta, body, pages_meta):
    ui = SITE["ui"][lang]
    here = path_of(key, lang)
    L = lambda k: rel(here, path_of(k, lang))
    A = lambda p: rel(here, "/assets/" + p)

    def cta_block():
        t = {"it": ("Hai un componente da industrializzare o un fornitore da sostituire?",
                    "Inviaci disegno, quantità annue e requisiti di finitura. Ti risponde il nostro ufficio tecnico, non un call center."),
             "en": ("Have a component to industrialise or a supplier to replace?",
                    "Send us the drawing, annual quantities and finishing requirements. Our technical office will reply, not a call centre."),
             "de": ("Sie haben ein Bauteil zu industrialisieren oder einen Lieferanten zu ersetzen?",
                    "Senden Sie uns Zeichnung, Jahresmenge und Anforderungen an die Oberfläche. Es antwortet unser technisches Büro.")}[lang]
        return (f'<section class="band band-ink cta"><div class="wrap cta-grid"><div><h2>{t[0]}</h2><p>{t[1]}</p></div>'
                f'<div class="cta-actions"><a class="btn btn-accent" href="{L("contact")}">{ui["cta"]}</a>'
                f'<a class="btn btn-ghost" href="tel:{C["phone_href"]}">{C["phone"]}</a></div></div></section>')

    body = body.replace("{{cta}}", cta_block())
    body = body.replace("{{profile}}", profile_btn(ui, "btn-accent"))
    body = body.replace("{{cookies}}", (SRC / "partials" / f"cookies-{'on' if GTM else 'off'}-{lang}.html").read_text(encoding="utf-8"))
    if GTM:
        body = re.sub(r"<span data-nocookie>.*?</span>", "", body)
    body = label_tables(body)
    body = re.sub(r"\{\{link:([a-z]+)\}\}", lambda m: L(m.group(1)), body)
    body = re.sub(r"\{\{asset:([^}]+)\}\}", lambda m: A(m.group(1)), body)
    foot_profile = re.sub(r"\{\{asset:([^}]+)\}\}", lambda m: A(m.group(1)), profile_btn(ui, "btn-ghost btn-sm foot-dl"))
    body = re.sub(r"\{\{photo:([a-z0-9-]+)(?:\|([a-z]+))?\}\}", lambda m: photo(m.group(1), m.group(2) or "half", lang, A), body)

    title = meta["title"]
    desc = meta["description"]
    url = BASE + here

    # hreflang
    alts = "".join(f'<link rel="alternate" hreflang="{l}" href="{BASE}{path_of(key, l)}">' for l in LANGS)
    alts += f'<link rel="alternate" hreflang="x-default" href="{BASE}{path_of(key, SITE["default_lang"])}">'

    # JSON-LD
    crumbs = [{"name": ui["nav"]["home"], "path": path_of("home", lang)}]
    if "/" in SITE["slugs"][key][lang]:
        crumbs.append({"name": ui["nav"]["sectors"], "path": path_of("sectors", lang)})
    if key != "home":
        crumbs.append({"name": ui["nav"].get(key, title), "path": here})
    graph = [org_jsonld(lang),
             {"@type": "WebSite", "@id": BASE + "/#website", "url": BASE + "/", "name": "Rolla",
              "publisher": {"@id": BASE + "/#org"}, "inLanguage": LANGS},
             {"@type": "WebPage", "@id": url + "#webpage", "url": url, "name": title, "description": desc,
              "inLanguage": lang, "isPartOf": {"@id": BASE + "/#website"}, "about": {"@id": BASE + "/#org"},
              "dateModified": TODAY,
              "breadcrumb": {"@type": "BreadcrumbList", "itemListElement": [
                  {"@type": "ListItem", "position": i + 1, "name": c["name"], "item": BASE + c["path"]}
                  for i, c in enumerate(crumbs)]}}]
    if meta.get("schema") == "Service":
        graph.append({"@type": "Service", "name": meta.get("service_name", title), "description": desc,
                      "provider": {"@id": BASE + "/#org"}, "areaServed": "EU", "url": url,
                      "serviceType": meta.get("service_name", title)})
    fq = faqs(body)
    if fq:
        graph.append({"@type": "FAQPage", "@id": url + "#faq", "mainEntity": fq})
    jsonld = json.dumps({"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False, separators=(",", ":"))

    # navigation
    nav_items = "".join(
        f'<li><a href="{L(k)}"{" aria-current=page" if k == key or (k == "sectors" and key in ("automation", "food", "electrical", "lighting")) else ""}>{ui["nav"][k]}</a></li>'
        for k in SITE["nav"])
    langs = "".join(
        f'<li><a href="{rel(here, path_of(key, l))}" hreflang="{l}" lang="{l}"{" aria-current=true" if l == lang else ""}>{l.upper()}</a></li>'
        for l in LANGS)

    def col(keys):
        return "".join(f'<li><a href="{L(k)}">{ui["nav"][k]}</a></li>' for k in keys)

    crumb_html = ""
    if key != "home":
        crumb_html = '<nav class="crumbs wrap" aria-label="breadcrumb"><ol>' + "".join(
            f'<li><a href="{rel(here, c["path"])}">{c["name"]}</a></li>' if c["path"] != here else f'<li aria-current="page">{c["name"]}</li>'
            for c in crumbs) + "</ol></nav>"

    return f"""<!DOCTYPE html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}</title>
<meta name="description" content="{html.escape(desc)}">
<link rel="canonical" href="{url}">
{alts}{verify_tags()}{gtm_head()}
<meta property="og:type" content="website">
<meta property="og:site_name" content="Rolla">
<meta property="og:title" content="{html.escape(title)}">
<meta property="og:description" content="{html.escape(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:locale" content="{ui['locale']}">
<meta property="og:image" content="{BASE}/assets/img/og-rolla.png">
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#f4711f">
<link rel="icon" href="{A('img/favicon.svg')}" type="image/svg+xml">
<link rel="preload" href="{A('fonts/sofia-sans-condensed-latin-800-normal.woff2')}" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="{A('fonts/instrument-sans-latin-400-normal.woff2')}" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="{A('css/style.css')}">
<script type="application/ld+json">{jsonld}</script>
</head>
<body class="page-{key}">
<a class="skip" href="#main">{ui['skip']}</a>
<header class="site-header">
  <div class="wrap head-row">
    <a class="logo" href="{L('home')}"><img class="pos" src="{A('img/logo-rolla.svg')}" alt="Rolla Metal Technologies" width="135" height="68"><img class="neg" src="{A('img/logo-rolla-negativo.svg')}" alt="Rolla Metal Technologies" width="135" height="68"></a>
    <button class="menu-btn" aria-expanded="false" aria-controls="menu">{ui['menu']}</button>
    <nav id="menu" class="menu" aria-label="Menu">
      <ul class="nav">{nav_items}</ul>
      <ul class="langs" aria-label="{ui['lang_label']}">{langs}</ul>
      <a class="btn btn-accent btn-sm" href="{L('contact')}">{ui['cta']}</a>
    </nav>
  </div>
</header>
{crumb_html}
<main id="main">
{body}
</main>
<footer class="site-footer">
  <div class="wrap foot-grid">
    <div class="foot-brand">
      <a class="logo" href="{L('home')}"><img src="{A('img/logo-rolla-negativo.svg')}" alt="Rolla Metal Technologies" width="135" height="68" loading="lazy"></a>
      <p>{ui['footer_claim']}</p>
      {foot_profile}
    </div>
    <div><h2>{ui['footer_offer']}</h2><ul>{col(['turnkey','engineering','coating','capabilities','guide'])}</ul></div>
    <div><h2>{ui['footer_sectors']}</h2><ul>{col(['automation','food','electrical','lighting','sectors'])}</ul></div>
    <div><h2>{ui['footer_contact']}</h2>
      <address>{C['name']}<br>{C['street']}<br>{C['postal_code']} {C['locality']} ({C['region_code']}), Italia<br>
      <a href="tel:{C['phone_href']}">{C['phone']}</a><br><a href="mailto:{C['email']}">{C['email']}</a></address>
      {f'<p class="foot-social"><a href="{LINKEDIN}" rel="noopener" target="_blank">{LI_ICON}<span>{ui["linkedin"]}</span></a></p>' if LINKEDIN else ''}
    </div>
  </div>
  <div class="wrap foot-legal"><span>© {date.today().year} {C['legal_name']} · {ui['vat_label']} {C['vat']} · {ui['rights']}</span>
  <span><a href="{L('privacy')}">{ui['nav']['privacy']}</a> · {f'<a href="#" data-consent-open>{ui["cookie_prefs"]}</a> · ' if GTM else ''}<a href="{L('company')}">{ui['nav']['company']}</a> · <a href="{L('funding')}">{ui['nav']['funding']}</a> · <a href="{L('contact')}">{ui['nav']['contact']}</a></span></div>
</footer>
{consent_banner(ui, L('privacy'))}
<script src="{A('js/main.js')}" defer></script>
</body>
</html>
"""


def main():
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir()
    shutil.copytree(ROOT / "assets", OUT / "assets")

    pages = {}
    for lang in LANGS:
        for f in sorted((SRC / "pages" / lang).glob("*.html")):
            meta, body = parse(f)
            pages[(lang, f.stem)] = (meta, body)

    missing = [(l, k) for l in LANGS for k in SITE["slugs"] if (l, k) not in pages]
    if missing:
        print("ATTENZIONE, pagine mancanti:", missing)

    llms_full = {l: [] for l in LANGS}
    for (lang, key), (meta, body) in pages.items():
        out = OUT / path_of(key, lang).strip("/") / "index.html"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(page_html(lang, key, meta, body, pages), encoding="utf-8")
        text = strip_tags(re.sub(r"\{\{[^}]+\}\}", "", body))
        llms_full[lang].append(f"## {meta['title']}\nURL: {BASE}{path_of(key, lang)}\n\n{text}\n")

    # root: language choice -> Italian by default
    (OUT / "index.html").write_text(f"""<!DOCTYPE html><html lang="it"><head><meta charset="utf-8">
<title>Rolla Srl</title><meta name="robots" content="noindex">
<link rel="canonical" href="{BASE}/it/">
{''.join(f'<link rel="alternate" hreflang="{l}" href="{BASE}/{l}/">' for l in LANGS)}<link rel="alternate" hreflang="x-default" href="{BASE}/it/">
<meta http-equiv="refresh" content="0; url={'it/index.html' if PREVIEW else '/it/'}">
<script>var l=(navigator.language||'it').slice(0,2);var t={{en:'en',de:'de'}}[l]||'it';location.replace({'t+"/index.html"' if PREVIEW else '"/"+t+"/"'});</script>
</head><body><a href="{'it/index.html' if PREVIEW else '/it/'}">Rolla Srl</a></body></html>""", encoding="utf-8")

    # 404
    (OUT / "404.html").write_text(page_html("it", "home", {"title": "Pagina non trovata | Rolla", "description": "Pagina non trovata."},
        f'<section class="band"><div class="wrap narrow"><h1>Pagina non trovata</h1><p>Page not found · Seite nicht gefunden.</p>'
        f'<p><a class="btn btn-accent" href="/it/">Rolla</a></p></div></section>', pages).replace('<link rel="canonical"', '<meta name="robots" content="noindex"><link rel="x-canonical"'), encoding="utf-8")

    # sitemap with hreflang
    urls = []
    for key in SITE["slugs"]:
        for lang in LANGS:
            if (lang, key) not in pages:
                continue
            alt = "".join(f'<xhtml:link rel="alternate" hreflang="{l}" href="{BASE}{path_of(key, l)}"/>' for l in LANGS)
            urls.append(f"<url><loc>{BASE}{path_of(key, lang)}</loc><lastmod>{TODAY}</lastmod>{alt}</url>")
    (OUT / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">\n'
                                     + "\n".join(urls) + "\n</urlset>\n", encoding="utf-8")

    # robots: open to search engines and AI assistants
    bots = ["Googlebot", "Bingbot", "GPTBot", "OAI-SearchBot", "ChatGPT-User", "ClaudeBot", "Claude-SearchBot", "Claude-User",
            "PerplexityBot", "Perplexity-User", "Google-Extended", "Applebot-Extended", "CCBot", "*"]
    (OUT / "robots.txt").write_text("".join(f"User-agent: {b}\n" for b in bots) + "Allow: /\nDisallow: /404.html\n\n"
                                    f"Sitemap: {BASE}/sitemap.xml\n", encoding="utf-8")

    # llms.txt
    lt = [f"# Rolla Srl",
          "",
          "> Rolla Srl (Paese, Treviso, Italy; founded 1974) is a turnkey supplier of powder-coated sheet metal components "
          "for OEM manufacturers: industrialisation and co-design, laser cutting and punching, deep drawing and stamping with "
          "in-house dies, CNC bending, welding, in-house epoxy powder coating, assembly and logistics, in one managed flow "
          "with one technical contact. Second production site in Romania. Languages: Italian, English, German.",
          "",
          f"Contact: {C['email']} · {C['phone']} · {C['street']}, {C['postal_code']} {C['locality']} ({C['region_code']}), Italy · VAT {C['vat']}",
          ""]
    titles = {"it": "Italiano", "en": "English", "de": "Deutsch"}
    for lang in ["en", "it", "de"]:
        lt.append(f"## {titles[lang]}")
        for key in SITE["slugs"]:
            if (lang, key) in pages and key != "privacy":
                m = pages[(lang, key)][0]
                lt.append(f"- [{m['title']}]({BASE}{path_of(key, lang)}): {m['description']}")
        lt.append("")
    lt.append("## Optional")
    lt.append(f"- [Full text, all pages]({BASE}/llms-full.txt)")
    (OUT / "llms.txt").write_text("\n".join(lt) + "\n", encoding="utf-8")
    (OUT / "llms-full.txt").write_text("# Rolla Srl, full site text\n\n" + "\n".join(
        "\n".join(llms_full[l]) for l in ["en", "it", "de"]), encoding="utf-8")

    # redirects from the old WordPress URLs (Netlify/Cloudflare _redirects and Apache .htaccess)
    red = []
    for old, tgt in SITE["redirects"].items():
        if ":" in tgt:
            l, k = tgt.split(":")
        else:
            l, k = old.strip("/").split("/")[0], tgt
        new = path_of(k, l)
        if new != old:
            red.append((old, new))
    (OUT / "_redirects").write_text("/  /it/  302\n" + "".join(f"{o}  {n}  301\n" for o, n in red), encoding="utf-8")
    (OUT / ".htaccess").write_text("ErrorDocument 404 /404.html\nRewriteEngine On\nRewriteRule ^$ /it/ [R=302,L]\n"
                                   + "".join(f"Redirect 301 {o} {BASE}{n}\n" for o, n in red), encoding="utf-8")

    n = len(pages)
    print(f"OK: {n} pagine in {OUT.relative_to(ROOT)}/ ({'anteprima' if PREVIEW else 'produzione'})")


if __name__ == "__main__":
    main()
