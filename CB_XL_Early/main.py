# 把整个 CB_XL_Early 放在 Cases、shared、CB 旁边，然后运行 python CB_XL_Early/main.py。
CASES = ["XL_01", "XL_02", "XL_03"]
STRATEGIES = ["Enhanced_VI4_Early"]  # 普通交付对照可改为 "Enhanced_VI4"
CAPACITIES = [3]
MP_BRANCH = "P2"  # 可切换为 "P1" 或 "Default"。SP 始终默认。
INPUT_DIR = "Cases"
OUTPUT_DIR = "Results_Graded"
SETTINGS = dict(
    mp_branch=MP_BRANCH, mp_first_seconds=300, sp_reserve_seconds=60,
    solver_limit=3600, threads=1, seed=19, gap=0.0,
    integrality_tolerance=1e-8, log_level=2, planning_horizon=10080,
    turnaround_time=35, maintenance_duration=480, max_ground_time=1440,
)

import sys
import json
import time
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace
from importlib.metadata import version

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "shared"))
from experiment import check_license
from case_io import load, network, write_csv
from benders_xl import benders


def launch(method,solve,cases,strategies,capacities,settings,input_dir,output_dir):
    root=Path(__file__).resolve().parents[1]
    dest=root/output_dir/method/datetime.now().strftime('%Y%m%d_%H%M%S_%f')
    dest.mkdir(parents=True)
    c=SimpleNamespace(**settings)
    valid = {method: {'Enhanced_VI4', 'Enhanced_VI4_Early'}}
    if set(strategies)-valid[method] or set(capacities)-{1,2,3}:
        raise ValueError('Unknown strategy or capacity')
    (dest/'settings.json').write_text(json.dumps(dict(settings=settings,cases=cases,strategies=strategies,
        capacities=capacities,cplex_package=version('cplex')),indent=2))
    rows=[]
    large_license_checked=False
    for case in cases:
        f,a,_=load(root/input_dir/(case+'.xlsx'))
        n=network(c,f,a)
        for cap in capacities:
            for strategy in strategies:
                out=dest/case/strategy/f'C{cap}'
                out.mkdir(parents=True)
                start=time.perf_counter()
                print(case,strategy,'C=',cap,flush=True)
                try:
                    if not large_license_checked and sum(map(len,n.S.values()))>1000:
                        check_license()
                        large_license_checked=True
                    row=solve(c,f,a,n,cap,strategy,out)
                except Exception as exc:
                    import traceback
                    (out/'error.txt').write_text(traceback.format_exc(),encoding='utf8')
                    row=dict(status='error',objective=None,validation=False,total_seconds=time.perf_counter()-start,error=str(exc))
                    print(str(exc),flush=True)
                row.update(case=case,strategy=strategy,capacity=cap,result_dir=str(out.relative_to(dest)))
                rows.append(row)
                keys=dict.fromkeys(k for r in rows for k in r)
                write_csv(dest/'summary.csv',[{k:r.get(k) for k in keys} for r in rows])
    print(dest)
    if any(r['status']=='error' for r in rows):
        raise SystemExit(1)

if __name__ == "__main__":
    launch("CB_XL_Early", benders, CASES, STRATEGIES, CAPACITIES, SETTINGS, INPUT_DIR, OUTPUT_DIR)
