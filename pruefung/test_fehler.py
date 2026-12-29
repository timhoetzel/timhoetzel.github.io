"""Ein Test je behobenem Fehler. Start: .venv/Scripts/python pruefung/test_fehler.py"""
import re, sys
from playwright.sync_api import sync_playwright
from messen import BASIS, seite


def oeffnen(b, pfad, breite=1280, hoehe=800, bewegung="reduce"):
    p = seite(b, breite, hoehe, reduced_motion=bewegung)
    p.goto(BASIS + pfad)
    p.wait_for_timeout(1200)
    return p


def steuern_tastatur(b):
    """Enter und Leertaste auf einem Hand- oder Fuß-Knopf wählen genau dieses Glied."""
    p = oeffnen(b, "index.html")
    p.click("#modus")
    p.wait_for_timeout(500)
    for i, taste in ((1, "Enter"), (2, " ")):
        p.keyboard.press("q")
        knopf = p.locator("#glieder button").nth(i)
        knopf.focus()
        p.keyboard.press(taste)
        p.wait_for_timeout(300)
        assert knopf.get_attribute("aria-pressed") == "true", f"{taste!r} wählt den Knopf nicht aus"


def fokus_abseilen(b):
    """Nach „Abseilen“ und „Zur Kletterroute“ per Tastatur bleibt der Fokus auf der Seite."""
    for bewegung in ("reduce", "no-preference"):
        p = oeffnen(b, "index.html", bewegung=bewegung)
        p.evaluate("scrollTo({top:0,behavior:'instant'})")
        p.locator("#mitte").wait_for()
        p.locator("#mitte").focus()
        p.keyboard.press("Enter")
        p.wait_for_function("document.getElementById('pult').hidden", timeout=30000)
        p.wait_for_timeout(500)
        assert p.evaluate("document.activeElement.tagName") == "H2", f"nach Abseilen kein Fokus ({bewegung})"
        p.evaluate("scrollTo({top:0,behavior:'instant'})")
        p.locator("#mitte.zurueck").wait_for()
        p.locator("#mitte").focus()
        p.keyboard.press("Enter")
        p.wait_for_timeout(2500)
        assert p.evaluate("document.activeElement.id") == "weiter", f"nach Zur Kletterroute kein Fokus ({bewegung})"


def bausatz_stand(b):
    """Ob ein Teil gebaut ist, steht auch im Namen des Knopfs, nicht nur in der Farbe."""
    p = oeffnen(b, "bausatz/index.html")
    name = lambda i: p.locator("#liste button").nth(i).get_attribute("aria-label")
    assert name(0) == "Teil 1: Rumpf", name(0)
    p.click("#weiter")
    assert name(0) == "Teil 1: Rumpf, gebaut", name(0)
    assert name(1) == "Teil 2: Brustpanzer", name(1)
    p.click("#allesknopf")
    assert name(12) == "Teil 13: Gewehr, gebaut", name(12)
    p.click("#zurueck")
    assert name(0) == "Teil 1: Rumpf", name(0)


def bausatz_knopfzeile(b):
    """Bei 360 px bleiben beide Bau-Knöpfe nebeneinander und im ersten Bildschirm."""
    p = oeffnen(b, "bausatz/index.html", 360, 640)
    for schritt in range(2):
        unten = p.evaluate("[...document.querySelectorAll('.aktionen button:not([hidden])')].map(e=>Math.round(e.getBoundingClientRect().bottom))")
        assert max(unten) <= 640, f"Knopf unterhalb des Bildschirms nach {schritt} Teilen: {unten}"
        p.click("#weiter")


def hover_kontrast(b):
    """Weiße Schrift auf den roten Knöpfen hat auch beim Überfahren mindestens 4,5:1."""
    p = oeffnen(b, "bausatz/index.html")
    for wahl in ("#weiter", ".knopf"):
        p.locator(wahl).hover()
        farbe = p.locator(wahl).evaluate("e=>getComputedStyle(e).backgroundColor")
        r, g, bl = [c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4 for c in (int(v) / 255 for v in re.findall(r"\d+", farbe)[:3])]
        kontrast = 1.05 / (.2126 * r + .7152 * g + .0722 * bl + .05)
        assert kontrast >= 4.5, f"{wahl}: {kontrast:.2f}:1"


if __name__ == "__main__":
    offen = 0
    with sync_playwright() as pw:
        b = pw.chromium.launch(channel="chrome")
        for test in (steuern_tastatur, fokus_abseilen, bausatz_stand, bausatz_knopfzeile, hover_kontrast):
            try:
                test(b)
                print("OK    ", test.__name__)
            except Exception as e:
                offen += 1
                print("FEHLER", test.__name__, "-", str(e).splitlines()[0])
        b.close()
    sys.exit(offen)
