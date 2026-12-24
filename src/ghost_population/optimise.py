"""Phase 8: chooses field-verification sites. At most 30 units, at least two sites in every region, exact search. Opens no files."""
import numpy as np
BUDGET, PER_REGION = 30, 2


class Infeasible(ValueError): pass


def choose(value, cost, region, budget=BUDGET, least=PER_REGION):
    """Positions of the best sites. Exact dynamic programme over (units spent, sites taken per region up to the minimum). Costs are whole units."""
    value, cost, region = np.asarray(value, float), np.asarray(cost), np.asarray(region)
    if not (np.isfinite(value).all() and (value >= 0).all()): raise ValueError("values must be finite and not negative")
    if (cost != np.round(cost)).any() or (cost <= 0).any(): raise ValueError("costs must be whole positive units")
    cost = cost.astype(int); names = sorted(set(region)); need = {r: np.sort(cost[region == r])[:least] for r in names}
    if any(len(x) < least for x in need.values()): raise Infeasible(f"a region has fewer than {least} sites")
    if sum(x.sum() for x in need.values()) > budget: raise Infeasible(f"even the cheapest {least} sites per region cost {sum(x.sum() for x in need.values())} units, above the budget of {budget}")
    best = {0: (0.0, ())}   # units spent -> (value, sites), after finishing some regions
    for r in names:
        T = {(0, 0): (0.0, ())}
        for i in np.flatnonzero(region == r):
            for (b, n), (v, s) in list(T.items()):
                k = (b + cost[i], min(n + 1, least))
                if k[0] <= budget and v + value[i] > T.get(k, (-1.0,))[0]: T[k] = (v + value[i], s + (int(i),))
        done = {b: x for (b, n), x in T.items() if n == least}; new = {}
        for b, (v, s) in best.items():
            for b2, (v2, s2) in done.items():
                if b + b2 <= budget and v + v2 > new.get(b + b2, (-1.0,))[0]: new[b + b2] = (v + v2, s + s2)
        best = new
    b = max(best, key=lambda x: (best[x][0], -x)); return sorted(best[b][1])
