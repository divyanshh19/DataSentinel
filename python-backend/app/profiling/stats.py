import numpy as np
import pandas as pd


def profile(sample):
    result = {}
    for field, series in pd.DataFrame(sample).items():
        series = series.replace("", None)
        valid = series.dropna()
        nums = pd.to_numeric(valid, errors="coerce")
        numeric = len(valid) > 0 and np.isfinite(nums).all()
        stats = dict(
            type="number" if numeric else "text",
            nullable=bool(series.isna().any()),
            missing=int(series.isna().sum()),
            null_pct=round(float(series.isna().mean() * 100), 2),
            unique=int(valid.nunique()),
        )
        if numeric:
            q1, q3 = nums.quantile([0.25, 0.75])
            width = 1.5 * (q3 - q1)
            counts, edges = np.histogram(nums, bins=8)
            stats.update(
                min=float(nums.min()),
                max=float(nums.max()),
                mean=float(nums.mean()),
                median=float(nums.median()),
                std=float(nums.std(ddof=0)),
                distribution=counts.tolist(),
                edges=edges.tolist(),
                outliers=int(((nums < q1 - width) | (nums > q3 + width)).sum()),
            )
        else:
            stats.update(top=valid.value_counts().head(5).to_dict())
        result[field] = stats
    return result


def drift(previous, current):
    if not previous:
        return []
    before = set(previous)
    after = set(current)
    changes = []
    for name in sorted(before - after):
        changes.append(dict(field=name, change="Removed", severity="HIGH"))
    for name in sorted(after - before):
        change = "Possible rename" if before - after else "Added"
        changes.append(dict(field=name, change=change, severity="MEDIUM"))
    for name in sorted(after & before):
        for prop in ("type", "nullable"):
            if current[name][prop] != previous[name][prop]:
                changes.append(
                    dict(
                        field=name,
                        change=prop + " changed",
                        severity="HIGH" if prop == "type" else "MEDIUM",
                    )
                )
    return changes
