"""Light classifier + unfamiliarity scores on cached embeddings. Known species only; unknown species are never used for fitting."""
import numpy as np

SCORES = ("one_minus_max_prob", "entropy", "energy", "knn5", "prototype", "knn_energy")
OUTCOMES = ("Known species", "Potentially unfamiliar observation", "Ambiguous observation", "Noise or invalid observation")


def unit(e): return e / np.maximum(np.linalg.norm(e, axis=-1, keepdims=True), 1e-9)


def image_features(full, zoom, kind="both"):
    a, b = unit(np.atleast_2d(full)), unit(np.atleast_2d(zoom)); return a if kind == "full" else b if kind == "zoom" else unit(np.hstack([a, b]))


def audio_features(mean, mx, kind="mean"):
    a, b = unit(np.atleast_2d(mean)), unit(np.atleast_2d(mx)); return a if kind == "mean" else b if kind == "max" else unit(np.hstack([a, b]))


def fit(X, y, n_classes, C, seed=0, algo="logistic"):
    """Returns weights as plain arrays. y must cover every class."""
    from sklearn.linear_model import LogisticRegression
    from sklearn.svm import LinearSVC
    m = LinearSVC(C=C, class_weight="balanced", random_state=seed).fit(X, y) if algo == "svm" else LogisticRegression(C=C, class_weight="balanced", max_iter=3000, random_state=seed).fit(X, y)
    W = np.full((n_classes, X.shape[1]), 0.0); b = np.full(n_classes, -50.0); W[m.classes_] = m.coef_; b[m.classes_] = m.intercept_
    pr = np.zeros((n_classes, X.shape[1])); [pr.__setitem__(k, unit(X[y == k].mean(0))) for k in np.unique(y)]
    return dict(W=W, b=b, prototypes=pr, Xtr=X.astype("float32"), ytr=y)


def logits(m, X): return X @ m["W"].T + m["b"]


def softmax(z): z = z - z.max(1, keepdims=True); e = np.exp(z); return e / e.sum(1, keepdims=True)


def raw_scores(m, X, T=1.0):
    z = logits(m, X); p = softmax(z / T); zm = z.max(1); D = 1 - X @ m["Xtr"].T; k = min(5, D.shape[1])
    return p, dict(one_minus_max_prob=1 - p.max(1), entropy=-(p * np.log(np.clip(p, 1e-12, 1))).sum(1) / np.log(p.shape[1]), energy=-(zm + np.log(np.exp(z - zm[:, None]).sum(1))), knn5=np.sort(D, 1)[:, :k].mean(1), prototype=1 - (X @ m["prototypes"].T).max(1))


def combine(s, ref):
    """knn_energy = mean of two z-scores; ref holds mean and sd from out-of-fold KNOWN training files."""
    return dict(s, knn_energy=sum((s[k] - ref[k][0]) / ref[k][1] for k in ("knn5", "energy")) / 2)


def outcome(status, quality_flags, p, score, thr, margin=.10):
    """Order matters: unusable or poor input is reported as such and never as unfamiliar."""
    if status != "ok": return OUTCOMES[3], "the file could not be read"
    if quality_flags: return OUTCOMES[3], "poor quality: " + ", ".join(quality_flags)
    if not (np.isfinite(score) and np.isfinite(p).all()): return OUTCOMES[3], "no valid score could be computed"
    if score > thr["unfamiliar"]: return OUTCOMES[1], "unlike the training files for the 20 known species"
    t = np.sort(p)[::-1]
    if score > thr["ambiguous"]: return OUTCOMES[2], "less similar to the known species than most known files"
    if t[0] - t[1] < margin: return OUTCOMES[2], "the top two species are close"
    return OUTCOMES[0], "within the usual range of known files"
