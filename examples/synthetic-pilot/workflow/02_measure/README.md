---
class: analysis
written-by: agent
serves: [P01]
purpose: Compute Welch two-sample summary statistics on discovery donors and capture host environment metadata.
status: active
---
# 02_measure

## Purpose
Measures the treatment-versus-control interferon score difference strictly on the exploratory `discovery.tsv` split and records reproducible host runtime metadata.

## Inputs
| Name | What it holds |
| --- | --- |
| discovery | Exploratory donor split produced by `01_split` (never reads held-out `validation.tsv`). |

## Parameters
| Name | What changing it does |
| --- | --- |
| seed | Seed recorded into `env_snapshot.json` for 4-tuple reproducibility tracking. |

## Outputs
| File | Content |
| --- | --- |
| summary.tsv | Two-column `metric\tvalue` table (`mean_diff`, `p_value`, `n_samples`, `n_treated`, `n_control`, `mean_control`, `mean_treated`) citable via `workflun provenance value`. |
| env_snapshot.json | Deterministic host runtime snapshot (`python_version`, `platform`, `seed`). |

## Method
Computes group means, sample variances, Welch's t-statistic, and exact two-sided Student-t p-value via numerical integration of the Student-t density using Python standard library only.
