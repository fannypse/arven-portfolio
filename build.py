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
    # espace insécable avant ? ! : ; pour ne jamais laisser un signe seul à la ligne
    return html.escape(re.sub(r" (?=[?!:;](\s|$))", "\u00a0", str(v or "")), quote=True)


def paras(text):
    blocks = re.split(r"\n\s*\n", (text or "").strip())
    return "".join("<p>%s</p>" % e(b).replace("\n", "<br>") for b in blocks if b)


def rich(v):
    """*mot* : écrit à la main ; ~mot~ : barré au feutre."""
    s = re.sub(r"~(.+?)~", r'<s class="raye" aria-hidden="true">\1<svg viewBox="0 0 200 40" preserveAspectRatio="none"><path d="M2 24C50 10 120 12 197 18C130 20 60 24 14 33C70 26 140 25 188 29"/></svg></s>', e(v))
    return re.sub(r"\*(.+?)\*", r'<span class="main">\1</span>', s)


def plain(v):
    return re.sub(r"\s+", " ", re.sub(r"~.+?~", "", v or "").replace("*", "")).strip()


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
        if b[:2] == b"\xff\xd8":
            i = 2
            while i < len(b) - 9:
                if 0xC0 <= b[i + 1] <= 0xCF and b[i + 1] not in (0xC4, 0xC8, 0xCC):
                    h, w = struct.unpack(">HH", b[i + 5:i + 9])
                    return w, h
                i += 2 + int.from_bytes(b[i + 2:i + 4], "big")
    except (OSError, struct.error):
        print(f"Attention : image illisible ou absente : {src}", file=sys.stderr)
    return None


S = load("reglages")
HOME, GAL, ABOUT, CONTACT, LEGAL, LIST = map(load, ["accueil", "galerie", "a-propos", "contact", "mentions-legales", "projets"])
PROJ = []
for f in (ROOT / "content/projets").glob("*.json"):
    d = json.loads(f.read_text("utf-8"))
    if d.get("visible", True):
        chaps = [{**c, "photos": photos(c.get("photos"))} for c in d.get("chapitres") or []]
        if not chaps and d.get("photos"):  # ancien format : une simple liste de photos
            chaps = [{"titre": "Photos", "photos": photos(d["photos"])}]
        chaps = [c for c in chaps if c["photos"]]
        pics = [p for c in chaps for p in c["photos"]]
        PROJ.append({**d, "slug": f.stem, "chapitres": chaps, "photos": pics, "cover": photo(d.get("couverture")) or (pics[0] if pics else None)})
PROJ.sort(key=lambda p: (p.get("order") or 9999, p["slug"]))
LOGO = re.search(r' d="([^"]+)"', (ROOT / "static/logo.svg").read_text())[1]
YEAR = __import__("datetime").date.today().year
INSTA = (S.get("instagram") or "").strip().lstrip("@")


def img(p, base, alt, lazy=True, sizes="90vw"):
    wh = dims(p["src"])
    size = f' width="{wh[0]}" height="{wh[1]}"' if wh else ""
    f = p.get("focus")
    pos = f' style="object-position:{float(f["x"])}% {float(f["y"])}%"' if isinstance(f, dict) and None not in (f.get("x"), f.get("y")) else ""
    src = p["src"] if re.match(r"https?:", p["src"]) else base + quote(p["src"].lstrip("/"))
    small, more = "petites/" + p["src"].rsplit("/", 1)[-1], ""
    if wh and (ROOT / "static" / small).exists():  # version légère pour les téléphones
        sw = dims(small)[0]
        more = f' srcset="{e(base + quote(small))} {sw}w, {e(src)} {wh[0]}w" sizes="{sizes}"'
    return f'<img src="{e(src)}"{more} alt="{e(p.get("alt") or p.get("caption") or alt)}"{size}{pos}{" loading=lazy" if lazy else ""}>'


def ph(i, label):
    return f'<div class="ph {["", "b", "c"][i % 3]}">{e(label)}</div>'


def name(p):
    return f'{p["titre"]} {p.get("titre_accent") or ""}'.strip()


def h(tag, a, b):
    return f'<{tag}>{e(a)}' + (f"<br><em>{e(b)}</em>" if b else "") + f"</{tag}>"


RING = '<svg class="ring" viewBox="0 0 200 200" preserveAspectRatio="none" aria-hidden="true"><path d="M104 12C44 8 8 52 12 104c4 56 48 88 98 84 52-4 84-46 78-98C182 38 140 6 84 20"/></svg>'
LIGHTBOX = ('<dialog class="lb" id="lb" aria-label="Photo en grand"><div class="t"><span></span><button id="lbx" aria-label="Fermer">✕</button></div>'
            '<img alt=""><div class="t"><button id="lbp" aria-label="Photo précédente">←</button><p></p><button id="lbn" aria-label="Photo suivante">→</button></div></dialog>')


