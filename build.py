#!/usr/bin/env python3
"""Fabrique le site dans _site/ à partir de content/ et static/. Aucune dépendance."""
import html, json, re, shutil, struct, sys
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "_site"
URL = (sys.argv[1] if len(sys.argv) > 1 else "").rstrip("/")


def load(name):
    return json.loads((ROOT / "content" / f"{name}.json").read_text("utf-8"))


def e(v):
    return html.escape(str(v or ""), quote=True)


def paras(text):
    blocks = re.split(r"\n\s*\n", (text or "").strip())
    return "".join("<p>%s</p>" % e(b).replace("\n", "<br>") for b in blocks if b)


def photo(item):
    """Accepte un simple chemin ou un objet {src, caption, focus...}."""
    p = dict(item) if isinstance(item, dict) else {"src": item}
    return p if p.get("src") else None


def photos(items):
    return [p for p in map(photo, items or []) if p]


def dims(src):
    """Largeur/hauteur lues dans le fichier, pour éviter les sauts de mise en page."""
    f = ROOT / "static" / src.lstrip("/")
    try:
        b = f.read_bytes()
        if b[:8] == b"\x89PNG\r\n\x1a\n":
            return struct.unpack(">II", b[16:24])
        if b[:4] == b"RIFF" and b[8:12] == b"WEBP":
            if b[12:16] == b"VP8X":
                return int.from_bytes(b[24:27], "little") + 1, int.from_bytes(b[27:30], "little") + 1
            if b[12:16] == b"VP8L":
                n = int.from_bytes(b[21:25], "little")
                return (n & 0x3FFF) + 1, ((n >> 14) & 0x3FFF) + 1
            w, h = struct.unpack("<HH", b[26:30])
            return w & 0x3FFF, h & 0x3FFF
    except (OSError, struct.error):
        print(f"Attention : image illisible ou absente : {src}", file=sys.stderr)
    return None


S = load("reglages")
HOME, GAL, ABOUT, CONTACT, LEGAL = map(load, ["accueil", "galerie", "a-propos", "contact", "mentions-legales"])
PROJ = []
for f in (ROOT / "content/projets").glob("*.json"):
    d = json.loads(f.read_text("utf-8"))
    if d.get("visible", True):
        PROJ.append({**d, "slug": f.stem, "photos": photos(d.get("photos"))})
PROJ.sort(key=lambda p: (p.get("order") or 9999, p["slug"]))
LOGO = re.search(r' d="([^"]+)"', (ROOT / "static/logo.svg").read_text())[1]
YEAR = __import__("datetime").date.today().year
INSTA = (S.get("instagram") or "").strip().lstrip("@")


def img(p, base, alt, lazy=True):
    wh = dims(p["src"])
    size = f' width="{wh[0]}" height="{wh[1]}"' if wh else ""
    f = p.get("focus")
    pos = f' style="object-position:{float(f["x"])}% {float(f["y"])}%"' if isinstance(f, dict) and None not in (f.get("x"), f.get("y")) else ""
    src = p["src"] if re.match(r"https?:", p["src"]) else base + quote(p["src"].lstrip("/"))
    return f'<img src="{e(src)}" alt="{e(p.get("alt") or p.get("caption") or alt)}"{size}{pos}{" loading=lazy" if lazy else ""}>'


def ph(i, label):
    return f'<div class="ph {["", "b", "c"][i % 3]}">{e(label)}</div>'


def name(p):
    return f'{p["titre"]} {p.get("titre_accent") or ""}'.strip()


def h(tag, a, b):
    return f'<{tag}>{e(a)}' + (f"<br><em>{e(b)}</em>" if b else "") + f"</{tag}>"


LIGHTBOX = ('<dialog class="lb" id="lb" aria-label="Photo en grand"><div class="t"><span></span><button id="lbx" aria-label="Fermer">✕</button></div>'
            '<img alt=""><div class="t"><button id="lbp" aria-label="Photo précédente">←</button><p></p><button id="lbn" aria-label="Photo suivante">→</button></div></dialog>')


def zoom(p, base, alt):
    return f'<button class="zoom" type="button" data-cap="{e(p.get("caption"))}">{img(p, base, alt)}</button>'


