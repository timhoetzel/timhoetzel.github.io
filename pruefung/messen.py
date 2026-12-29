"""Misst alle Seiten bei Handy-Breite und per Tastatur. Alles nach außen ist blockiert."""
import json, pathlib
from playwright.sync_api import sync_playwright

WURZEL = pathlib.Path(__file__).resolve().parent.parent
BILDER = WURZEL / "pruefung" / "bilder"
BASIS = "http://seite.test/"
SEITEN = {"start": "index.html", "text": "index.html#text", "bausatz": "bausatz/index.html",
          "bogen": "sticker/index.html", "kontakt": "sticker/kontakt/index.html"}


def bedienen(route):
    url = route.request.url
    if not url.startswith(BASIS):
        return route.abort()
    datei = WURZEL / url[len(BASIS):].split("#")[0].split("?")[0]
    if datei.is_file():
        return route.fulfill(path=datei)
    route.fulfill(status=404, body="")


def seite(browser, breite, hoehe, **mehr):
    ctx = browser.new_context(viewport={"width": breite, "height": hoehe}, **mehr)
    ctx.route("**/*", bedienen)
    p = ctx.new_page()
    p.fehler = []
    p.on("console", lambda m: p.fehler.append(m.text) if m.type in ("error", "warning") else None)
    p.on("pageerror", lambda e: p.fehler.append(str(e)))
    p.on("response", lambda r: p.fehler.append(f"{r.status} {r.url}") if r.status >= 400 else None)
    return p


# Sichtbare Bedienelemente und Texte, die seitlich aus dem Bild ragen; Ziele unter 24 px
MASSE = """() => {
 const w = document.documentElement.clientWidth, raus = [], klein = [];
 for (const e of document.querySelectorAll('a,button,input,textarea,summary,h1,h2,h3,p,dt,dd,label')) {
  const r = e.getBoundingClientRect(), s = getComputedStyle(e);
  if (!r.width || s.visibility === 'hidden' || e.closest('.falle,.sr')) continue;
  const n = (e.id || e.textContent || e.tagName).trim().slice(0, 30);
  if (r.right > w + 1 || r.left < -1 || e.scrollWidth > e.clientWidth + 1 && e.clientWidth) raus.push([n, Math.round(r.left), Math.round(r.right), e.scrollWidth, e.clientWidth]);
  if (e.matches('a,button') && (r.height < 24 || r.width < 24)) klein.push([n, Math.round(r.width), Math.round(r.height)]);
 }
 const links = [...document.querySelectorAll('a[href]')].map(a => a.getAttribute('href'));
 return {breite: w, scrollBreite: document.documentElement.scrollWidth, raus, klein, links};
}"""

FOKUS = """() => { const e = document.activeElement, r = e.getBoundingClientRect(), x = r.left + r.width / 2, y = r.top + r.height / 2,
 o = document.elementFromPoint(x, y);
 return [e.tagName, (e.id || e.getAttribute('aria-label') || e.textContent).trim().slice(0, 28), Math.round(x), Math.round(y),
  o && (o === e || e.contains(o) || o.contains(e)) ? '' : 'VERDECKT/AUSSERHALB']; }"""

if __name__ == "__main__":
    BILDER.mkdir(exist_ok=True)
    with sync_playwright() as pw:
        b = pw.chromium.launch(channel="chrome")
        for breite, hoehe in ((360, 640), (412, 915)):
            for name, pfad in SEITEN.items():
                p = seite(b, breite, hoehe)
                p.goto(BASIS + pfad)
                p.wait_for_timeout(2500)
                m = p.evaluate(MASSE)
                fehlt = [l for l in m.pop("links") if not l.startswith(("http", "#"))
                         and not (WURZEL / pfad.split("#")[0]).parent.joinpath(l.split("#")[0]).is_file()]
                print(breite, name, json.dumps(m, ensure_ascii=False), "fehlende Links:", fehlt, "Konsole:", p.fehler)
                p.screenshot(path=BILDER / f"{name}-{breite}.png", full_page=name != "start")
                p.context.close()
        for name, pfad in SEITEN.items():
            p = seite(b, 1280, 800)
            p.goto(BASIS + pfad)
            p.wait_for_timeout(2000)
            print("\nTAB", name)
            for _ in range(30):
                p.keyboard.press("Tab")
                p.wait_for_timeout(120)
                print("  ", p.evaluate(FOKUS))
            p.context.close()
        b.close()
