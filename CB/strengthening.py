from collections import defaultdict


def initial_groups(f, a, n):
    for airport in sorted({v.src for v in a.values() if v.high}):
        flights = [i for i in f if f[i].src == airport and not n.P[i] and not n.MB_i[i]]
        rhs = len(flights) - sum(v.src == airport and not v.high for v in a.values())
        if rhs > 0:
            yield flights, [k for k, v in a.items() if v.src == airport and v.high], rhs


def concurrent_groups(c, f, fleet_size):
    # Half-open occupation intervals. At HUB an immediate check can
    # replace turnaround, so use the shorter legal connection there.
    departures = defaultdict(list)
    for i, flight in f.items():
        departures[flight.dep].append(i)
    active = {}
    for t, batch in sorted(departures.items()):
        active = {i: end for i, end in active.items() if end > t}
        for i in batch:
            turn = c.turnaround_time
            if f[i].dst == "HUB":
                turn = min(turn, c.maintenance_duration)
            active[i] = f[i].arr + turn
        if len(active) > fleet_size:
            raise ValueError("Concurrent flights exceed the fleet size")
        if len(active) == fleet_size:
            yield t, tuple(active)


def strengthen(mp):
    c, f, a, n = mp.c, mp.f, mp.a, mp.n
    m = mp.m
    count3 = count5 = groups = 0
    for flights, tails, rhs in initial_groups(f, a, n):
        direct = [mp.x[k, "o", i] for k in tails for i in flights if (k, "o", i) in mp.x]
        maintenance = [mp.events[k, "o"] for k in tails if (k, "o") in mp.events]
        m.add_constraint(m.sum(direct + maintenance) >= rhs)
        count3 += 1
    for t, flights in concurrent_groups(c, f, len(a)):
        groups += 1
        for k, tail in a.items():
            if not tail.high:
                continue
            # Exactly one event is selected. Its late-release indicator
            # equals the sum below, eliminating y,z and the big-M constant.
            late = [z for (owner, i), z in mp.events.items() if owner == k
                    and (tail.t if i == "o" else f[i].arr) + c.maintenance_duration > t]
            if late:
                m.add_constraint(m.sum(mp.pre[k, i] for i in flights) >= m.sum(late))
                count5 += 1
    return dict(vi3_rows=count3, vi5_groups=groups, vi5_rows=count5)
