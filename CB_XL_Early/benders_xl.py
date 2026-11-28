from math import isfinite
import json
from time import perf_counter
from case_io import write_csv
from solver import solve
from model import Routing
from validate import validate


def benders(c, f, a, n, capacity, version, RESULT):
    early = version.endswith("_Early")
    if version not in {"Enhanced_VI4", "Enhanced_VI4_Early"} or c.mp_branch not in {"P1", "P2", "Default"}:
        raise ValueError("Unsupported strategy or MP branch setting")
    if early and min(c.mp_first_seconds, c.sp_reserve_seconds) <= 0:
        raise ValueError("MP slice and SP reserve must be positive")
    start = perf_counter()
    deadline = start + c.solver_limit
    name = f"CB_{version}_{c.mp_branch}_C{capacity}"
    mp = Routing(c, f, a, n, capacity, "mp", enhanced=True)
    mp.airport_balance()
    order_file = name + ".ord" if c.mp_branch in {"P1", "P2"} else ""
    mp.priority(c.mp_branch, RESULT / order_file)
    history = []
    best = first = None
    lower = 0.0  # remaining minutes are nonnegative for every aircraft
    cuts = nodes = 0
    filename = ""
    status = "time limit"
    integral = all(float(y.d).is_integer() for y in f.values()) and all(
        float(v.R).is_integer() for v in a.values() if v.high)
    first_slice = early
    use_reserve = early
    with (RESULT / (name + ".log")).open("w") as log:
        while (remaining := deadline - perf_counter()) > 0:
            reserve = min(c.sp_reserve_seconds, remaining / 2) if use_reserve else 0
            budget = remaining - reserve
            if first_slice:
                budget = min(budget, c.mp_first_seconds)
            mp.m.parameters.timelimit = max(.001, budget)
            sol, md = solve(mp, log)
            nodes += md["nodes"]
            if md["bound"] is not None and isfinite(md["bound"]) and md["code"] != 103:
                bound = md["bound"] if best is None else min(best, md["bound"])
                lower = max(lower, bound)
            row = dict(iteration=len(history)+1, mp_status=md["status"], mp_seconds=md["seconds"],
                       mp_code=md["code"], sp_code=None, mp_budget=budget, lower_bound=lower, mp_objective=None if sol is None else sol.objective_value,
                       sp_status="not run", sp_seconds=0., cut="none", cuts=cuts, incumbent=best,
                       elapsed=perf_counter()-start)
            history.append(row)
            if md["code"] == 103:
                status = "proven infeasible" if best is None else "proven optimal"
                if best is not None:
                    row["lower_bound"] = lower = best
                break
            if sol is None:
                if use_reserve and md["code"] == 108 and perf_counter() < deadline:
                    if not first_slice:
                        use_reserve = False
                    first_slice = False
                    continue
                status = md["status"]
                break
            first_slice = False
            fixed = {key: int(sol.get_value(v) > .5) for key, v in mp.x.items()}
            sp = Routing(c, f, a, n, capacity, "sp", fixed=fixed)
            try:
                if perf_counter() >= deadline:
                    break
                sp.m.parameters.timelimit = max(.001, deadline-perf_counter())
                feasible, sd = solve(sp, log)
                nodes += sd["nodes"]
                row.update(sp_code=sd["code"], sp_status=sd["status"], sp_seconds=sd["seconds"])
                if feasible is not None:
                    routes = sp.extract(feasible)
                    value = validate(c, f, a, routes, capacity)
                    if abs(value - sol.objective_value) > 1e-6:
                        raise ValueError("MP and validated route objectives differ")
                    if first is None:
                        first = perf_counter()-start
                    if best is None or value < best:
                        best = value
                        filename = name + ".json"
                        (RESULT / filename).write_text(json.dumps(routes, indent=2))
                    row["incumbent"] = best
                    if best - lower <= 1e-7 or md["code"] == 101:
                        row["lower_bound"] = lower = best
                        status = "proven optimal"
                        break
                    if "abort" in md["status"].lower():
                        status = "MP interrupted with validated incumbent: " + md["status"]
                        break
                    if integral:
                        mp.m.add_constraint(mp.m.objective_expr <= best - 1)
                        row["cut"] = "search strictly better integer objective"
                    else:
                        mp.m.add_constraint(mp.m.sum(1-v if fixed[key] else v
                                                     for key,v in mp.x.items()) >= 1)
                        row["cut"] = "exclude validated vector"
                elif sd["code"] == 103:
                    covered = {j for (_, _, j), val in fixed.items() if val and j in f}
                    terms = [1-v if i in covered else v for i,v in mp.cover.items()]
                    terms.extend(1-z for (k,i),z in mp.events.items() if fixed[k,i,"m"])
                    mp.m.add_constraint(mp.m.sum(terms) >= 1)
                    cuts += 1
                    row.update(cut="coverage + labelled maintenance", cuts=cuts)
                else:
                    status = "SP " + sd["status"]
                    break
            finally:
                sp.m.end()
                row["elapsed"] = perf_counter()-start
    mp.m.end()
    if history:
        write_csv(RESULT / (name+"_iterations.csv"), history)
    return dict(mp_branch=c.mp_branch, sp_branch="Default", order_file=order_file, algorithm=name, status=status, code=history[-1]["mp_code"] if history else "", objective=best, bound=lower,
                gap=None if best is None else abs(best-lower)/max(1e-10,abs(best)),
                first_feasible_seconds=first, validation=best is not None, solution_file=filename,
                iterations=len(history), cuts=cuts, nodes=nodes, total_seconds=perf_counter()-start,
                seconds=sum(r["mp_seconds"]+r["sp_seconds"] for r in history))