def page(path, body, title=None, desc=None, share=None, here="", home=False):
    base = "../" * path.count("/") if path != "404.html" else (URL + "/" if URL else "./")
    title = f'{title} — {S["nom"]}' if title else S["titre_google"]
    desc = desc or S["description_google"]
    share = share or S.get("image_partage")
    clean = path.replace("index.html", "")
    og = f'<meta property="og:url" content="{e(URL)}/{clean}"><link rel="canonical" href="{e(URL)}/{clean}">' if URL and path != "404.html" else ""
    if URL and share:
        og += f'<meta property="og:image" content="{e(URL)}/{quote(share.lstrip("/"))}"><meta name="twitter:card" content="summary_large_image">'
    nav = "".join(f'<a href="{base}{u}"{" aria-current=page" if here == t else ""}>{t}</a>'
                  for t, u in [("Projets", "#projets"), ("Galerie", "#galerie"), ("À propos", "a-propos/"), ("Contact", "#contact")])
    foot = "" if home else f'<footer class="foot"><span>{e(S["signature"])}</span><a href="{base}#contact">Contact</a><a href="{base}mentions-legales/">Mentions légales</a><span>© {YEAR}</span></footer>'
    doc = f'''<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="utf-8">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="theme-color" content="#8C0000">
<meta property="og:type" content="website"><meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(desc)}">{og}
<link rel="icon" href="{base}logo.svg" type="image/svg+xml">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Archivo+Black&family=JetBrains+Mono:wght@300;400;700&display=swap" rel="stylesheet">
<link rel="stylesheet" href="{base}style.css">
</head>
<body id="top">
<div class="prog" id="prog"></div>
<svg width="0" height="0" style="position:absolute" aria-hidden="true"><defs><path id="lg" fill-rule="evenodd" d="{LOGO}"/></defs></svg>
<header class="bar"><a class="logo-s" href="{base if base else "#top"}" aria-label="{e(S["nom"])}, accueil"><svg viewBox="0 0 1356 1160" aria-hidden="true"><use href="#lg"/></svg></a><nav>{nav}</nav></header>
<main>
{body}
</main>
{foot}
<script src="{base}site.js"></script>
</body>
</html>
'''
    f = OUT / path
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(doc, "utf-8")


