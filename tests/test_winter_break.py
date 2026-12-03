"""Winter break: break entry matches the official page, FAQ section shows through Jan 11 then goes away.
Run: python3 -I tests/test_winter_break.py
"""
import functools, http.server, os, socketserver, threading
from playwright.sync_api import sync_playwright
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KEY = "42a03c7096d17d62a3ef7b37940b86a07d4d6b1a069916d1091f759482be7d55"
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a, **k): pass
    def end_headers(self):
        self.send_header("Cache-Control", "no-store"); super().end_headers()
srv = socketserver.TCPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=ROOT))
threading.Thread(target=srv.serve_forever, daemon=True).start()
base = f"http://127.0.0.1:{srv.server_address[1]}"
fails = []
def check(name, cond, detail=""):
    print(("ok   " if cond else "FAIL ") + name + ("" if cond else f"  -> {detail}"))
    if not cond: fails.append(name)

def open_at(b, vp, when):
    pg = b.new_context(viewport=vp).new_page()
    errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(base + "/index.html"); pg.evaluate(f"localStorage.setItem('whojAdmin','{KEY}')")
    pg.goto(base + f"/index.html?at={when}"); pg.wait_for_timeout(600)
    return pg, errs

with sync_playwright() as p:
    b = p.chromium.launch()
    for label, vp in [("desktop", {"width": 1280, "height": 800}), ("phone", {"width": 390, "height": 800})]:
        pg, errs = open_at(b, vp, "2026-12-05T12:00")
        sec = pg.locator("#winterbreak")
        check(f"{label}: winter break section shows", sec.count() == 1 and sec.is_visible())
        check(f"{label}: no script errors", not errs, errs)
        order = pg.evaluate("[...document.querySelectorAll('#index a')].map(a => a.hash)")
        check(f"{label}: first in the section index", order[:1] == ["#winterbreak"], order[:3])
        check(f"{label}: quick link is first in the row", pg.evaluate("document.querySelector('.quick a').hash") == "#winterbreak")
        txt = sec.inner_text()
        for need in ["5pm on Saturday, December 19", "Winter Break Stay Request", "Friday, January 8", "(616) 826-5859", "(616) 889-7920", "Ravine Mail & Package Center", "55 and 60 degrees"]:
            check(f"{label}: mentions {need}", need in txt)
        check(f"{label}: six rows in the hours grid", sec.locator(".bgrid > div").count() == 6)
        check(f"{label}: no sideways scrolling", pg.evaluate("document.documentElement.scrollWidth <= innerWidth + 1"))
        pg.fill("#q", "thermostat"); pg.wait_for_timeout(200)
        check(f"{label}: search finds the checklist", pg.evaluate("!document.getElementById('winterbreak').hidden"))

        pg, _ = open_at(b, vp, "2026-12-14T12:00")
        check(f"{label}: break banner appears a week ahead", pg.locator("#breakBanner").is_visible() and "Winter Break" in pg.locator("#breakBanner").inner_text())
        pg, _ = open_at(b, vp, "2026-12-19T12:00")
        check(f"{label}: Dec 19 desk note has Saturday hours", "Sat, Dec 19: 8am → 8pm" in pg.locator("#deskClosed").inner_text())
        check(f"{label}: break duty phone shown", pg.locator("#dutyNum").inner_text() == "(616) 826-5859")
        check(f"{label}: card says to call it when the desk is closed", "when the desk is closed" in pg.locator("#dutyBreak").inner_text(), pg.locator("#dutyBreak").inner_text())
        pg, _ = open_at(b, vp, "2026-12-26T12:00")
        check(f"{label}: desk shows closed Dec 26", "Closed today for break" in pg.locator("#deskClosed").inner_text())
        pg, _ = open_at(b, vp, "2027-01-08T12:00")
        check(f"{label}: regular duty phone back Jan 8", pg.locator("#dutyNum").inner_text() == "(616) 889-7920")
        pg, _ = open_at(b, vp, "2027-01-11T12:00")
        check(f"{label}: section still there Jan 11", pg.locator("#winterbreak").count() == 1)
        pg, _ = open_at(b, vp, "2027-01-12T12:00")
        check(f"{label}: section gone Jan 12", pg.locator("#winterbreak").count() == 0)
        check(f"{label}: quick link gone Jan 12", pg.locator('.quick a[href="#winterbreak"]').count() == 0)
        check(f"{label}: nothing else broke Jan 12", pg.locator("#overnight").count() == 1)
    b.close()
print("\nALL PASSED" if not fails else f"\n{len(fails)} FAILED: {fails}")
raise SystemExit(1 if fails else 0)
