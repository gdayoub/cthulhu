"""Exercise the actual map controls. Pass --live to send two new requests per message."""

import argparse
from pathlib import Path

from playwright.sync_api import expect, sync_playwright


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default="http://127.0.0.1:8518")
    ap.add_argument("--live", action="store_true")
    ap.add_argument("--shots", type=Path)
    args = ap.parse_args()
    with sync_playwright() as w:
        browser = w.chromium.launch(channel="chrome")
        ctx = browser.new_context(viewport={"width": 1440, "height": 900})
        p = ctx.new_page()
        errors = []
        p.on("pageerror", lambda e: errors.append(str(e)))
        p.goto(args.url + "/?football=1")
        btn = lambda k: p.locator('[data-fb="' + k + '"]').first
        gate = p.locator("#fbAssignedGate")

        def shot(name):
            if args.shots:
                args.shots.mkdir(parents=True, exist_ok=True)
                p.screenshot(path=str(args.shots / (name + ".png")))

        try:
            expect(gate).to_have_text("Gate B", timeout=30000)
            assert p.locator(".fbMap.inside g.seat").count() == 103
            assert p.locator(".fbMap.inside g.sign").count() == 6
            assert p.locator("#fbSeat option").count() == 103
            expect(p.locator(".fbMap.out .trace.current")).to_have_attribute(
                "data-destination", "Bryce Jordan Center"
            )
            shot("football-opening")
            p.locator("#fbSeat").select_option("Press box")
            expect(gate).not_to_have_text("No gate available")
            p.locator('g.seat[aria-label="Section WB"] polygon').click()
            expect(gate).to_have_text("Gate B")
            for i, (g, site, previous) in enumerate(
                (
                    ("Gate E", "Ag Arena", "Gate B"),
                    ("Gate C", "IM Building", "Gate E"),
                    ("Gate F", "Multi-Sport", "Gate C"),
                    ("Gate B", "Bryce Jordan Center", "Gate F"),
                ),
                1,
            ):
                if args.live:
                    btn("next").click()
                    p.locator('[data-football-live="RAVEN"]').wait_for(timeout=45000)
                    expect(p.locator(".football[aria-busy=true] .fbMap.inside .trace.current")).to_have_attribute("data-gate", previous)
                    p.locator('[data-football-live="OMEN"]').wait_for(timeout=90000)
                else:
                    btn("archive").click()
                    btn("replay" + str(i)).click()
                expect(gate).to_have_text(g, timeout=120000)
                expect(p.locator(".fbMap.inside .trace.former")).to_have_attribute(
                    "data-gate", previous
                )
                expect(p.locator(".fbMap.out .trace.former")).to_have_attribute(
                    "data-gate", previous
                )
                expect(p.locator(".fbMap.out .trace.current")).to_have_attribute(
                    "data-destination", site
                )
                print("Step", i, g, site, flush=True)
                if i in (1, 3):
                    shot("football-update-" + str(i))
                if i == 1:
                    btn("evidence").click()
                    expect(p.get_by_role("dialog")).to_contain_text("Gate B is closed")
                    expect(p.get_by_role("dialog")).to_contain_text("OMEN")
                    shot("football-evidence")
                    btn("close").click()
            btn("capacity").click()
            expect(p.get_by_role("dialog")).to_contain_text("Free slots")
            btn("close").click()
            btn("why").click()
            expect(p.get_by_role("dialog")).to_contain_text(
                "Both had a free group slot"
            )
            btn("close").click()
            if args.live:
                btn("write").click()
                p.locator('textarea[name="body"]').fill(
                    "Gate B can accept a total of 2 section groups this round."
                )
                p.locator("#fbForm button[type=submit]").click()
                expect(gate).to_have_text("Gate F", timeout=120000)
                btn("capacity").click()
                expect(
                    p.get_by_role("row").filter(
                        has=p.get_by_role("cell", name="Gate B", exact=True)
                    )
                ).to_contain_text("2 / 2")
                btn("close").click()
            btn("reset").click()
            expect(gate).to_have_text("Gate B", timeout=15000)
            p.set_viewport_size({"width": 390, "height": 844})
            shot("football-mobile")
            assert p.locator(".fbShell").evaluate("e=>e.scrollWidth<=e.clientWidth+2")
            assert not errors, errors
        except Exception:
            shot("football-error")
            print("Page errors", errors, flush=True)
            print(p.locator("body").inner_text()[:1200], flush=True)
            raise
        finally:
            browser.close()


if __name__ == "__main__":
    main()
