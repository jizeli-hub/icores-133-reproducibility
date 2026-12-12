# Avoiding Repeated Optimization in Conformal Inventory Planning

These scripts regenerate the recorded runtime summaries for Tables 3 and 4
and the calibration-window comparison in Section 6.2 of *Avoiding Repeated
Optimization in Conformal Inventory Planning*.

With Python 3.8+ and authorized access to the saved study records, pass the
directory containing each group of records:

```sh
python3 scripts/summarize.py /path/to/rollout-records /path/to/series-scaling-records /path/to/window-records
python3 -m unittest discover -s scripts -v
```

The arguments, in order, must contain these files:

- Table 3: `timings.csv` and `validation.json`.
- Table 4: `timing_repeats.csv` and `preservation.csv`.
- Window comparison: `timing.csv`, `geometry.json`, and `preservation.json`.

The JSON output contains medians, ranges and ratios of unrounded medians. It
also checks that the saved selection-preservation comparisons passed. Common
controller-input class counts come from the recorded geometry; the script
checks the common candidate set but does not reconstruct the controller inputs.

The study uses M5 retail sales, available separately from the
[M5 competition](https://www.kaggle.com/competitions/m5-forecasting-accuracy/data).
The raw data, fitted models, snapshots and results are not distributed in this
scripts-only repository. These checks do not retrain models, rerun optimization
or reconstruct the experiments from raw data.