def zoom(p, base, alt, sizes="90vw"):
    return f'<button class="zoom" type="button" data-cap="{e(p.get("caption"))}">{img(p, base, alt, True, sizes)}</button>'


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
                  for t, u in [("Projets", "projets/"), ("Galerie", "#galerie"), ("À propos", "a-propos/"), ("Contact", "#contact")]
                  if t != "Galerie" or photos(GAL.get("photos")))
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
<link href="https://fonts.googleapis.com/css2?family=Archivo+Black&family=Covered+By+Your+Grace&family=JetBrains+Mono:wght@300;400;700&display=swap" rel="stylesheet">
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
<p class="intro">{rich(HOME["accroche"])}</p>
<h1 aria-label="{e(S["nom"])}">{letters}</h1>
<div class="row"><span>{e(HOME["disponibilite"])}</span><span class="main">par ici ↓</span></div>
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
        cover = img(p["cover"], "", name(p)) if p["cover"] else ph(i, "Photo à venir")
        b += f'''<section class="proj">
<div class="head"><a href="{url}">{h("h2", p["titre"], p.get("titre_accent"))}</a><span class="num">{i + 1:02d}{RING}</span></div>
<div class="frame">{cover}{link}</div>
<div class="meta rv"><p class="tag">{e(place(p))}</p><div>{paras(p.get("description"))}<a class="more" href="{url}">Voir le projet →</a></div></div>
'''
        firsts = [c["photos"][0] for c in p["chapitres"][-2:]] if len(p["chapitres"]) > 1 else pics[1:3]
        pair = [img(x, "", name(p), True, "(max-width:700px) 90vw, 44vw") for x in firsts] if len(firsts) == 2 else []
        if pair:
            b += '<div class="pair">' + "".join(f'<div class="frame">{x}{link}</div>' for x in pair) + "</div>"
        b += "</section>\n"
    b += '<p class="all"><a href="projets/">Tous les projets →</a></p></div>\n'
    gal = photos(GAL.get("photos"))
    cards = [zoom(p, "", "Photographie", "(max-width:700px) 60vw, 34vw") + (f'<span>{e(p["caption"])}</span>' if p.get("caption") else "") for p in gal]
    if gal:
        b += f'''<section class="hg" id="galerie"><div class="pin">
<div class="top"><h2>{e(GAL["titre"])}<span class="point">.</span></h2><span class="tag">{e(GAL.get("aide"))}</span></div>
<div class="track" id="track">{"".join(f'<div class="card">{c}</div>' for c in cards)}</div>
</div></section>
'''
    opts = "".join(f"<option>{e(o)}</option>" for o in CONTACT.get("types_projet") or [])
    kind = f'<label>Type de projet<select name="projet">{opts}</select></label>' if opts else ""
    insta = f'<a href="https://instagram.com/{e(INSTA)}" target="_blank" rel="noopener">Instagram @{e(INSTA)}</a>' if INSTA else ""
    b += f'''<section class="contact" id="contact">
<div><p class="main titre-main">Contact</p>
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


def rows(n):
    """Répartit n photos en rangées de 2 et 3, sans jamais laisser une photo seule."""
    out, k = [], 0
    while n > 0:
        size = min(n, 2 + k % 2)
        if n - size == 1:
            size = 3 if size == 2 else 2
        out.append(size)
        n -= size
        k += 1
    return out


def ratio(p):
    wh = dims(p["src"])
    return round(wh[0] / wh[1], 4) if wh else 0.8


def wall(pics, base, alt):
    """Mur de photos : chaque rangée a une hauteur unique, aucune photo n'est recadrée."""
    b, k = "", 0
    for size in rows(len(pics)):
        figs = ""
        for p in pics[k:k + size]:
            cap = f'<figcaption>{e(p["caption"])}</figcaption>' if p.get("caption") else ""
            figs += f'<figure style="--r:{ratio(p)}">{zoom(p, base, alt, f"(max-width:700px) 92vw, {round(68 / size)}vw")}{cap}</figure>'
        b += f'<div class="line{" one" if size == 1 else ""}">{figs}</div>'
        k += size
    return f'<div class="wall{" odd" if len(pics) % 2 else ""}">{b}</div>'


def place(p):
    return " · ".join(x for x in (p.get("type"), p.get("lieu"), p.get("annee")) if x) or p.get("categorie") or ""


def projects():
    for i, p in enumerate(PROJ):
        base, chaps = "../../", p["chapitres"]
        facts = "".join(f"<div><dt>{k}</dt><dd>{e(p[v])}</dd></div>" for k, v in [("Type", "type"), ("Lieu", "lieu"), ("Année", "annee")] if p.get(v))
        facts += f'<div><dt>Photos</dt><dd>{len(p["photos"])}</dd></div>' if p["photos"] else ""
        toc = "".join(f'<a href="#chapitre-{k}">{e(c["titre"])}<sup>{len(c["photos"])}</sup></a>' for k, c in enumerate(chaps, 1)) if len(chaps) > 1 else ""
        cover = f'<div class="cover">{img(p["cover"], base, name(p), False, "90vw")}</div>' if p["cover"] else ""
        secs = "".join(f'''<section class="chap" id="chapitre-{k}"><div class="side"><h2>{e(c["titre"])}</h2>{paras(c.get("texte"))}</div>{wall(c["photos"], base, name(p) + ", " + c["titre"])}</section>
