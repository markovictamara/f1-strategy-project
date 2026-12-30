#!/usr/bin/env python3
"""Skida mape staza sa Wikipedije, pravi CREDITS.md i stranicu za pregled."""
import html, json, pathlib, re, subprocess, time, urllib.parse, webbrowser

ROOT = pathlib.Path.home() / "Desktop/F1"
OUT = ROOT / "master/static/tracks"
AGENT = "F1StrategyStudentProject/1.1 (https://github.com/markovictamara/f1-strategy-project)"
API = "https://en.wikipedia.org/w/api.php?"
def curl(url):
    for wait in (0, 30, 60):
        if wait:
            print(f"      server odbija, cekam {wait} s...")
        time.sleep(wait or 3)
        done = subprocess.run(["curl", "-sSfL", "-A", AGENT, url], capture_output=True)
        if done.returncode == 0:
            return done.stdout
    raise RuntimeError(done.stderr.decode().strip())

def clean(text):
    return " ".join(re.sub("<[^>]+>", " ", html.unescape(text)).split())

# staza: naslov clanka na engleskoj Vikipediji
TRACKS = {
 "abu_dhabi": "Yas Marina Circuit", "australia": "Albert Park Circuit", "austria": "Red Bull Ring",
 "azerbaijan": "Baku City Circuit", "bahrain": "Bahrain International Circuit", "brazil": "Interlagos Circuit",
 "canada": "Circuit Gilles Villeneuve", "china": "Shanghai International Circuit",
 "great_britain": "Silverstone Circuit", "hungary": "Hungaroring", "italy": "Monza Circuit",
 "japan": "Suzuka International Racing Course", "las_vegas": "Las Vegas Strip Circuit", "madrid": "Madring",
 "mexico": "Aut\u00f3dromo Hermanos Rodr\u00edguez", "miami": "Miami International Autodrome",
 "monaco": "Circuit de Monaco", "netherlands": "Circuit Zandvoort", "qatar": "Lusail International Circuit",
 "saudi_arabia": "Jeddah Corniche Circuit", "singapore": "Marina Bay Street Circuit",
 "spa": "Circuit de Spa-Francorchamps", "spain": "Circuit de Barcelona-Catalunya",
 "usa_austin": "Circuit of the Americas",
}

def api(**params):
    """Vraca stranice po naslovu koji smo trazili (prati preusmerenja)."""
    params.update(action="query", format="json", formatversion=2, redirects=1)
    query = json.loads(curl(API + urllib.parse.urlencode(params)))["query"]
    pages = {page["title"]: page for page in query["pages"]}
    norm = {x["from"]: x["to"] for x in query.get("normalized", [])}
    redir = {x["from"]: x["to"] for x in query.get("redirects", [])}
    result = {}
    for asked in params["titles"].split("|"):
        title = norm.get(asked, asked)
        result[asked] = pages.get(redir.get(title, title), {})
    return result

def infobox_image(text):
    field = re.search(r"\|\s*(?:image|map|layout_map|track_map)\s*=\s*(?:\[\[)?(?:File:|Image:)?\s*([^|\]\[\n{}<=]+?\.(?:svg|png))", text, re.I)
    if field:
        return "File:" + field.group(1).strip()
    for name in re.findall(r"([^|\]\[\n{}<=:]+?\.svg)", text, re.I):
        if not re.search("logo|flag|wordmark", name, re.I):
            return "File:" + name.strip()

OUT.mkdir(parents=True, exist_ok=True)
old_file = OUT / "CREDITS.md"
saved = old_file.read_text().splitlines() if old_file.exists() else []

articles = api(titles="|".join(TRACKS.values()), prop="revisions", rvprop="content", rvslots="main")
files = {}
for name, article in TRACKS.items():
    try:
        image = infobox_image(articles[article]["revisions"][0]["slots"]["main"]["content"])
    except (KeyError, IndexError):
        image = None
    if image:
        files[name] = image
infos = api(titles="|".join(sorted(set(files.values()))), prop="imageinfo", iiprop="url|extmetadata")

credits, cards, missing = [], [], []
for name in TRACKS:
    # stare slike brisemo da pogresna mapa ne bi ostala
    title = files.get(name)
    done = [x for x in saved if x.startswith(f"- `{name}.") and title and f"[{title}]" in x]
    try:
        if not title:
            raise ValueError("u clanku nema slike staze")
        page = infos[title]
        if page.get("imagerepository") != "shared":
            raise ValueError(f"{title} nije na Commons-u (mozda nije slobodna)")
        info = page["imageinfo"][0]
        meta = info.get("extmetadata", {})
        lic = meta.get("LicenseShortName", {}).get("value", "nepoznata")
        if not re.match("(CC|Public domain)", lic) or "NC" in lic or "ND" in lic:
            raise ValueError(f"licenca: {lic}")
        target = OUT / f"{name}.{title.rsplit('.', 1)[1].lower()}"
        if not (done and target.exists()):
            data = curl(info["url"])
            for old in OUT.glob(name + ".*"):
                old.unlink()
            target.write_bytes(data)
        author = clean(meta.get("Artist", {}).get("value", "nepoznat"))
        credits.append(f"- `{target.name}`: [{title}]({info['descriptionurl']}), autor: {author}, licenca: {lic}")
        cards.append(f"<div><h3>{name}</h3><p>{html.escape(title)}</p><img src='{target.as_uri()}'></div>")
        print("OK   ", name, "<-", title)
    except Exception as error:
        for old in OUT.glob(name + ".*"):
            old.unlink()
        missing.append(name)
        print("NEMA ", name, "-", error)

(OUT / "CREDITS.md").write_text("# Mape staza (Wikipedia / Wikimedia Commons)\n\n" + "\n".join(credits) + "\n")
preview = pathlib.Path("/tmp/staze.html")
preview.write_text("<meta charset='utf-8'><style>body{font-family:sans-serif;display:flex;flex-wrap:wrap;gap:16px}"
                   "div{width:300px;border:1px solid #999;padding:8px}img{width:100%}</style>" + "".join(cards))
print(f"\nSkinuto: {len(credits)}/{len(TRACKS)}. Nedostaje: {', '.join(missing) or 'nista'}")
webbrowser.open(preview.as_uri())