def home():
    letters = "".join(f"<span>{e(c)}</span>" for c in S["nom"])
    b = f'''<section class="hero">
<svg class="bg-logo" viewBox="0 0 1356 1160" aria-hidden="true"><use href="#lg"/></svg>
<p class="intro">{e(HOME["accroche"])}</p>
<h1 aria-label="{e(S["nom"])}">{letters}</h1>
<div class="row"><span>{e(HOME["disponibilite"])}</span><span>Scroll ↓</span></div>
</section>
'''
    if HOME.get("bandeau"):
        half = "".join(f"{e(w)} &nbsp;•&nbsp; " for w in HOME["bandeau"])
        half *= max(2, -(-8 // len(HOME["bandeau"])))
        b += f'<div class="marquee" aria-hidden="true"><div>{half}{half}</div></div>\n'
    b += '<div id="projets">'
    for i, p in enumerate(PROJ):
        url, pics = f'projets/{p["slug"]}/', p["photos"]
        link = f'<a href="{url}" tabindex="-1" aria-hidden="true"></a>'
        cover = img(pics[0], "", name(p)) if pics else ph(i, "Photo à venir")
        b += f'''<section class="proj">
<div class="head"><a href="{url}">{h("h2", p["titre"], p.get("titre_accent"))}</a><span class="num">{i + 1:02d}</span></div>
<div class="frame">{cover}{link}</div>
<div class="meta rv"><p class="tag">{e(p.get("categorie"))}</p><div>{paras(p.get("description"))}<a class="more" href="{url}">Voir le projet →</a></div></div>
'''
        pair = [img(x, "", name(p)) for x in pics[1:3]] if len(pics) > 2 else ([ph(1, "Photo à venir"), ph(2, "Photo à venir")] if i == 0 and not pics else [])
        if pair:
            b += '<div class="pair">' + "".join(f'<div class="frame">{x}{link}</div>' for x in pair) + "</div>"
        b += "</section>\n"
    b += "</div>\n"
    gal = photos(GAL.get("photos"))
    cards = [zoom(p, "", "Photographie") + (f'<span>{e(p["caption"])}</span>' if p.get("caption") else "") for p in gal] or \
            [ph(i, "Photo à venir") for i in range(7)]
    b += f'''<section class="hg" id="galerie"><div class="pin">
<div class="top"><h2>{e(GAL["titre"])}<span style="color:var(--red)">.</span></h2><span class="tag">{e(GAL.get("aide"))}</span></div>
<div class="track" id="track">{"".join(f'<div class="card">{c}</div>' for c in cards)}</div>
</div></section>
'''
    opts = "".join(f"<option>{e(o)}</option>" for o in CONTACT.get("types_projet") or [])
    kind = f'<label>Type de projet<select name="projet">{opts}</select></label>' if opts else ""
    insta = f'<a href="https://instagram.com/{e(INSTA)}" target="_blank" rel="noopener">Instagram @{e(INSTA)}</a>' if INSTA else ""
    b += f'''<section class="contact" id="contact">
<div><p class="tag" style="color:#fff;font-weight:300;font-size:clamp(24px,4vw,52px);letter-spacing:.02em;line-height:1;margin-bottom:7vh">Contact</p>
<h2 class="rv"><span class="lt">{e(CONTACT["titre"])}</span><br><span class="scr">{e(CONTACT.get("titre_accent"))}<svg viewBox="0 0 700 90" preserveAspectRatio="none" aria-hidden="true"><path pathLength="1" d="M10 50C120 14 300 34 690 16C520 44 220 74 40 70C230 40 480 80 676 52C560 36 400 74 150 38"/></svg></span></h2>
<form class="cf rv" id="cf" action="https://formsubmit.co/{e(S["email"])}" method="POST">
<input type="hidden" name="_subject" value="Nouveau message depuis le portfolio {e(S["nom"])}">
<input type="hidden" name="_template" value="table">
<input type="hidden" name="_captcha" value="false">
<input type="text" name="_honey" style="display:none" tabindex="-1" autocomplete="off">
<div class="f2"><label>Nom<input name="nom" required autocomplete="name"></label><label>Email<input type="email" name="email" required autocomplete="email"></label></div>
{kind}
<label>Message<textarea name="message" rows="4" required></textarea></label>
<button type="submit" id="send">{e(CONTACT.get("bouton") or "Envoyer")}</button>
<p class="ok" id="ok" role="status" hidden>{e(CONTACT.get("merci") or "Merci !")}</p>
<p class="err" id="err" role="alert" hidden>L’envoi n’a pas fonctionné. Écris directement à <a href="mailto:{e(S["email"])}">{e(S["email"])}</a>.</p>
</form></div>
<div class="row"><span>{e(S["signature"])}</span>{insta}<a class="plain" href="mentions-legales/">Mentions légales</a><span>© {YEAR}</span></div>
</section>
{LIGHTBOX}'''
    page("index.html", b, home=True)


def projects():
    for i, p in enumerate(PROJ):
        base = "../../"
        figs = "".join(f'<figure>{zoom(x, base, name(p))}' + (f'<figcaption>{e(x["caption"])}</figcaption>' if x.get("caption") else "") + "</figure>" for x in p["photos"]) \
            or "".join(f"<figure>{ph(k, 'Photo à venir')}</figure>" for k in range(4))
        nxt = PROJ[(i + 1) % len(PROJ)]
        after = f'<a href="../{nxt["slug"]}/">{e(name(nxt))} →</a>' if len(PROJ) > 1 else ""
        page(f'projets/{p["slug"]}/index.html', f'''<article class="page">{h("h1", p["titre"], p.get("titre_accent"))}
<div class="meta"><p class="tag">{e(p.get("categorie"))}</p><div>{paras(p.get("description"))}</div></div>
<div class="grid">{figs}</div>
<div class="next"><a href="{base}#projets">← Projets</a>{after}</div></article>{LIGHTBOX}''',
             name(p), p.get("description"), p["photos"][0]["src"] if p["photos"] else None, "Projets")


if OUT.exists():
    shutil.rmtree(OUT)
shutil.copytree(ROOT / "static", OUT, ignore=shutil.ignore_patterns(".gitkeep", ".DS_Store"))
home()
projects()
pic = photo(ABOUT.get("photo"))
page("a-propos/index.html", f'<article class="page">{h("h1", ABOUT["titre"], ABOUT.get("titre_accent"))}<div class="about{"" if pic else " solo"}">{img(pic, "../", "Portrait de " + S["nom"], False) if pic else ""}<div>{paras(ABOUT.get("texte"))}<a class="more" href="../#contact">Me contacter →</a></div></div></article>',
     "À propos", here="À propos")
page("mentions-legales/index.html", f'<article class="page legal"><h1>{e(LEGAL["titre"])}</h1>{paras(LEGAL["texte"])}</article>', LEGAL["titre"])
page("404.html", f'<article class="page legal"><h1>Page introuvable</h1><a class="more" href="{URL + "/" if URL else "./"}">Retour à l’accueil →</a></article>', "Page introuvable")
if URL:
    urls = ["", "a-propos/", "mentions-legales/"] + [f'projets/{p["slug"]}/' for p in PROJ]
    (OUT / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + "".join(f"<url><loc>{e(URL)}/{u}</loc></url>" for u in urls) + "</urlset>")
print(f"Site prêt : {len(PROJ)} projets, {len(photos(GAL.get('photos')))} photos en galerie.")
