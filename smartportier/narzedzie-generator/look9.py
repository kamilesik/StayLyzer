COMMAND, SHELL_DIR, RUNTIME_DIR, WORK_DIR = "/usr/local/bin/frame-emulator","/opt/frame-emulator/sets/9b8cd5e60082f160dd0bfb8dd623452974cef63fff9512922f5da33a0e4f95db/shell","/opt/frame-emulator/sets/9b8cd5e60082f160dd0bfb8dd623452974cef63fff9512922f5da33a0e4f95db/runtime","/opt/frame-emulator/run"
TYPE_FILES, PROJECT = "/opt/frame-emulator/run/type-5iixr66e","/tmp/proj/project"
import json, os, subprocess, sys, tempfile
from playwright.sync_api import sync_playwright
os.environ.setdefault("NO_PROXY","127.0.0.1,localhost"); os.environ.pop("NODE_OPTIONS",None)
out=tempfile.mkdtemp(prefix="look-",dir=WORK_DIR)
serve=subprocess.Popen([COMMAND,"serve",TYPE_FILES,"--shell-dir",SHELL_DIR,"--runtime-dir",RUNTIME_DIR,"--contract","0.2.47","--caps-from-meta","--project",PROJECT],stdout=subprocess.PIPE,text=True)
try:
    ready=json.loads(serve.stdout.readline())
    with sync_playwright() as pw:
        b=pw.chromium.connect_over_cdp(ready["cdp"]); page=b.contexts[0].new_page()
        errs=[]; page.on("console",lambda m: errs.append(m.text[:200]) if m.type=="error" else None); page.on("pageerror",lambda e: errs.append("UNCAUGHT "+str(e)[:300]))
        page.set_viewport_size({"width":1300,"height":900})
        page.goto(ready["shellUrl"]); page.wait_for_timeout(6000)
        page.wait_for_timeout(1500)
        page.mouse.move(650,500)
        for k in range(0,4):
            page.screenshot(path=f"{out}/r{k:02d}.png"); page.mouse.wheel(0,760); page.wait_for_timeout(450)
        print(out); print(errs[:10])
finally:
    serve.terminate()
