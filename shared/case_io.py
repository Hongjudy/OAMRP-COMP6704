import csv
from collections import defaultdict
from types import SimpleNamespace as NS
from openpyxl import load_workbook


def write_csv(path,rows):
    with path.open('w',encoding='utf-8-sig',newline='') as out:
        writer=csv.DictWriter(out,fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)


def load(path):
    w=load_workbook(path,read_only=True,data_only=True)
    try:
        def body(name):
            return list(w[name].values)[1:]
        flights={i:NS(src=s,dst=t,dep=d,arr=e,d=v) for i,s,t,d,e,v,_ in body('Flights')}
        fleet={k:NS(src=s,t=t,R=r,high=h=='H') for k,s,t,r,h in body('Aircraft')}
        routes=defaultdict(list)
        for k,seq,i in body('Witness'):
            routes[k].append((seq,i))
        return flights,fleet,{k:[i for seq,i in sorted(r)] for k,r in routes.items()}
    finally:
        w.close()


def network(c,f,a):
    s={i:[] for i in f}
    p={i:[] for i in f}
    ma={i:[] for i in f}
    mb={i:[] for i in f}
    departures=defaultdict(list)
    for j,y in f.items():
        departures[y.src].append((j,y.dep))
    for i,x in f.items():
        for j,time in departures[x.dst]:
            gap=time-x.arr
            if c.turnaround_time<=gap<=c.max_ground_time:
                s[i].append(j)
                p[j].append(i)
            if x.dst=='HUB' and c.maintenance_duration<=gap<=c.max_ground_time:
                ma[i].append(j)
                mb[j].append(i)
    b={k:[j for j,y in f.items() if y.src==v.src and v.t<=y.dep<1440] for k,v in a.items()}
    initial={k:[j for j in b[k] if v.src=='HUB' and v.t==0 and f[j].dep>=c.maintenance_duration] for k,v in a.items()}
    return NS(S=s,P=p,MA_i=ma,MB_i=mb,MA=[i for i in f if ma[i]],MB=[i for i in f if mb[i]],
              B=b,initial=initial,end=[i for i,y in f.items() if y.dep>=c.planning_horizon-1440])
