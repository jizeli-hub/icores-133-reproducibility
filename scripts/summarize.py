"""Recompute the timing summaries from saved M5 benchmark records (stdlib only)."""

import argparse
import csv
import json
import math
from pathlib import Path
from statistics import median

METHODS = ("naive", "endpoint_path", "rank_path")


def read_csv(path):
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def timing(path, dimension, sizes, methods, duration):
    cells = {(size, method): [] for size in sizes for method in methods}
    for row in read_csv(path):
        if row.get("route", "highs_first") != "highs_first":
            if dimension == "denominator" and row["route"] == "clarabel_first":
                continue  # Exclude the separate solver route, not a Table 3 cell.
            raise ValueError("unexpected solver route")
        key = (int(row[dimension]), row["strategy"])
        if key not in cells:
            raise ValueError("unexpected timing cell: {}".format(key))
        cells[key].append(row)

    output = {}
    for (size, method), records in cells.items():
        if sorted(int(r["repeat"]) for r in records) != [0, 1, 2]:
            raise ValueError("expected repeats 0, 1 and 2 for {} / {}".format(size, method))
        seconds = [float(r[duration]) for r in records]
        worker = [float(r["worker_seconds"]) for r in records]
        prep = [float(r["preprocessing_seconds"]) for r in records]
        interval = [float(r["interval_seconds"]) for r in records]
        if any(not math.isfinite(x) or x <= 0 for x in seconds + worker + prep + interval):
            raise ValueError("invalid timing value")
        result = {
            "process_seconds_median": median(seconds),
            "process_seconds_range": [min(seconds), max(seconds)],
            "worker_seconds_median": median(worker),
            "peak_RSS_MiB_median": median(int(r["peak_RSS_bytes"]) for r in records) / 2**20,
            "preprocessing_seconds_median": median(prep),
            "interval_phase_seconds_median": median(interval),
            "repeats": len(records),
        }
        for name in ("nominal_candidates", "admissible_candidates", "K_endpoint", "solver_calls"):
            counts = {int(row[name]) for row in records}
            if len(counts) != 1:
                raise ValueError("inconsistent {} across repeats".format(name))
            result[name] = counts.pop()
        if result["admissible_candidates"] > result["nominal_candidates"]:
            raise ValueError("invalid eligibility counts")
        output.setdefault(str(size), {})[method] = result
    for by_method in output.values():
        reference = by_method["naive"]["process_seconds_median"]
        for result in by_method.values():
            result["speedup_over_naive"] = reference / result["process_seconds_median"]
    return output


def preservation(checks):
    if not checks:
        raise ValueError("missing preservation receipts")
    for check in checks:
        if not (check["winner_equal"] is True and check["within_registered_tolerance"] is True
                and check.get("strict_choices_equal", True) is True
                and check["minimum_score_differences"] == {"GIS": 0, "cost": 0}):
            raise ValueError("saved preservation check did not pass")
    tolerances = {(c["atol"], c["rtol"]) for c in checks}
    if len(tolerances) != 1:
        raise ValueError("inconsistent preservation tolerances")
    atol, rtol = tolerances.pop()
    return {"comparisons_passed": len(checks), "atol": atol, "rtol": rtol}


def matched_checks(rows, dimension, sizes, methods, check_key, method_key="strategy"):
    keys = { (n, method, repeat) for n in sizes for method in methods for repeat in range(3)
             if (method, repeat) != ("naive", 0) }
    actual = [(r[dimension], r[method_key], r["repeat"]) for r in rows]
    if len(actual) != len(keys) or set(actual) != keys:
        raise ValueError("unexpected set of non-self preservation comparisons")
    return preservation([r[check_key] for r in rows])


def report(guarded, scaling, windows):
    grid_results = timing(guarded / "timings.csv", "denominator", (100, 200), METHODS,
                          "process_wall_seconds")
    grid_checks = [r for r in read_json(guarded / "validation.json")["comparisons"]
                   if r["route"] == "highs_first" and (r["strategy"], r["repeat"]) != ("naive", 0)]

    series_results = timing(scaling / "timing_repeats.csv", "series_count", (1, 3, 6),
                            METHODS, "process_wall_seconds")
    series_checks = []
    for row in read_csv(scaling / "preservation.csv"):
        series_checks.append({
            "series_count": int(row["series_count"]), "strategy": row["strategy"],
            "repeat": int(row["repeat"]), "check": {
                "winner_equal": row["check.winner_equal"] == "True",
                "within_registered_tolerance": row["check.within_registered_tolerance"] == "True",
                "strict_choices_equal": row["check.strict_choices_equal"] == "True",
                "minimum_score_differences": {metric: float(row["check.minimum_score_differences." + metric])
                                              for metric in ("GIS", "cost")},
                "atol": float(row["check.atol"]), "rtol": float(row["check.rtol"]),
            },
        })

    window_methods = METHODS[:2]
    window_results = timing(windows / "timing.csv", "window", (56, 112), window_methods,
                            "process_seconds")
    window_checks = read_json(windows / "preservation.json")
    if not all(row["passed"] is True for row in window_checks):
        raise ValueError("saved window preservation check did not pass")
    geometry = read_json(windows / "geometry.json")
    shares = []
    common_classes = {}
    for window, methods in window_results.items():
        row = geometry["windows"][window]
        shares.append(set(row["eligible_shares"]))
        for method, result in methods.items():
            if (result["admissible_candidates"] != row["admissible_candidates"]
                    or result["K_endpoint"] != row["K_endpoint"]
                    or result["solver_calls"] != row["projected_logical_calls"][method]
                    or len(shares[-1]) != row["admissible_candidates"]):
                raise ValueError("window timing and geometry records disagree")
        common_classes[window] = row["common_eligible_K_endpoint"]
    common = set.intersection(*shares)
    if common != set(geometry["common_eligible_shares"]) or len(common) != geometry["common_eligible_count"]:
        raise ValueError("window geometry has an inconsistent common eligible set")

    return {
        "table_3_by_nominal_candidates": {str(int(n) - 1): v for n, v in grid_results.items()},
        "table_3_saved_checks": matched_checks(grid_checks, "denominator", (100, 200), METHODS, "check"),
        "table_4_by_series_count": series_results,
        "table_4_saved_checks": matched_checks(series_checks, "series_count", (1, 3, 6), METHODS, "check"),
        "window_timing_by_pool_cap": window_results,
        "window_saved_checks": matched_checks(window_checks, "window", (56, 112), window_methods, "core", "method"),
        "common_eligible_labels": len(common),
        "common_input_classes_from_saved_geometry": common_classes,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("rollout_records", type=Path, help="directory containing timings.csv and validation.json")
    parser.add_argument("series_scaling_records", type=Path, help="directory containing timing_repeats.csv and preservation.csv")
    parser.add_argument("window_records", type=Path, help="directory containing timing.csv, geometry.json and preservation.json")
    args = parser.parse_args()
    try:
        print(json.dumps(report(args.rollout_records, args.series_scaling_records, args.window_records),
                         indent=2, sort_keys=True, allow_nan=False))
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.exit(1, "Cannot reproduce summaries: {}\n".format(error))


if __name__ == "__main__":
    main()
