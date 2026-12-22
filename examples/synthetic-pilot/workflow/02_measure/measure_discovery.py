"""Compute Welch two-sample summary statistics on the discovery cohort."""

import csv
import json
import math
import platform
import sys

import workflun as wf


def _betacf(a: float, b: float, x: float) -> float:
    """Continued fraction evaluation for regularized incomplete beta I_x(a, b)."""
    eps = 3.0e-12
    fpmin = 1.0e-30
    qab, qap, qam = a + b, a + 1.0, a - 1.0
    c = 1.0
    d = 1.0 - qab * x / qap
    if abs(d) < fpmin:
        d = fpmin
    d = 1.0 / d
    h = d
    for m in range(1, 200):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1.0 + aa * d
        c = 1.0 + aa / c
        d = 1.0 / (fpmin if abs(d) < fpmin else d)
        c = fpmin if abs(c) < fpmin else c
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1.0 + aa * d
        c = 1.0 + aa / c
        d = 1.0 / (fpmin if abs(d) < fpmin else d)
        c = fpmin if abs(c) < fpmin else c
        delta = d * c
        h *= delta
        if abs(delta - 1.0) < eps:
            break
    return h


def _student_t_two_sided_p(t_abs: float, df: float) -> float:
    """Exact two-sided Student-t p-value via regularized incomplete beta I_x(df/2, 1/2)."""
    if df <= 0.0:
        return 1.0
    if t_abs == 0.0:
        return 1.0
    x = df / (df + t_abs * t_abs)
    a, b = df / 2.0, 0.5
    bt = math.exp(
        math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b)
        + a * math.log(x) + b * math.log(1.0 - x)
    )
    if x < (a + 1.0) / (a + b + 2.0):
        return max(0.0, min(1.0, bt * _betacf(a, b, x) / a))
    return max(0.0, min(1.0, 1.0 - bt * _betacf(b, a, 1.0 - x) / b))


def _mean_var(values: list[float]) -> tuple[float, float]:
    n = len(values)
    mean = sum(values) / n
    var = sum((x - mean) ** 2 for x in values) / (n - 1)
    return mean, var


def main() -> None:
    discovery_path = wf.input("discovery")
    seed = int(wf.param("seed", 42))

    control: list[float] = []
    treated: list[float] = []
    with open(discovery_path, "r", encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle, delimiter="\t"):
            score = float(row["ifn_score"])
            if row["arm"] == "control":
                control.append(score)
            elif row["arm"] == "treated":
                treated.append(score)

    mean_ctrl, var_ctrl = _mean_var(control)
    mean_trt, var_trt = _mean_var(treated)
    mean_diff = mean_trt - mean_ctrl

    se_ctrl = var_ctrl / len(control)
    se_trt = var_trt / len(treated)
    se = math.sqrt(se_ctrl + se_trt)
    t_stat = mean_diff / se
    df = ((se_ctrl + se_trt) ** 2) / (
        (se_ctrl**2) / (len(control) - 1) + (se_trt**2) / (len(treated) - 1)
    )
    p_value = _student_t_two_sided_p(abs(t_stat), df)

    metrics = [
        ("mean_diff", f"{mean_diff:.6f}"),
        ("p_value", f"{p_value:.12g}"),
        ("n_samples", str(len(control) + len(treated))),
        ("n_control", str(len(control))),
        ("n_treated", str(len(treated))),
        ("mean_control", f"{mean_ctrl:.6f}"),
        ("mean_treated", f"{mean_trt:.6f}"),
    ]
    with open(wf.output("summary.tsv"), "w", encoding="utf-8", newline="") as out:
        out.write("metric\tvalue\n")
        for name, val in metrics:
            out.write(f"{name}\t{val}\n")

    snapshot = {
        "python_version": sys.version.split()[0],
        "platform": platform.platform(),
        "seed": seed,
    }
    with open(wf.output("env_snapshot.json"), "w", encoding="utf-8") as out:
        json.dump(snapshot, out, indent=2, sort_keys=True)
        out.write("\n")


if __name__ == "__main__":
    main()
