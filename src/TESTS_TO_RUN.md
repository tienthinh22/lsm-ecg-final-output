# Tests to run on a GPU machine

Run from this folder (the one holding `lsm_ecg/`). The tests need the authors' repository; set
`LSM_AUTHORS_REPOSITORY` to a clone of it (any folder: it is cloned there and checked out at commit 02e45c4 if missing).
For tests 2 to 4: `pip install nbclient nbformat ipykernel pytest` in the notebook's environment.

The settings follow `build.ipynb`'s names (e.g. `GPU`, `LIQUID_RANDOM_SEEDS`, `FIT_THREAD_COUNT`); a run prints
every upper-case name it does not know. Use a new output folder: folders made before the renaming hold liquids saved
under the old class names, which this version cannot load; Q1 now picks its own configurations over the per-beat
grid (Q2 at Q1's picks), Maass's calibration is made per front end (`cal/<front end>`), and the final split runs at
the picks only.

| # | Command | About | Send back |
|---|---|---|---|
| 1 | `LSM_AUTHORS_REPOSITORY=~/authors_repo python -m pytest tests/ -q` | 2–5 min | the last lines (and any failure's output) |
| 2 | `python tests/compare_notebooks.py build.ipynb --dir ~/cmp_one --gpus "[0]"` | 15–40 min | `~/cmp_one/report.md` |
| 3 | `python tests/compare_notebooks.py build.ipynb --dir ~/cmp_all --gpus '"ALL"'` | 15–40 min | `~/cmp_all/report.md` |
| 4 | `python tests/compare_notebooks.py <path>/lsm_ecg_final.ipynb build.ipynb --dir ~/cmp_both --gpus "[0]"` | 1–2 h | `~/cmp_both/report.md` and `report.json` |
| 5 | `LSM_AUTHORS_REPOSITORY=~/authors_repo python tests/run_shares.py --dir ~/shares --gpus "[0]"` | 30–90 min | the last lines it prints |
| 6 | `python tests/run_mode.py --mode BENCHMARK --input <MIT-BIH folder> --work ~/lsm_ecg/bench_rebuild --gpus "[0]"` | 1–3 h | `benchmark/benchmark_ALL.md`, `checks/check_ALL.json`, `liquids/maass_calibration__morph-robust-multi.json`, `liquids/maass_calibration__median-robust-multi.json`, the log in `logs/` |

1. The test suite, now with the one test that needs a GPU: CUDA-graph replay against the plain loop, both liquids.
2. The rebuilt notebook in SMOKE on mock data, one GPU: every job done, every output present, no check failed.
3. The same with every GPU: the GPU workers (one process per GPU, claims, the relay of their output).
4. The old notebook (build c6fca3c71538) and the rebuild on the same mock data: the rebuild does every job the old
   one did, except by design (reported: the calibration and memory test renamed per front end, the final split
   away from the picks); the beat tables, the early-beat class counts and A1's CV fits (rate coding aside) are identical; how
   far the liquid models are apart; seconds per row in both (the speed comparison).
5. Two "machines" on one: shares 1/2 and 2/2, merged both ways, three rounds: the whole plan done in both folders.
6. BENCHMARK on the real data: the checks of Section 3.9 on real beats (folds and DS1 order equal the authors',
   Table 3.2 counts, encoders, alignment, Brian2 at 28 sub-steps, 32 / 64 bits), Maass's calibration for M1's two
   front ends (the thesis has input size 0.0056 and g = 2.143; Q1's other ten are FULL's jobs), stacking and
   chunking checked and timed, and the projected time of FULL (Q1 over the per-beat grid and the calibrations
   included).
