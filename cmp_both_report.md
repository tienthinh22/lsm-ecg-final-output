# Notebook test: FAILED

## Run A: complete

`/root/cmp_both/out_A_smoke`

| output | files |
|---|---|
| jobs finished | 98 |
| fits | 233 |
| liquid states | 52 |
| liquid activity | 12 |
| liquid statistics | 26 |
| Maass's calibration | 2 |
| memory test | 1 |
| picks | 4 |
| checks | 1 |


## Run B: complete

`/root/cmp_both/out_B_smoke`

| output | files |
|---|---|
| jobs finished | 134 |
| fits | 277 |
| liquid states | 56 |
| liquid activity | 16 |
| liquid statistics | 28 |
| Maass's calibration | 5 |
| memory test | 2 |
| picks | 5 |
| checks | 1 |
| forgetting time | 2 |


## Cross-check

Required (must be identical): DIFFERENCES

- 6 fits of A missing in B (e.g. ['fits/P2__c11__s2026__cv-r1f1.npz', 'fits/P2__c11__s2026__cv-r1f2.npz', 'fits/P2__c11__s2026__cv-r1f3.npz'])
- fits/A1__c10__snone__cv-r1f1.npz: eval_index: shape/dtype (358,) int32 vs (427,) int32
- fits/A1__c10__snone__cv-r1f2.npz: eval_index: shape/dtype (373,) int32 vs (388,) int32
- fits/A1__c10__snone__cv-r1f3.npz: eval_index: shape/dtype (477,) int32 vs (435,) int32
- fits/A1__c11__snone__cv-r1f1.npz: eval_index: shape/dtype (358,) int32 vs (427,) int32
- fits/A1__c11__snone__cv-r1f2.npz: eval_index: shape/dtype (373,) int32 vs (388,) int32
- fits/A1__c11__snone__cv-r1f3.npz: eval_index: shape/dtype (477,) int32 vs (435,) int32
- fits/A1__c12__snone__cv-r1f1.npz: eval_index: shape/dtype (358,) int32 vs (427,) int32
- fits/A1__c12__snone__cv-r1f2.npz: eval_index: shape/dtype (373,) int32 vs (388,) int32
- fits/A1__c12__snone__cv-r1f3.npz: eval_index: shape/dtype (477,) int32 vs (435,) int32
- fits/A1__c17__snone__cv-r1f1.npz: eval_index: shape/dtype (358,) int32 vs (427,) int32
- fits/A1__c17__snone__cv-r1f2.npz: eval_index: shape/dtype (373,) int32 vs (388,) int32
- fits/A1__c17__snone__cv-r1f3.npz: eval_index: shape/dtype (477,) int32 vs (435,) int32
- fits/A1__c23__snone__cv-r1f1.npz: eval_index: shape/dtype (358,) int32 vs (427,) int32
- fits/A1__c23__snone__cv-r1f2.npz: eval_index: shape/dtype (373,) int32 vs (388,) int32
- fits/A1__c23__snone__cv-r1f3.npz: eval_index: shape/dtype (477,) int32 vs (435,) int32
- fits/A1__c24__snone__cv-r1f1.npz: eval_index: shape/dtype (358,) int32 vs (427,) int32
- fits/A1__c24__snone__cv-r1f2.npz: eval_index: shape/dtype (373,) int32 vs (388,) int32
- fits/A1__c24__snone__cv-r1f3.npz: eval_index: shape/dtype (477,) int32 vs (435,) int32

