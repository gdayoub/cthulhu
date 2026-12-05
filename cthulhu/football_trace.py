"""Follow the same live model calls as the map, or inspect the four recorded messages."""

import argparse
import json

from .football import allocate, bulletin, initial_board
from .football_agents import ARCHIVE, run_update
from .presenter import ensure_ready, local_client
from .storage import read


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument(
        "--live", action="store_true", help="Send new requests to local Qwen."
    )
    ap.add_argument("--step", type=int, choices=range(1, 5), default=1)
    ap.add_argument(
        "--json", action="store_true", help="Print full prompts and responses."
    )
    args = ap.parse_args()
    before = (
        initial_board()
        if args.step == 1
        else read(ARCHIVE / "examples" / f"{args.step - 1}.json")["board_after"]
    )
    if args.live:
        ensure_ready()
        doc = dict(
            **bulletin(args.step - 1, "WB", allocate(before)),
            at=args.step * 5,
            authority="Exercise staff",
        )
        row = run_update(
            doc,
            before,
            client=local_client(),
            progress=lambda role, r: print(
                f"Request {len(r['calls'])} to local Qwen from {role}", flush=True
            ),
        )
    else:
        print("Saved team review. No new requests.")
        row = read(ARCHIVE / "examples" / f"{args.step}.json")
    print(row["model"], row["endpoint"], sep="\n")
    print(row["source"]["name"], "-", row["source"]["body"])
    for name, agent in row["agents"].items():
        print(name, agent["note"])
        for c in agent["changes"]:
            print(" ", c["place"], c["state"], repr(c["quote"]))
    r = row["plan"]["sections"]["WB"]
    print("Section WB", r["gate"], r["destination"], sep=" -> ")
    print(len(row["changed_sections"]), "section assignments changed.")
    if args.json:
        print(json.dumps(row["calls"], ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
