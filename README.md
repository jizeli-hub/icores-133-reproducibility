# ICORES 2027 paper 133: reproducibility

These scripts regenerate the recorded runtime summaries for Tables 3 and 4
and the calibration-window comparison in Section 6.2 of *Avoiding Repeated
Optimization in Conformal Inventory Planning*.

With Python 3.8+ and an authorized checkout of the
[saved study records](https://github.com/jizeli-hub/workshop-lean-paper/tree/915f2a03b8863a316c03fa0906ea5feaa7f3bcae),
run:

```sh
python3 scripts/summarize.py /path/to/workshop-lean-paper
python3 -m unittest discover -s scripts -v
```

The script reads the following files relative to the study checkout:

- Table 3: `outputs/icores_revision_20261010/guarded_benchmark/{timings.csv,validation.json}`.
- Table 4: `outputs/icores_series_scaling_20261028/tables/{timing_repeats.csv,preservation.csv}`.
- Window comparison: `outputs/icores_window_sensitivity_20261208/{timing.csv,geometry.json,preservation.json}`.

The JSON output contains medians, ranges and ratios of unrounded medians. It
also checks that the saved selection-preservation comparisons passed. Common
controller-input class counts come from the recorded geometry; the script
checks the common candidate set but does not reconstruct the controller inputs.

The study uses M5 retail sales, available separately from the
[M5 competition](https://www.kaggle.com/competitions/m5-forecasting-accuracy/data).
The raw data, fitted models, snapshots and results are not distributed in this
scripts-only repository. These checks do not retrain models, rerun optimization
or reconstruct the experiments from raw data.