How far the models are apart (absolute differences of the fits' metrics, A vs B):

| row | fits | macro F1 mean / max | SVEB F1 mean / max |
|---|---|---|---|
| A1 | 23 | 0.0139 / 0.0491 | 0.0354 / 0.1391 |
| B1 | 50 | 0.0138 / 0.0441 | 0.0325 / 0.1240 |
| B2 | 20 | 0.0093 / 0.0356 | 0.0242 / 0.0959 |
| M1 | 42 | 0.0046 / 0.0186 | 0.0124 / 0.0508 |
| M2 | 12 | 0.0054 / 0.0157 | 0.0150 / 0.0447 |
| P1 | 32 | 0.0140 / 0.0487 | 0.0349 / 0.1200 |

Flagged for a look (reported, not failed):

- 10 jobs of A not made by B by design: renamed, or the final split away from the picks (e.g. ['done/A1__median-robust-multi__final.json', 'done/A1__median-standard-multi__final.json', 'done/A1__morph-robust-latency__final.json'])
- 46 jobs only in B (e.g. ['done/M2__morph-robust-multi__cv-r1f1.json', 'done/M2__morph-robust-multi__cv-r1f2.json', 'done/M2__morph-robust-multi__cv-r1f3.json'])
- 48 fits of A not made by B by design: renamed, or the final split away from the picks (e.g. ['fits/A1__c01__snone__DS1.npz', 'fits/A1__c10__snone__DS1.npz', 'fits/A1__c11__snone__DS1.npz'])
- 98 fits only in B (e.g. ['fits/M1__c11__s2026__DS1-no201.npz', 'fits/M1__c11__s69__DS1-no201.npz', 'fits/M2__c11__s2026__DS1-from30s.npz'])
- 12 liquid states of A not made by B by design: renamed, or the final split away from the picks (e.g. ['states/B1__median-standard-multi__s2026__DS1.npy', 'states/B1__median-standard-multi__s2026__DS2.npy', 'states/B1__median-standard-multi__s69__DS1.npy'])
- 16 liquid states only in B (e.g. ['states/M2__morph-robust-multi__s2026__DS1.npy', 'states/M2__morph-robust-multi__s2026__DS2.npy', 'states/M2__morph-robust-multi__s69__DS1.npy'])
- export/beats_DS1.csv: columns only in B: ['symbol']
- export/beats_DS2.csv: columns only in B: ['symbol']
- A1: f1_SVEB differs by up to 0.139 between the versions (mean 0.035)
- B1: f1_SVEB differs by up to 0.124 between the versions (mean 0.033)
- P1: f1_SVEB differs by up to 0.120 between the versions (mean 0.035)
- liquids/B1/median-robust-multi/s2026_stats.json: firing rate 8.05 Hz vs 9.38 Hz
- liquids/B2/median-robust-multi/s2026_stats.json: firing rate 8.02 Hz vs 9.37 Hz
- liquids/P1/median-robust-multi/s2026_stats.json: firing rate 8.83 Hz vs 10.33 Hz
- liquids/P1/morph-robust-multi/s69_stats.json: firing rate 9.12 Hz vs 10.05 Hz
- liquids/P2/morph-robust-multi/s69_stats.json: firing rate 9.10 Hz vs 10.02 Hz
- morph-robust-multi: gain {'2026': 0.011111111111111112, '69': 0.011111111111111112} vs {'2026': 0.21428571428571427, '69': 0.21428571428571427}
- memory test, seed 2026, off: accuracies [0.65, 0.45, 0.55, 1.0] vs [0.45, 0.4, 0.7, 0.85]
- memory test, seed 2026, on: accuracies [0.65, 0.45, 0.55, 1.0] vs [0.3, 0.35, 0.6, 1.0]
- memory test, seed 69, off: accuracies [0.45, 0.6, 0.6, 1.0] vs [0.4, 0.5, 0.6, 0.7]
- memory test, seed 69, on: accuracies [0.4, 0.6, 0.7, 0.95] vs [0.45, 0.55, 0.55, 0.85]
- picks/M1.json: picks [24] vs [11, 24]
- picks/P1.json: picks [11] vs [12, 24]

## Seconds per row (all jobs of the row)

| row | A | B | B / A |
|---|---|---|---|
| A1 | 9 | 5 | 0.59 |
| B1 | 47 | 56 | 1.18 |
| B2 | 12 | 8 | 0.67 |
| M1 | 236 | 208 | 0.88 |
| M2 | 44 | 81 | 1.86 |
| P1 | 42 | 60 | 1.43 |
| P2 | 18 | 40 | 2.26 |
| Q1 | None | 99.52675485610962 | |
| Q2 | None | 7.693558692932129 | |
| cal | 70 | 24 | 0.34 |
| forget | None | 19.929498434066772 | |
| memtest | 6 | 17 | 2.84 |
| pick | 0 | 0 | 1.07 |
