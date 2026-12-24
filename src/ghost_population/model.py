"""Ghost Population mission, Phases 4 and 5: presence, loss and gain over four waves, with detectors that miss species and also report absent ones.

z = true presence of one species at one site in one wave (0 or 1), constant within the wave.
  z in W0        ~ logit(first)  from habitat, species, region
  z lost, gained ~ logit(loss), logit(gain) between waves, from habitat, its change, species, region, wave
  detection y    ~ logit(p11) if present, logit(p10) if absent, from detector time, firmware, conditions, species
CAL sites have labels, so every part is a shrunken logistic regression and has one best solution. For a site without labels,
the forward-backward method combines all visits in all waves into the probability of presence. No label is used for that.
This file only defines the model. It opens no files."""
from __future__ import annotations
import numpy as np
import pandas as pd
from scipy.optimize import minimize
from scipy.special import expit, logsumexp

WAVES = ["W0", "W1", "W2", "W3"]
HAB = ["canopy_fraction_filled", "fragmentation_filled", "disturbance_index_filled", "water_availability_filled"]
SITE = ["elevation_m", "initial_isolation"]
SD, SD_GROUP = 1.5, 1.0   # shrinkage: standard deviation of ordinary effects, and of species, region and wave effects
PARTS = ("first", "loss", "gain", "p11", "p10")


# ---------- tables
def cells(d):
    """One row per site, species and wave, sorted, with its habitat."""
    c = d.drop_duplicates(["site_id", "species_id", "wave"])[["site_id", "species_id", "wave", "region", "guild", "audit_cost", "conservation_weight", *SITE, *HAB]].sort_values(["site_id", "species_id", "wave"]).reset_index(drop=True)
    if len(c) != c.site_id.nunique() * c.species_id.nunique() * 4: raise ValueError("every site and species needs all four waves")
    return c


def dummies(s, levels): return np.stack([(s == v).to_numpy(float) for v in levels], 1)


class Design:
    """Turns tables into numbers. Means and spreads come from the fitting sites only."""
    def __init__(self, c, v):
        self.species, self.region = sorted(c.species_id.unique()), sorted(c.region.unique()); H = c[HAB + SITE]; self.m, self.s = H.mean().to_numpy(), H.std().to_numpy()
        self.vm, self.vs = v[["active_fraction_filled", "suitability"]].mean().to_numpy(), v[["active_fraction_filled", "suitability"]].std().to_numpy()

    def habitat(self, c): return (c[HAB + SITE].to_numpy(float) - self.m) / self.s
    def state(self, c):
        """(first wave inputs, transition inputs for W1 to W3), in cell order."""
        X = self.habitat(c); g = np.hstack([dummies(c.species_id, self.species), dummies(c.region, self.region)]); X3 = X.reshape(-1, 4, X.shape[1]); g3 = g.reshape(-1, 4, g.shape[1]); one = lambda n: np.ones((n, 1)); n = len(X3)
        first = np.hstack([one(n), X3[:, 0], g3[:, 0]]); after = X3[:, 1:]; change = (X3[:, 1:] - X3[:, :-1])[:, :, :len(HAB)]; w = np.broadcast_to(np.eye(3), (n, 3, 3)); T = np.concatenate([np.ones((n, 3, 1)), after, change, g3[:, 1:], w], 2)
        return first, T
    def visits(self, v):
        """(inputs when present, inputs when absent)."""
        a = v.modality.eq("audio").to_numpy(float); f = v.firmware.eq("F2").to_numpy(float); q = (v[["active_fraction_filled", "suitability"]].to_numpy(float) - self.vm) / self.vs; noise, block, rain = (v[k + "_index_filled"].to_numpy(float) - .5 for k in ("noise", "obstruction", "rain")); t = dummies(v.time_of_day, ["dawn", "day", "night"]); night = v.guild.eq("nocturnal_mammal").to_numpy(float)
        base = np.column_stack([np.ones(len(v)), a, f, f * a, q[:, 0], q[:, 0] * a, noise * a, noise * (1 - a), block * a, block * (1 - a), rain, rain * a, t]); sp = dummies(v.species_id, self.species)
        return np.hstack([base, q[:, [1]], q[:, [1]] * a[:, None], t * night[:, None], sp]), np.hstack([base, sp])
    def sizes(self):
        """How many of the last columns are group effects."""
        k = len(self.species); return dict(first=k + len(self.region), loss=k + len(self.region) + 3, gain=k + len(self.region) + 3, p11=k, p10=k)


def logistic(X, y, w=None, group=0):
    """Weighted logistic regression with normal shrinkage; the first column is the unshrunken constant."""
    w = np.ones(len(y)) if w is None else w; r = np.full(X.shape[1], 1 / SD ** 2); r[X.shape[1] - group:] = 1 / SD_GROUP ** 2; r[0] = 1e-6; s = 2 * y - 1
    def f(b): m = s * (X @ b); p = expit(-m); return (w * np.logaddexp(0, -m)).sum() + .5 * (r * b * b).sum(), -(X.T @ (w * s * p)) + r * b
    o = minimize(f, np.zeros(X.shape[1]), jac=True, method="L-BFGS-B", options=dict(maxiter=2000, ftol=1e-11, gtol=1e-6)); return o.x


# ---------- detector score, used by method D only
def score_features(v):
    s = v.model_score.to_numpy(float); ok = np.isfinite(s); x = np.zeros(len(v)); x[ok] = np.log(np.clip(s[ok], .005, .995) / (1 - np.clip(s[ok], .005, .995))); return x, ok
