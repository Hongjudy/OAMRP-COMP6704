import random,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'shared'))
from validate import validate
from types import SimpleNamespace as NS
def make(size,kcount,count,high,rep):
    seed=kcount*100+rep
    rng=random.Random(seed)
    slots=[(k,d) for k in range(kcount) for d in range(7)]
    rng.shuffle(slots)
    base,extra=divmod(count//2,len(slots))
    rounds={s:base+int(i<extra) for i,s in enumerate(slots)}
    hub='HUB'
    spokes=[f'S{i:02d}' for i in range(1,1+{2:3,3:5,8:16,20:32}[kcount])]
    fs,ac,routes,events={},{},{},[]
    horder=list(range(kcount))
    rng.shuffle(horder)
    horder=horder[:high]
    for k in range(kcount):
        tail=f'K{k+1:02d}'
        idx=horder.index(k) if k in horder else None
        late=idx%2 if idx is not None else rng.randrange(2)
        route=[]
        for day in range(7):
            legs=[]
            for _ in range(rounds[k,day]):
                s=rng.choice(spokes)
                legs.extend([(hub,s),(s,hub)])
            if count%2 and k==kcount-1 and day==6:
                legs.append((hub,rng.choice(spokes)))
            durations=[rng.randint(32,49) for _ in legs]
            end=day*1440+(1340 if late else 700)+rng.randint(-12,12)
            t=end-sum(durations)-35*(len(legs)-1)
            for leg,((src,dst),dt) in enumerate(zip(legs,durations)):
                i=f'F{len(fs)+1:04d}'
                fs[i]=NS(src=src,dst=dst,dep=t,arr=t+dt,d=dt)
                route.append(i)
                t+=dt+35
            if idx is not None and day==idx//2:
                route.append('m')
                events.append([tail,end,end+480])
        R=sum(fs[i].d for i in route[:route.index('m')])+rng.randint(10,75) if idx is not None else 10080
        available=0 if size in ('Large','XL') else max(0,fs[route[0]].dep-90)
        ac[tail]=NS(src=hub,t=available,R=R,high=idx is not None)
        routes[tail]=route
    c=NS(planning_horizon=10080,turnaround_time=35,maintenance_duration=480,max_ground_time=1440)
    z=validate(c,fs,ac,routes,1)
    name=f'{size}_{rep:02d}'
    return name,{'Overview':[['case_id','seed','days','flights','aircraft','H','NH','C1_witness_obj_min'],[name,seed,7,len(fs),kcount,high,kcount-high,z]],
        'Flights':[['flight_id','departure_airport','arrival_airport','departure_min','arrival_min','duration_min','day']]+[[i,x.src,x.dst,x.dep,x.arr,x.d,x.dep//1440+1] for i,x in sorted(fs.items(),key=lambda z:z[1].dep)],
        'Aircraft':[['aircraft_id','initial_airport','available_min','remaining_min','class']]+[[k,v.src,v.t,v.R,'H' if v.high else 'NH'] for k,v in ac.items()],
        'Airports':[['airport_id','is_hub','maintenance_base']]+[[s,int(s==hub),int(s==hub)] for s in [hub]+spokes],
        'Witness':[['aircraft_id','sequence','flight_or_m']]+[[k,j,i] for k,r in routes.items() for j,i in enumerate(r,1)],
        'Maintenance':[['aircraft_id','start_min','end_min']]+events}

def density_series(size, tails, count, high):
    """Change only spoke assignments. Preserve times, fleet and all witness routes."""
    from bisect import bisect_left, bisect_right
    from collections import defaultdict
    from copy import deepcopy
    _, base = make(size, tails, count, high, 1)
    flights = sorted(base['Flights'][1:], key=lambda row: row[0])
    trips = []
    for row in flights:
        if row[1] == 'HUB':
            trips.append([row])
        else:
            trips[-1].append(row)
    spokes = [row[0] for row in base['Airports'][2:]]
    rng = random.Random(813 + tails)
    assignments = [i % len(spokes) for i in range(len(trips))]
    rng.shuffle(assignments)
    def score():
        departures = defaultdict(list)
        for trip, spoke in zip(trips, assignments):
            departures['HUB'].append(trip[0][3])
            if len(trip)==2:
                departures[spoke].append(trip[1][3])
        for times in departures.values():
            times.sort()
        total=0
        for trip, spoke in zip(trips, assignments):
            for leg, row in enumerate(trip):
                times=departures[spoke if leg==0 else 'HUB']
                total+=bisect_right(times,row[4]+1440)-bisect_left(times,row[4]+35)
        return total
    if size in ('Large','XL'):
        # Spread trips at similar times over different spokes, then minimise
        # connections using timetable information only.
        for rank,idx in enumerate(sorted(range(len(trips)),key=lambda i:trips[i][0][3])):
            assignments[idx]=rank % len(spokes)
    if size=='Small':
        # At just 14 round trips, a balanced assignment can still have many connections.
        # Minimise structure alone over reproducible balanced permutations.
        samples=[]
        for _ in range(128):
            rng.shuffle(assignments)
            samples.append((score(),assignments.copy()))
        assignments=min(samples,key=lambda item:item[0])[1]
    candidates=[(score(),assignments.copy())]
    # Keep each airport in service; concentrate a growing share of trips on S01.
    keep={assignments.index(j) for j in range(len(spokes))}
    order=[i for i,j in enumerate(assignments) if j and i not in keep]
    rng.shuffle(order)
    for i in order:
        assignments[i]=0
        candidates.append((score(),assignments.copy()))
    low=candidates[0]
    # Two steps spanning 75% of the attainable increase, without solver-time screening.
    span = .18 if size in ("Large","XL") else .75
    target=low[0]+span*(max(v for v,_ in candidates)-low[0])
    high_case=min(candidates,key=lambda x:abs(x[0]-target))
    mid=min(candidates,key=lambda x:abs(x[0]-(low[0]+high_case[0])/2))
    assert low[0]<mid[0]<high_case[0]
    for rep,(arcs,layout) in enumerate((low,mid,high_case),1):
        tables=deepcopy(base)
        name=f'{size}_{rep:02d}'
        tables['Overview'][1][0]=name
        tables['Overview'][0].append('ordinary_arcs')
        tables['Overview'][1].append(arcs)
        by_id={r[0]:r for r in tables['Flights'][1:]}
        for trip,spoke in zip(trips,layout):
            by_id[trip[0][0]][2]=spokes[spoke]
            if len(trip)==2:
                by_id[trip[1][0]][1]=spokes[spoke]
        yield name,tables

if __name__=='__main__':
    cases={}
    for design in [('Small',2,64,1),('Medium',3,156,2),('Large',8,354,3),('XL',20,667,8)]:
        cases.update(density_series(*design))
    (ROOT/'design'/'cases.json').write_text(json.dumps(cases))
