import numpy as np


def detect(metric, observed, history, method="hybrid", pct=30):
    values = np.array(history[-30:], dtype=float)
    if len(values) < 5 or observed is None:
        return None
    expected = float(values.mean())
    delta = abs(observed - expected)
    std = float(values.std())
    a, b = np.quantile(values, [0.25, 0.75])
    z = delta / std if std else 0
    outside = observed < a - 1.5 * (b - a) or observed > b + 1.5 * (b - a)
    changed = delta > abs(expected) * pct / 100
    flags = {"zscore": z > 3 if std else delta > 0, "iqr": outside, "percent": changed}
    if method == "forest":
        from sklearn.ensemble import IsolationForest

        model = IsolationForest(random_state=42).fit(values[:, None])
        flags[method] = model.predict([[observed]])[0] == -1
    if not flags.get(method, changed and (outside or flags["zscore"])):
        return None
    return dict(
        metric=metric,
        observed=observed,
        expected=expected,
        baseline=values.tolist(),
        threshold=pct
        if method in ("percent", "hybrid")
        else 3
        if method == "zscore"
        else 1.5
        if method == "iqr"
        else 0,
        score=float(z if std else delta),
        method=method,
        explanation=f"{observed:.2f} vs prior {len(values)} mean {expected:.2f}, std {std:.2f}. Absolute deviation used at zero variance.",
    )
