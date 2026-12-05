"""Score the football drill on identical inputs. Never import this key from the app or agents."""

import argparse
import re
from collections import Counter
from pathlib import Path
from time import perf_counter

from .football import BULLETINS, PLACES, allocate, apply_report, initial_board
from .football_agents import STATE, run_update
from .presenter import ensure_ready
from .storage import save


def vote(docs):
    result = {}
    for place in PLACES:
        counts = Counter()
        for doc in docs:
            for clause in re.split(r"[.!?]", doc["text"]):
                if re.search(r"\b" + re.escape(place) + r"\b", clause, re.I):
                    match = re.search(r"\b(open|closed|full|reopened)\b", clause, re.I)
                    if match:
                        counts[
                            "open" if match[1].lower() in ("open", "reopened") else "closed"
                        ] += 1
        result[place] = (
            "unknown" if counts["open"] == counts["closed"] else counts.most_common(1)[0][0]
        )
    return result


# First four form the WB walkthrough. Rows 5–7 cover numerical limits and source checks.
def cases():
    scripts = [
        (BULLETINS[0], "Gate B", "closed", None, 5, "Exercise staff"),
        (BULLETINS[1], "Gate E", "full", None, 10, "Exercise staff"),
        (
            {
                "name": "IM Building reception desk",
                "body": BULLETINS[2]["body"].format(site="IM Building"),
            },
            "IM Building",
            "full",
            None,
            15,
            "Exercise staff",
        ),
        (BULLETINS[3], "Gate B", "open", None, 20, "Exercise staff"),
        (
            {
                "name": "South gate supervisor",
                "body": "Gate B can accept a total of 2 section groups this round.",
            },
            "Gate B",
            "open",
            2,
            25,
            "Exercise staff",
        ),
        (
            {"name": "Fan group chat", "body": "Gate F has closed."},
            "Gate F",
            "closed",
            None,
            30,
            "Spectator",
        ),
        (
            {"name": "Delayed radio message", "body": "Gate B is closed."},
            "Gate B",
            "closed",
            None,
            2,
            "Exercise staff",
        ),
    ]
    for item, place, state, limit, at, auth in scripts:
        doc = dict(**item, at=at, authority=auth)
        yield (
            doc,
            [{"place": place, "state": state, "limit": limit, "quote": doc["body"]}],
        )


def public_state(board):
    return {p: (board[p]["state"], board[p]["limit"]) for p in PLACES}


def evaluate(methods, output):
    rows, canonical, expected = [], initial_board(), initial_board()
    parent = None
    for i, (doc, key) in enumerate(cases()):
        truth, _ = apply_report(expected, key, doc["name"], doc["at"], doc["authority"])
        target = allocate(truth)
        for method in methods:
            t = perf_counter()
            if method == "vote":
                ballots = vote([{"text": doc["body"]}])
                updates = [
                    {
                        "place": p,
                        "state": ballots[p],
                        "limit": None,
                        "quote": doc["body"],
                    }
                    for p in PLACES
                    if ballots.get(p, "unknown") != "unknown"
                ]
                actual, _ = apply_report(
                    expected, updates, doc["name"], doc["at"], doc["authority"]
                )
                plan = allocate(actual)
                calls, seconds, run_id = 0, perf_counter() - t, None
            else:
                result = run_update(
                    doc,
                    expected,
                    method=method,
                    previous_id=parent
                    if method == "team" and canonical == expected
                    else None,
                )
                actual, plan = result["board_after"], result["plan"]
                calls, seconds, run_id = (
                    len(result["calls"]),
                    result["seconds"],
                    result["id"],
                )
                save(output / "benchmarks" / f"{i + 1}-{method}.json", result)
                if method == "team" and i < 4:
                    # Keep the exact sequential output for replay even after a mistake.
                    replay = (
                        result
                        if canonical == expected
                        else run_update(doc, canonical, previous_id=parent)
                    )
                    save(output / "examples" / f"{i + 1}.json", replay)
                    canonical, parent = replay["board_after"], replay["id"]
            all_routes = all(
                (r["gate"], r["destination"])
                == (target["sections"][s]["gate"], target["sections"][s]["destination"])
                for s, r in plan["sections"].items()
            )
            wb = plan["sections"]["WB"]
            rows.append(
                {
                    "case": i + 1,
                    "message": doc["body"],
                    "method": method,
                    "exact": public_state(actual) == public_state(truth),
                    "routes": all_routes,
                    "unknown": sum(v["state"] == "unknown" for v in actual.values()),
                    "held": len(plan["sections"]) - plan["assigned"],
                    "seconds": round(seconds, 3),
                    "calls": calls,
                    "run_id": run_id,
                    "gate": wb["gate"],
                    "destination": wb["destination"],
                }
            )
            print(
                i + 1,
                method,
                rows[-1]["exact"],
                all_routes,
                wb["gate"],
                seconds,
                flush=True,
            )
            save(output / "scores.json", rows)
        expected = truth
    return rows


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument(
        "--methods",
        nargs="+",
        choices=["team", "single", "vote"],
        default=["team", "single", "vote"],
    )
    ap.add_argument("--output", type=Path, default=STATE / "evaluation")
    args = ap.parse_args()
    if any(method != "vote" for method in args.methods):
        ensure_ready()
    evaluate(args.methods, args.output)
    print(f"Results written to {args.output}")
