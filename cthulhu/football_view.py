"""Session and persistence for the live football drill. The browser never supplies gate states."""

import itertools
from datetime import time
from html import escape
from uuid import uuid4

import streamlit as st

from .football import BULLETINS, PAIRS, allocate, bulletin, clock_text, initial_board
from .football_agents import ARCHIVE, STATE, run_update
from .presenter import MODEL, ensure_ready, local_client
from .storage import read, save


def fresh():
    return {
        "board": initial_board(),
        "rows": [],
        "step": 0,
        "section": "WB",
        "mode": "opening",
        "error": "",
        "failed": None,
        "practice": uuid4().hex,
    }


def receive():
    event = dict(st.session_state.stadium_map.event or {})
    if not event or (
        event.get("eventId")
        and event["eventId"] == st.session_state.get("football_last_event")
    ):
        return
    st.session_state.football_last_event = event.get("eventId")
    st.session_state.football_event = event
    st.session_state.drill_revision = st.session_state.get("drill_revision", 0) + 1


def minute(value):
    t = time.fromisoformat(value)
    n = 60 * (t.hour - 14) + t.minute
    if not 0 <= n < 600:
        raise ValueError("Use a drill time between 14:00 and 23:59.")
    return n


def saved_paths():
    # Old OneDrive sessions remain discoverable after the storage migration.
    return {
        p.stem: p
        for base in (ARCHIVE, STATE)
        for p in (base / "practice").glob("*.json")
    }


def saved_drills():
    found = []
    for p in sorted(
        saved_paths().values(),
        key=lambda x: x.stat().st_mtime,
        reverse=True,
    )[:10]:
        try:
            record = read(p)
            found.append({"id": p.stem, "name": record["title"], "at": record["at"]})
        except (OSError, KeyError, ValueError):
            continue
    return found


def restore(rows, step, section):
    if not rows or not all(
        r.get("complete") and r.get("method") == "team" for r in rows
    ):
        raise ValueError("This saved drill has no complete team review.")
    if rows[0]["board_before"] != initial_board() or any(
        before["board_after"] != after["board_before"]
        for before, after in itertools.pairwise(rows)
    ):
        raise ValueError("The saved drill does not form a continuous history.")
    return {
        **fresh(),
        "board": rows[-1]["board_after"],
        "rows": rows,
        "step": step,
        "section": section,
        "mode": "replay",
    }


def live_progress(role, row, panel):
    first = row["agents"].get("RAVEN")
    accepted = ""
    if first:
        accepted = (
            "<p><strong>RAVEN proposed</strong> &nbsp;"
            + escape(
                ", ".join(c["place"] + " " + c["state"] for c in first["changes"])
                or "No change"
            )
            + "</p>"
        )
    caption = (
        "RAVEN is extracting the location, status and exact quote."
        if role == "RAVEN"
        else "OMEN is checking that proposal against the original message."
    )
    panel.html(f"""<section data-football-live="{role}" role="status" style="background:#171d27;color:#f2f6ff;border-left:4px solid #fb657d;font:16px/1.5 Segoe UI,sans-serif;padding:16px 22px">
        <small>LOCAL QWEN3.8-27B &nbsp; / &nbsp; LIVE REQUEST {len(row["calls"])}</small>
        <div><strong>{caption}</strong></div><div>“{escape(row["source"]["body"])}”</div>{accepted}</section>""")


