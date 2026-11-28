from collections import Counter


def validate(c,f,a,routes,capacity):
    def check(test, label):
        if not test:
            raise ValueError(label)
    check(set(routes)==set(a),"fleet")
    all_ids = [i for r in routes.values() for i in r if i!="m"]
    check(Counter(all_ids)==Counter(f.keys()),"coverage")
    events, objective = [],0
    for k,route in routes.items():
        v = a[k]
        ids = [i for i in route if i!="m"]
        check(bool(ids),"idle")
        check(route.count("m")==int(v.high),"maintenance count")
        check(f[ids[0]].dep<1440 and f[ids[0]].dep>=v.t and f[ids[0]].src==v.src,"initial flight")
        check(c.planning_horizon-1440<=f[ids[-1]].dep and f[ids[-1]].arr<=c.planning_horizon,"sink")
        check(route[-1]!="m","missing post-maintenance flight")
        pre, maintained, loc, time = 0,False,v.src,v.t
        for n,i in enumerate(route):
            if i=="m":
                check(loc=="HUB" and (n or time==0),"maintenance start")
                events.append(time)
                maintained=True
                continue
            y=f[i]
            gap=y.dep-time
            minimum = c.maintenance_duration if n and route[n-1]=="m" else c.turnaround_time if n else 0
            check(loc==y.src and gap>=minimum and (not n or gap<=c.max_ground_time),"connection")
            if not maintained:
                pre+=y.d
            loc,time=y.dst,y.arr
        check(pre<=v.R+1e-7,"remaining minutes")
        if v.high:
            objective+=v.R-pre
    check(all(sum(t<=s<t+c.maintenance_duration for t in events)<=capacity for s in events),"capacity")
    return round(objective,8)