''' for k, c in enumerate(chaps, 1)) or f'<div class="wall"><div class="line">{ph(0, "Photos à venir")}{ph(1, "Photos à venir")}</div></div>'
        nxt = PROJ[(i + 1) % len(PROJ)]
        after = f'<a href="../{nxt["slug"]}/">{e(name(nxt))} →</a>' if len(PROJ) > 1 else f'<a href="{base}#contact">Contact →</a>'
        page(f'projets/{p["slug"]}/index.html', f'''<article class="page fiche">{h("h1", p["titre"], p.get("titre_accent"))}
<div class="meta"><dl>{facts}</dl><div>{paras(p.get("description"))}</div></div>
{cover}
{f'<nav class="toc" aria-label="Chapitres">{toc}</nav>' if toc else ""}
{secs}<div class="next"><a href="../">← Projets</a>{after}</div></article>{LIGHTBOX}''',
             name(p), p.get("description"), p["cover"]["src"] if p["cover"] else None, "Projets")

    cards = "".join(f'''<a class="pcard" href="{p["slug"]}/"><div class="im">{img(p["cover"], "../", name(p), i > 1, "(max-width:700px) 90vw, 44vw") if p["cover"] else ph(i, "Photos à venir")}</div><h2>{e(name(p))}</h2><p class="tag">{e(place(p))}</p></a>
''' for i, p in enumerate(PROJ))
    cards += f'''<a class="pcard suite" href="../#contact"><div class="im"><svg viewBox="0 0 1356 1160" aria-hidden="true"><use href="#lg"/></svg><p>{e(LIST["suite_texte"])}</p><span class="more">{e(LIST["suite_bouton"])}</span></div><h2>{e(LIST["suite_titre"])}</h2><p class="tag">À écrire ensemble</p></a>''' if LIST.get("suite_titre") else ""
    page("projets/index.html", f'<article class="page"><h1>{e(LIST["titre"])}<span class="point">.</span></h1><div class="plist">{cards}</div></article>', LIST["titre"],
         "Les projets photo d’" + S["nom"] + ".", PROJ[0]["cover"]["src"] if PROJ and PROJ[0]["cover"] else None, "Projets")


def about():
    base, pic = "../", photo(ABOUT.get("photo"))
    note = f'<p class="main"><svg viewBox="0 0 90 70" aria-hidden="true"><path d="M84 62C52 64 24 46 16 10M4 24C9 18 13 13 16 8C22 13 28 17 36 19"/></svg>{e(ABOUT.get("photo_note"))}</p>' if ABOUT.get("photo_note") else ""
    por = f'<div class="portrait">{img(pic, base, "Portrait de " + S["nom"], False, "(max-width:700px) 90vw, 40vw")}{note}</div>' if pic else \
        '<svg class="big-logo" viewBox="0 0 1356 1160" aria-hidden="true"><use href="#lg"/></svg>'
    b = f'''<article class="page apropos">{h("h1", ABOUT["titre"], ABOUT.get("titre_accent"))}</article>
<section class="moi{"" if pic else " solo"}">{por}<div><p class="phrase">{rich(ABOUT.get("phrase"))}</p>{paras(ABOUT.get("texte"))}<a class="more" href="../#contact">Me contacter →</a></div></section>
'''
    page("a-propos/index.html", b, "À propos", plain(ABOUT.get("phrase")), here="À propos")


if OUT.exists():
    shutil.rmtree(OUT)
shutil.copytree(ROOT / "static", OUT, ignore=shutil.ignore_patterns(".gitkeep", ".DS_Store"))
home()
projects()
about()
page("mentions-legales/index.html", f'<article class="page legal"><h1>{e(LEGAL["titre"])}</h1>{paras(LEGAL["texte"])}</article>', LEGAL["titre"])
page("404.html", f'<article class="page legal"><h1>Page introuvable</h1><a class="more" href="{URL + "/" if URL else "./"}">Retour à l’accueil →</a></article>', "Page introuvable")
if URL:
    urls = ["", "projets/", "a-propos/", "mentions-legales/"] + [f'projets/{p["slug"]}/' for p in PROJ]
    (OUT / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + "".join(f"<url><loc>{e(URL)}/{u}</loc></url>" for u in urls) + "</urlset>")
print(f"Site prêt : {len(PROJ)} projets, {len(photos(GAL.get('photos')))} photos en galerie.")
