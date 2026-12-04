# LSM-ECG: the thesis's pipeline

`build.ipynb` sets the constants and calls `session.run(globals())` (`from lsm_ecg.session import session`).
The code is the `lsm_ecg` package next to it. The specification is the thesis (Chapter 3); each module says which
sections it implements.

**Names.** Constants are `ALL_CAPS`, classes `CapitalisedWords`, functions and variables `camelCase`, all in full
words (thesis acronyms such as ECG, GPU, AUC, F1, SVEB and DS1 kept). A file holds either functions and constants or
one class; a module that had both is a folder of the same name, its functions split by kind where they differ.
Names inside the files a run writes (CSV columns, JSON keys, file names) are unchanged. Every `=` of a keyword argument
or default is written `a = b`; a call, definition or bracket that does not fit on one line has each argument on a
line of its own, the closing bracket on its own line. A class keeps the state it relies on, or states the contract its
callers keep in its docstring.

| Folder or module | File | What it does (thesis) |
|---|---|---|
| `config/` | `config.py` | The fixed numbers with their sections, and the helpers that read them |
| | `settings.py` | `Settings`: the session's settings from the notebook's constants; reports upper-case names that are no setting |
| `environment/` | `environment.py` | Device, deterministic settings, the log, saving files safely |
| | `authors_code.py` | `AuthorsCode`: the authors' code at commit 02e45c4 |
| `data/` | `data.py` | Reading MLII by name, the filters, RR intervals (3.2, 3.3) |
| | `heartbeat_data.py` | `HeartbeatData`: DS1 / DS2, Table 3.1 classes, full segments, the authors' order, the CV folds (3.2, 3.3, 3.8) |
| `encode/` | `normalisation.py` | Standard and robust normalisation (3.3) |
| | `encode.py` | The three encodings (the authors' or equal to them), window counts, A_in (3.3, 3.4, 3.6) |
| | `stream_encoder.py` | `StreamEncoder`: multi-threshold spikes of whole records (3.5) |
| `liquids/` | `construction.py` | The liquid of [1] (the authors' builder, corrections 1 and 2), Maass's liquid, controls (3.4, 3.7) |
| | `liquid.py`, `gamma_shape_scale.py` | `Liquid`: a realised network; `GammaShapeScale`: correction 1 |
| `simulate/` | `simulate.py` | Per beat and streaming, pieces (3.5, 3.9) |
| | `paper_simulator.py`, `maass_simulator.py` | The two updates (correction 3 in the paper's), stacking (3.9) |
| | `step_runner.py` | `StepRunner`: CUDA-graph replay of a step (3.9) |
| `calibrate.py` | | Maass's input size and gain for a front end, the memory test, the forgetting time (3.4, 4.8.1) |
| `readout/` | `readout.py`, `prepared_features.py` | The readout of [1] and the per-class measures (3.6, 4.1.1) |
| `plan/` | `work_plan.py`, `plan.py` | `WorkPlan`: the jobs, units (the final split at the picks), controls, refits (3.7, 3.8); the picks |
| `jobs/` | `scheduling.py` | The job loop, shares, failures, merge |
| | `result_store.py`, `fit_pool.py`, `claims.py`, `job.py` | Done markers and fits on disk, the CPU fit pool, claims, a job |
| `checks/` | `checks.py`, `check_results.py` | The checks of 3.9 (Tables 3.10, 3.11) and the self-test |
| `brian2_check.py` | | Our simulator against Brian2 (3.9, Table 3.10) |
| `benchmark.py` | | Stacking and chunking checked and timed (Table 3.9), the choice, the projected time |
| `export/` | `exporter.py`, `export.py` | Results on every test set, the early-beat summaries, status; the download copy |
| `session/` | `session.py`, `context.py`, `workers.py` | A session's steps, what it shares, one worker process per GPU |
| `worker.py` | | A GPU worker: `python -m lsm_ecg.worker <settings.json>` |
| `utilities.py` | | Small helpers: machine-independent seeds, arrays to tensors, rounding half up, file names, times, share labels |

Tests: `pytest tests/` (each test's docstring names the section it checks); `tests/e2e_cpu.py` runs a whole SMOKE
session on tiny mock data on the CPU; `tests/compare_notebooks.py` runs notebooks on mock data and cross-checks two of
them. The tests and scripts put the code folder on Python's path before importing `lsm_ecg`, so their imports of
`lsm_ecg` follow that line rather than open the file.