def current(pending_view=None):
    from .egress import SECTIONS

    ss = st.session_state
    if "football_drill" not in ss:
        ss.football_drill = fresh()
    s = ss.football_drill
    e = ss.pop("football_event", {})
    action = e.get("action")
    painted = False
    if e.get("section") in SECTIONS:
        s["section"] = e["section"]
    try:
        if action == "fbReset":
            s = ss.football_drill = fresh()
        elif action == "fbReplay":
            ix = int(e["step"])
            if ix not in range(1, 5):
                raise ValueError("Unknown example.")
            rows = [read(ARCHIVE / "examples" / f"{i}.json") for i in range(1, ix + 1)]
            s = ss.football_drill = restore(rows, ix, "WB")
        elif action == "fbRestore":
            key = e.get("id")
            if key not in [x["id"] for x in saved_drills()]:
                raise ValueError("Saved walkthrough unavailable.")
            archive = read(saved_paths()[key])
            s = ss.football_drill = restore(
                archive["rows"], archive["step"], archive["section"]
            )
        elif action in ("fbNext", "fbWrite", "fbRetry"):
            s["error"] = ""
            step = s["step"]
            future = min(599, max([0] + [r["source"]["at"] for r in s["rows"]]) + 5)
            if action == "fbNext":
                if step >= 4:
                    raise ValueError("All four guided messages have been sent.")
                doc = dict(
                    **bulletin(step, s["section"], allocate(s["board"])),
                    at=future,
                    authority="Exercise staff",
                )
                advance = True
            elif action == "fbRetry":
                if not s["failed"]:
                    raise ValueError("There is no pending message.")
                doc, advance = s["failed"]
            else:
                doc = {
                    "name": str(e["name"]).strip(),
                    "body": str(e["body"]).strip(),
                    "authority": e["authority"],
                    "at": minute(e["at"]),
                }
                advance = False
            s["failed"] = [doc, advance]
            panel = st.empty()
            if pending_view:
                pending_view({**payload(s), "pending": doc})
                painted = True
            with panel:
                st.info("Connecting to local Qwen3.8-27B…")
            ensure_ready()
            row = run_update(
                doc,
                s["board"],
                client=local_client(),
                previous_id=s["rows"][-1]["id"] if s["rows"] else None,
                progress=lambda role, partial: live_progress(role, partial, panel),
            )
            # Commit before another Streamlit call. Any UI write can yield to a
            # queued rerun after inference succeeds. Never lose the new board.
            new_rows = [*s["rows"], row]
            updated_step = step + int(advance)
            save(
                STATE / "practice" / (s["practice"] + ".json"),
                {
                    "title": doc["name"] + " · " + doc["body"][:72],
                    "at": row["started"],
                    "section": s["section"],
                    "rows": new_rows,
                    "step": updated_step,
                },
            )
            s.update(
                board=row["board_after"],
                rows=new_rows,
                step=updated_step,
                mode="live",
                failed=None,
            )
    except Exception as exc:  # noqa: BLE001 - surface provider or disk errors without losing the last completed map
        s["error"] = f"{type(exc).__name__}: {exc}"
    if painted:
        # Use the same map widget exactly once per render. Drop the progress
        # banner on the next pass and show the saved result or the exact failure.
        st.rerun()
    return payload(s)


def payload(s):
    plan = allocate(s["board"])
    rows = s["rows"]
    latest = rows[-1] if rows else None
    compact = [] if not latest else latest["calls"]
    old_plan = allocate(latest["board_before"]) if latest else None
    history = [
        {
            "name": r["source"]["name"],
            "text": r["source"]["body"],
            "time": clock_text(r["source"]["at"]),
            "authority": r["source"]["authority"],
            "decisions": r["decisions"],
            "changes": len(r["changed_sections"]),
        }
        for r in rows
    ]
    scores_path = ARCHIVE / "scores.json"
    return {
        "plan": plan,
        "runId": latest["id"] if latest else None,
        "storage": str(STATE),
        "previousPlan": old_plan and old_plan["sections"],
        "board": s["board"],
        "pairs": PAIRS,
        "section": s["section"],
        "step": s["step"],
        "mode": s["mode"],
        "model": MODEL,
        "bulletins": BULLETINS,
        "error": s["error"],
        "failed": s["failed"][0] if s["failed"] else None,
        "history": history,
        "scores": read(scores_path) if scores_path.is_file() else [],
        "agents": latest["agents"] if latest else {},
        "calls": compact,
        "seconds": latest["seconds"] if latest else 0,
        "endpoint": latest["endpoint"] if latest else "",
        "nextTime": clock_text(
            min(599, max([0] + [r["source"]["at"] for r in rows]) + 5)
        ),
        "saved": saved_drills(),
        "examples": [
            i for i in range(1, 5) if (ARCHIVE / "examples" / f"{i}.json").exists()
        ],
    }
