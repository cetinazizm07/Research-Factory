"""Deterministic stratified donor split for the synthetic-pilot cohort."""

from collections import defaultdict
import csv
import random

import workflun as wf


def main() -> None:
    cohort_path = wf.input("cohort")
    seed = int(wf.param("seed", 42))
    discovery_fraction = float(wf.param("discovery_fraction", 0.6))

    with open(cohort_path, "r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle, delimiter="\t")
        fieldnames = list(reader.fieldnames or [])
        rows = list(reader)

    strata = defaultdict(list)
    for row in rows:
        strata[(row["batch"], row["arm"])].append(row)

    rng = random.Random(seed)
    discovery_rows = []
    validation_rows = []
    for key in sorted(strata):
        group = sorted(strata[key], key=lambda r: r["donor_id"])
        rng.shuffle(group)
        n_disc = max(1, int(round(len(group) * discovery_fraction)))
        discovery_rows.extend(group[:n_disc])
        validation_rows.extend(group[n_disc:])

    discovery_rows.sort(key=lambda r: r["donor_id"])
    validation_rows.sort(key=lambda r: r["donor_id"])

    disc_ids = {r["donor_id"] for r in discovery_rows}
    val_ids = {r["donor_id"] for r in validation_rows}
    if disc_ids & val_ids:
        raise ValueError("Donor leakage detected between discovery and validation splits.")

    for filename, subset in (
        ("discovery.tsv", discovery_rows),
        ("validation.tsv", validation_rows),
    ):
        with open(wf.output(filename), "w", encoding="utf-8", newline="") as out:
            writer = csv.DictWriter(out, fieldnames=fieldnames, delimiter="\t", lineterminator="\n")
            writer.writeheader()
            writer.writerows(subset)


if __name__ == "__main__":
    main()
