import json
import time
from solver import solve
from search_trace import SearchTrace


from model import Routing
from validate import validate


def exact(c,f,a,n,cap,scheme,RESULT):
    name=f"Integrated_{scheme}_C{cap}"
    start=time.perf_counter()
    model=Routing(c,f,a,n,cap)
    model.priority(scheme,RESULT/(name+".ord"))
    with (RESULT/(name+".log")).open("w") as log, (RESULT/"progress.csv").open("w", newline="", encoding="utf-8-sig") as stream:
        trace = SearchTrace(stream, start, getattr(c, "progress_interval_seconds", 5))
        model.m.add_progress_listener(trace)
        trace.record("solve_start")
        model.m.parameters.timelimit=max(.001,c.solver_limit-(time.perf_counter()-start))
        sol,info=solve(model,log)
        trace.record("solve_end", sol.objective_value if sol is not None else None,
                     info["bound"], info["gap"], info["nodes"])
    row=dict(algorithm=name,**info,**trace.times,progress_file="progress.csv",objective=None,validation=False,solution_file="")
    if sol:
        route=model.extract(sol)
        obj=validate(c,f,a,route,cap)
        assert abs(obj-sol.objective_value)<1e-6
        row.update(objective=obj,validation=True,solution_file=name+".json")
        (RESULT/row["solution_file"]).write_text(json.dumps(route,indent=2))
    model.m.end()
    row["total_seconds"]=time.perf_counter()-start
    return row


