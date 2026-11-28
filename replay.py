"""Replay one report configuration using archived settings and distributed workbooks."""
import argparse
import csv
import json
from pathlib import Path
import runpy
import sys

ROOT = Path(__file__).resolve().parent

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("table", type=int, choices=(4, 5, 6, 7))
    parser.add_argument("case", help="e.g. L03")
    parser.add_argument("method", help="method key in evidence/report_crosswalk.csv")
    args = parser.parse_args()
    with (ROOT / "evidence/report_crosswalk.csv").open() as source:
        row = next((r for r in csv.DictReader(source) if
                    (r["table"], r["case"], r["method"]) ==
                    (str(args.table), args.case.upper(), args.method)), None)
    if row is None:
        parser.error("No such table/case/method combination. See evidence/report_crosswalk.csv.")
    run = row["run"] or "20261120_164115_823325"  # M03/P1 source for the documented discrepancy
    cfg = json.loads((ROOT / "archive" / run / "settings.json").read_text())
    method = args.method
    if args.table == 7:
        folder = "CB_XL_Early"
    elif method in ("CB1", "CB2"):
        folder = "CB_P" + method[-1]
    elif method in ("Default", "P1", "P2"):
        folder = "MILP"
    else:
        folder = "CB"
    sys.path.insert(0, str(ROOT / folder))
    entry = runpy.run_path(str(ROOT / folder / "main.py"))
    label = args.case.upper()
    scale = {"S":"Small", "M":"Medium", "L":"Large", "XL":"XL"}[label[:-2]]
    case = scale + "_" + label[-2:]
    strategy = ("Enhanced_VI4_Early" if args.table == 7 else "Enhanced_VI4"
                if method in ("CB1", "CB2") else method)
    settings = dict(entry["SETTINGS"], **cfg["settings"])
    cap = {"Small":1, "Medium":1, "Large":2, "XL":3}[scale]
    entry["launch"](folder, entry["exact" if folder == "MILP" else "benders"],
                    [case], [strategy], [cap], settings, "Cases", "replays")

if __name__ == "__main__":
    main()
