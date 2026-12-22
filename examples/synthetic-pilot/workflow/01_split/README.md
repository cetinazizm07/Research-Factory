---
class: process
written-by: agent
serves: [P01]
purpose: Deterministically split raw donor cohort into stratified discovery and held-out validation tables.
status: active
---
# 01_split

## Purpose
Splits the read-only synthetic donor cohort into non-overlapping `discovery.tsv` and held-out `validation.tsv` partitions stratified by batch and treatment arm.

## Inputs
| Name | What it holds |
| --- | --- |
| cohort | Read-only synthetic cohort table with one row per donor (`donor_id`, `batch`, `arm`, `ifn_score`). |

## Parameters
| Name | What changing it does |
| --- | --- |
| seed | Deterministic PRNG seed controlling donor assignment within each `(batch, arm)` stratum. |
| discovery_fraction | Fraction of donors per stratum routed to discovery (sensible range: 0.5 to 0.8). |

## Outputs
| File | Content |
| --- | --- |
| discovery.tsv | Exploratory donor split (`donor_id`, `batch`, `arm`, `ifn_score`), one row per discovery donor. |
| validation.tsv | Held-out donor split (`donor_id`, `batch`, `arm`, `ifn_score`), sealed by foundation decision D01. |

## Method
Groups donors by `(batch, arm)`, sorts each stratum by `donor_id`, applies a seeded deterministic shuffle, and verifies zero donor overlap between `discovery.tsv` and `validation.tsv`.
