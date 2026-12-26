#!/usr/bin/env python3
import os, time, urllib.request, subprocess

URL = "http://127.0.0.1:5173"

def wait_server(timeout=15):
    t0 = time.time()
    while time.time() - t0 < timeout:
        try:
            urllib.request.urlopen(URL, timeout=1)
            return True
        except Exception:
            time.sleep(0.3)
    return False

def run_probe():
    srv = subprocess.Popen(
        ["npm", "run", "dev", "--", "--host", "127.0.0.1", "--port", "5173"],
        cwd=os.path.abspath(os.path.join(os.path.dirname(__file__), "..")), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True
    )
    try:
        if not wait_server():
            print("[PROBE ERROR] Vite server did not start on :5173")
            return

        # Пробуем Python playwright / camoufox из текущего окружения
        import shutil, glob
        from playwright.sync_api import sync_playwright
        bins = (
            glob.glob(os.path.expanduser("~/.cache/camoufox/**/camoufox*"), recursive=True)
            + [shutil.which("camoufox"), shutil.which("firefox"), shutil.which("firefox-esr"), shutil.which("chromium"), shutil.which("google-chrome")]
        )
        exe = next((b for b in bins if b and os.path.isfile(b) and os.access(b, os.X_OK)), None)
        print(f"[BROWSER BIN] {exe}")
        with sync_playwright() as p:
            if exe and ("chrom" in exe):
                browser = p.chromium.launch(executable_path=exe, headless=True)
            else:
                env = {**os.environ, "LIBGL_ALWAYS_SOFTWARE": "1", "MOZ_WEBRENDER": "1"}; browser = p.firefox.launch(executable_path=exe, headless=True, env=env, firefox_user_prefs={"webgl.force-enabled": True, "webgl.disabled": False, "layers.acceleration.force-enabled": True})
            page = browser.new_page(viewport={"width": 1280, "height": 800})
            logs, net_err, reqs = [], [], []
            page.on("request", lambda r: reqs.append(r.url.split(":5173")[-1]) if any(x in r.url for x in (".glb", ".json", "main.ts")) else None)
            page.on("console", lambda m: logs.append(f"[{m.type}] {m.text}"))
            page.on("pageerror", lambda e: logs.append(f"[pageerror] {e}"))
            page.on("response", lambda r: net_err.append(f"{r.status} {r.url}") if r.status >= 400 else None)

            page.goto(URL, wait_until="networkidle")
            page.wait_for_timeout(4500)

            hud_exists = page.locator("#qibo-hud").count() > 0
            text_before = page.locator("#qb-text").inner_text() if page.locator("#qb-text").count() else "MISSING"
            lang_btn = page.locator("#qb-lang").inner_text() if page.locator("#qb-lang").count() else "MISSING"

            if page.locator("#qb-lang").count():
                page.locator("#qb-lang").click()
                page.wait_for_timeout(400)
            text_after = page.locator("#qb-text").inner_text() if page.locator("#qb-text").count() else "MISSING"
            lang_btn_after = page.locator("#qb-lang").inner_text() if page.locator("#qb-lang").count() else "MISSING"

            scene_info = page.locator("#qibo-hud").get_attribute("data-scene") or "PENDING"
            print("=== [REAL WEB PROBE REPORT] ===")
            print(f"HUD mounted: {hud_exists}")
            print(f"Lang button: {lang_btn} -> {lang_btn_after}")
            print(f"Case text BEFORE click: {text_before[:100]}")
            print(f"Case text AFTER  click: {text_after[:100]}")
            print(f"Requested assets: {reqs}")
            print(f"Network 4xx/5xx: {net_err}")
            print(f"Console/Page errors: {logs}")
            print(f"3D Scene info: {scene_info}")
            if page.locator("#qb-next").count(): page.locator("#qb-next").click(); page.wait_for_timeout(900)
            next_case_text = page.locator("#qb-text").inner_text()[:90] if page.locator("#qb-text").count() else "NONE"
            print(f"Next case text: {next_case_text}")
            if page.locator("#qb-depth").count() and page.locator("#qb-insert").count():
                page.locator("#qb-depth").fill("32")
                page.locator("#qb-insert").click()
                page.wait_for_timeout(1200)
                print("Boundary Test Vital:", page.locator("#qb-vital").inner_text() if page.locator("#qb-vital").count() else "NONE")
                print("Boundary Test Log:", page.locator("#qb-log").inner_text() if page.locator("#qb-log").count() else "NONE")
            page.screenshot(path="probe_preview.png")
            print(f"Preview bytes: {os.path.getsize('probe_preview.png')}")
            print("Preview saved: site/probe_preview.png")
            browser.close()
    finally:
        srv.terminate()
        srv.wait(timeout=5)

if __name__ == "__main__":
    run_probe()
