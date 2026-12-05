"""Launch a fresh app, deny model connections in that process, and inspect actual saved runs."""

import argparse
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from urllib.request import urlopen

from playwright.sync_api import expect, sync_playwright


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--project", type=Path, default=Path.cwd())
    ap.add_argument("--port", type=int, default=8542)
    ap.add_argument("--require-custom", action="store_true")
    args = ap.parse_args()
    marker = tempfile.TemporaryDirectory()
    blocked = str(Path(marker.name) / "attempt.txt")
    script = """import sys,runpy
from pathlib import Path
def audit(event,args):
    if event=='socket.connect' and isinstance(args[1],tuple) and args[1][1]==9931:
        Path(MARKER).write_text('A model connection was attempted.')
        raise ConnectionError('Model is offline for this test.')
sys.addaudithook(audit)
sys.argv=['streamlit','run','app.py','--server.port',PORT,'--server.address','127.0.0.1','--server.headless','true','--server.fileWatcherType','none']
runpy.run_module('streamlit',run_name='__main__')
""".replace("MARKER", repr(blocked)).replace("PORT", repr(str(args.port)))
    proc = subprocess.Popen(
        [sys.executable, "-B", "-c", script],
        cwd=args.project,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    url = f"http://127.0.0.1:{args.port}"
    try:
        for _ in range(100):
            if proc.poll() is not None:
                raise RuntimeError("Test server failed to start")
            try:
                if urlopen(url + "/_stcore/health", timeout=0.5).read() == b"ok":
                    break
            except OSError:
                time.sleep(0.24)
        else:
            raise RuntimeError("Test server never became healthy")
        with sync_playwright() as w:
            b = w.chromium.launch(channel="chrome")
            p = b.new_page()
            p.goto(url)
            expect(p.locator("#fbAssignedGate")).to_have_text("Gate B", timeout=30000)
            all_routes = p.locator("#ops").evaluate("""root=>{
                const keys=[...root.querySelector('#fbSeat').options].map(o=>o.value)
                return keys.every(k=>{
                    const select=root.querySelector('#fbSeat');select.value=k;select.dispatchEvent(new Event('change',{bubbles:true}))
                    const a=root.querySelector('.fbMap.inside .trace.current'), b=root.querySelector('.fbMap.out .trace.current')
                    return a?.dataset.section===k && a.dataset.gate===b?.dataset.gate && !!b.dataset.destination
                }) && keys.length===103
            }""")
            assert all_routes
            p.locator('[data-fb="archive"]').click()
            p.locator('[data-fb="replay3"]').click()
            expect(p.locator("#fbAssignedGate")).to_have_text("Gate F", timeout=15000)
            expect(p.locator(".fbResult")).to_contain_text("SAVED REVIEW")
            if args.require_custom:
                p.locator('[data-fb="archive"]').click()
                p.get_by_role(
                    "button",
                    name="Exercise control desk · Gate B can accept a total of 2 section groups this round.",
                    exact=True,
                ).first.click()
                expect(p.locator("#fbAssignedGate")).to_have_text(
                    "Gate F", timeout=15000
                )
                expect(p.locator(".fbImpact")).to_contain_text("2 section groups")
                expect(p.locator(".fbResult")).to_contain_text("SAVED REVIEW")
            b.close()
        assert not Path(blocked).exists()
        print(
            "103 complete map routes; fresh process replay passed with zero attempts to contact the model.",
            flush=True,
        )
    finally:
        proc.terminate()
        proc.wait(timeout=15)
        marker.cleanup()


if __name__ == "__main__":
    main()
