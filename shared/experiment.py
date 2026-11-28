import json
import time
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace
from importlib.metadata import version
from case_io import load,network,write_csv
def check_license():
    # All nine benchmark networks exceed the restricted edition's model size.
    import cplex
    with cplex.Cplex() as probe:
        probe.set_log_stream(None)
        probe.set_results_stream(None)
        probe.set_error_stream(None)
        probe.variables.add(types="B"*1001)
        try:
            probe.solve()
        except cplex.exceptions.CplexSolverError as exc:
            if exc.args[-1]==1016:
                raise RuntimeError("CPLEX 1016：当前 Python 接口使用限规模授权。请连接本机已授权的完整 CPLEX，再运行论文规模案例。") from exc
            raise


def launch(method,solve,cases,strategies,capacities,settings,input_dir,output_dir):
    root=Path(__file__).resolve().parents[1]
    dest=root/output_dir/method/datetime.now().strftime('%Y%m%d_%H%M%S_%f')
    dest.mkdir(parents=True)
    c=SimpleNamespace(**settings)
    valid={'MILP':{'Default','P1','P2'},'CB':{'Basic','Strong','Enhanced','Enhanced_VI4','Enhanced_ALL','Enhanced_ALL_Early','Enhanced_VI4_Early'}}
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