def score_groups(v): return (v.modality.eq("audio").to_numpy(int) * 4 + v.firmware.eq("F2").to_numpy(int) * 2 + v.reported_detection.to_numpy(int))


class Occupancy:
    def __init__(self, false_detections=True, score=False): self.false, self.score = false_detections, score

    def fit(self, v, z, weight=None):
        """v: usable visits joined with cell facts. z: labels per cell, shaped (site and species, 4). weight: per row of z, for resampling."""
        c = cells(v); self.D = D = Design(c, v); n = len(z); W = np.ones(n) if weight is None else weight; F, T = D.state(c); g = D.sizes(); B = {}; B["first"] = logistic(F, z[:, 0].astype(float), W, g["first"])
        prev, now = z[:, :-1].ravel().astype(bool), z[:, 1:].ravel(); X = T.reshape(-1, T.shape[2]); w3 = np.repeat(W, 3); B["loss"] = logistic(X[prev], 1.0 - now[prev], w3[prev], g["loss"]); B["gain"] = logistic(X[~prev], now[~prev].astype(float), w3[~prev], g["gain"])
        i, t = index(c, v); zz = z[i, t].astype(bool); X1, X0 = D.visits(v); y = v.reported_detection.to_numpy(float); B["p11"] = logistic(X1[zz], y[zz], W[i][zz], g["p11"]); B["p10"] = logistic(X0[~zz], y[~zz], W[i][~zz], g["p10"]); self.B = B
        if self.score:
            x, ok = score_features(v); q = score_groups(v); self.S = np.zeros((8, 2, 2)); self.S[..., 1] = 1.0
            for k in range(8):
                for s in (0, 1):
                    m = ok & (q == k) & (zz == s); u = W[i][m]
                    if u.sum() > 20: a = np.average(x[m], weights=u); self.S[k, s] = a, max(np.sqrt(np.average((x[m] - a) ** 2, weights=u)), .1)
        return self

    def terms(self, v):
        """(cells, log start, log moves, log evidence) for the sites in v."""
        c = cells(v); F, T = self.D.state(c); a = expit(F @ self.B["first"]); l, g = expit(T @ self.B["loss"]), expit(T @ self.B["gain"]); n = len(F); i, t = index(c, v); X1, X0 = self.D.visits(v); y = v.reported_detection.to_numpy(float); p1 = np.clip(expit(X1 @ self.B["p11"]), 1e-6, 1 - 1e-6); p0 = np.clip(expit(X0 @ self.B["p10"]), 1e-6, 1 - 1e-6) if self.false else np.full(len(v), 1e-9)
        L = np.stack([y * np.log(p) + (1 - y) * np.log1p(-p) for p in (p0, p1)], 1)
        if self.score:
            x, ok = score_features(v); S = self.S[score_groups(v)]; L = L + ok[:, None] * (-.5 * ((x[:, None] - S[..., 0]) / S[..., 1]) ** 2 - np.log(S[..., 1]))
        E = np.zeros((n, 4, 2)); np.add.at(E, (i, t), L); lg = lambda q: np.log(np.clip(q, 1e-12, 1)); A = np.stack([lg(1 - a), lg(a)], 1); M = np.stack([np.stack([lg(1 - g), lg(g)], -1), np.stack([lg(l), lg(1 - l)], -1)], 2)
        return c, A, M, E   # M[row, step, from, to]

    def paths(self, v, evidence=True):
        """(cells, probability of each of the 16 histories). Exact: four waves have only 16 possible histories."""
        c, A, M, E = self.terms(v); E = E if evidence else np.zeros_like(E); H = histories(); q = A[:, H[:, 0]] + sum(E[:, t][:, H[:, t]] for t in range(4)) + sum(M[:, t][:, H[:, t], H[:, t + 1]] for t in range(3)); return c, np.exp(q - logsumexp(q, 1, keepdims=True))

    def rates(self, v):
        """Detection when present and when absent, for each visit."""
        X1, X0 = self.D.visits(v); return expit(X1 @ self.B["p11"]), expit(X0 @ self.B["p10"])


def index(c, v):
    """Row and wave of each visit in the cell table."""
    k = c.iloc[::4]; m = pd.Series(range(len(k)), index=pd.MultiIndex.from_frame(k[["site_id", "species_id"]])); return m.reindex(pd.MultiIndex.from_frame(v[["site_id", "species_id"]])).to_numpy(int), v.wave.str[1].astype(int).to_numpy()
def histories(): return np.array([[h >> 3 & 1, h >> 2 & 1, h >> 1 & 1, h & 1] for h in range(16)])
def presence(P): return P @ histories()
def lost(P, a=0, b=3): H = histories(); return P[:, (H[:, a] == 1) & (H[:, b] == 0)].sum(1)
def gained(P, a=0, b=3): H = histories(); return P[:, (H[:, a] == 0) & (H[:, b] == 1)].sum(1)
def usable(d): return d[d.usable.astype(bool)].reset_index(drop=True)
def label_matrix(c, L): return L.set_index(["site_id", "species_id", "wave"]).occupied.reindex(pd.MultiIndex.from_frame(c[["site_id", "species_id", "wave"]])).to_numpy(int).reshape(-1, 4)
def raw_detected(c, v): i, t = index(c, v); y = np.zeros((len(c) // 4, 4)); np.maximum.at(y, (i, t), v.reported_detection.to_numpy(float)); return y
