from collections import defaultdict
from docplex.mp.model import Model


class Routing:
    """Arc-flow model. In the SP every pre-maintenance arc is a numeric constant."""
    def __init__(self,c,f,a,n,cap,mode="full",fixed=None,enhanced=False):
        m=self.m=Model(mode)
        self.c,self.f,self.a,self.n=c,f,a,n
        m.parameters.threads=c.threads
        m.parameters.randomseed=c.seed
        m.parameters.timelimit=c.solver_limit
        m.parameters.mip.tolerances.mipgap=c.gap
        m.parameters.mip.tolerances.absmipgap=0
        m.parameters.mip.tolerances.integrality=c.integrality_tolerance
        m.parameters.mip.display=c.log_level
        self.x,self.u={},{}
        self.pre,self.events={},{}
        incoming_arcs=defaultdict(list)
        outgoing_arcs=defaultdict(list)
        def arcs(store,k,edges):
            for i,j in edges:
                key=k,i,j
                store[key]=fixed[key] if store is self.x and fixed is not None else m.binary_var(
                    name="_".join(("x" if store is self.x else "u",*key)))
                incoming_arcs[id(store),k,j].append(store[key])
                outgoing_arcs[id(store),k,i].append(store[key])
        regular=[(i,j) for i in f for j in n.S[i]]
        def flow(store,k,i,incoming):
            return m.sum((incoming_arcs if incoming else outgoing_arcs)[id(store),k,i])
        for k,v in a.items():
            if v.high:
                arcs(self.x,k,[("o",j) for j in n.B[k]]+regular+[(i,"m") for i in n.MA]+
                     ([("o","m")] if n.initial[k] else []))
                for i in f:
                    self.pre[k,i]=flow(self.x,k,i,True)
                if fixed is None:
                    m.add_constraint(flow(self.x,k,"o",False)==1)
                    m.add_constraint(flow(self.x,k,"m",True)==1)
                    for i in f:
                        m.add_constraint(self.pre[k,i]==flow(self.x,k,i,False))
                    m.add_constraint(m.sum(f[i].d*self.pre[k,i] for i in f)<=v.R)
                for (tail,i,j),z in self.x.items():
                    if tail==k and j=="m":
                        self.events[k,i]=z
        self.cover={i:m.sum(self.pre.get((k,i),0) for k in a) for i in f}
        if fixed is None:
            start=lambda i: 0 if i=="o" else f[i].arr
            for t in sorted({start(i) for k,i in self.events}):
                m.add_constraint(m.sum(z for (k,i),z in self.events.items()
                                       if start(i)<=t<start(i)+c.maintenance_duration)<=cap)
            m.minimize(sum(v.R for v in a.values() if v.high)-m.sum(f[i].d*self.cover[i] for i in f))
        if mode=="mp":
            for i in f:
                m.add_constraint(self.cover[i]<=1)
            if enhanced:
                self.inequalities()
            return
        assigned={}
        for k,v in a.items():
            origin="m" if v.high else "o"
            first=sorted(set(n.MB+n.initial[k])) if v.high else n.B[k]
            arcs(self.u,k,[(origin,j) for j in first]+regular+[(i,"t") for i in n.end])
            m.add_constraint(flow(self.u,k,origin,False)==1)
            m.add_constraint(flow(self.u,k,"t",True)==1)
            if v.high:
                for (tail,i),z in self.events.items():
                    if tail==k:
                        choices=n.initial[k] if i=="o" else n.MA_i[i]
                        m.add_constraint(m.sum(self.u[k,"m",j] for j in choices)>=z)
            for i in f:
                incoming=flow(self.u,k,i,True)
                m.add_constraint(incoming==flow(self.u,k,i,False))
                assigned[k,i]=m.binary_var(name=f"a_{k}_{i}")
                m.add_constraint(assigned[k,i]==incoming+self.pre.get((k,i),0))
            m.add_constraint(m.sum(assigned[k,i] for i in f)>=1)
        for i in f:
            m.add_constraint(m.sum(assigned[k,i] for k in a)==1)

    def inequalities(self):
        m,n=self.m,self.n
        for i in self.f:
            # An uncovered flight needs a residual predecessor or a valid source.
            initial_nh=any(not v.high and i in n.B[k] for k,v in self.a.items())
            if not initial_nh:
                available=m.sum(1-self.cover[j] for j in n.P[i])
                released=m.sum(z for (k,j),z in self.events.items()
                               if i in (n.initial[k] if j=="o" else n.MA_i[j]))
                m.add_constraint(available+released>=1-self.cover[i])
            if i not in n.end:
                m.add_constraint(m.sum(1-self.cover[j] for j in n.S[i])>=1-self.cover[i])

    def airport_balance(self):
        """VI-4 (Eq. 32): inventory of aircraft that can cover residual flights."""
        from bisect import bisect_left
        departures = defaultdict(lambda: defaultdict(list))
        for i, flight in self.f.items():
            departures[flight.src][flight.dep].append(i)
        times = {airport: sorted(batches) for airport, batches in departures.items()}
        supply = defaultdict(list)

        def release(airport, ready, amount):
            epochs = times.get(airport, [])
            pos = bisect_left(epochs, ready)
            if pos < len(epochs):
                supply[airport, epochs[pos]].append(amount)

        for aircraft in self.a.values():
            if not aircraft.high:
                release(aircraft.src, aircraft.t, 1)
        for i, flight in self.f.items():
            release(flight.dst, flight.arr + self.c.turnaround_time, 1 - self.cover[i])
        for (k, i), selected in self.events.items():
            start = 0 if i == "o" else self.f[i].arr
            release("HUB", start + self.c.maintenance_duration, selected)

        for airport, epochs in times.items():
            previous = 0
            for t in epochs:
                # This nonnegative state enforces the cumulative inequality
                # without expanding every earlier flight into every later row.
                balance = self.m.continuous_var(lb=0, name=f"vi4_{airport}_{t}")
                demand = self.m.sum(1 - self.cover[i] for i in departures[airport][t])
                self.m.add_constraint(balance == previous + self.m.sum(supply[airport,t]) - demand)
                previous = balance

    def priority(self,scheme,path):
        if scheme=="Default":
            return
        cp=self.m.get_cplex()
        levels=sorted({v.R for v in self.a.values() if v.high},reverse=True)
        order=[]
        for (k,i,j),z in self.x.items():
            level=len(levels)+2 if j=="m" else levels.index(self.a[k].R)+1 if scheme=="P2" else 0
            if level:
                order.append((z.index,level,cp.order.branch_direction.default))
        cp.order.set(order)
        assert sorted(cp.order.get())==sorted(order)
        cp.order.write(str(path))

    def extract(self,sol):
        def selected(v):
            return v if isinstance(v,int) else sol.get_value(v)
        result={}
        for k,v in self.a.items():
            path=[]
            p="o"
            phase=self.x if v.high else self.u
            while p!="t":
                q,=[j for (tail,i,j),z in phase.items() if tail==k and i==p and selected(z)>.5]
                if q!="t":
                    path.append(q)
                if q=="m":
                    phase=self.u
                p=q
            result[k]=path
        return result
