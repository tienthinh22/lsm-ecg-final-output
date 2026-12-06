# Part III numbers from the output

- Output: /root/lsm_ecg/output-round4-merge
- Constants: src/lsm_ecg/config/config.py
- MIT-BIH folder: mitdb-1.0.0
- Picks: A1 (a) 6, (b) 5; B1 (a) 24, (b) 12; P1 (a) 11, (b) 11; M1 (a) 11, (b) 24; Q1 (a) 6, (b) 23. DS2 numbers at pick (a); controls and Q2 at their parent's.
- Bootstrap: 20,000 record-level resamples, seed 2026, one draw per scored set.
- Not calculable (Why_No.md): III-0002, III-1023.
- 1097 numbers, 834 differ from the thesis, 0 not computed.


## Rankings of the configurations · 4.2

Cross-validation on DS1, means over the 12 runs. 'Rank' is shared by configurations with the same mean rank
(marked '='); 'Order' is the run's own order (mean rank, then the higher macro F1, then the lower number), and
pick (a) is order 1. 'Against the first': Wilcoxon signed-rank test with Holm's correction (4.1.3).

| Model | Rank | Order | Configuration | Setting | Mean rank | Macro F1 | SVEB F1 | VEB F1 | N F1 | Against the first | Pick |
|---|---|---|---|---|---|---|---|---|---|---|---|
| A1 | 1 | 1 | 6 | morph-standard-multi, lr | 3.42 | 0.5765 | 0.1736 | 0.6190 | 0.9369 | the first | (a) |
| A1 | 2 | 2 | 5 | morph-standard-multi, svm | 3.58 | 0.5794 | 0.1842 | 0.6159 | 0.9380 | not significantly worse (p = 0.622) | (b) |
| A1 | 3 | 3 | 23 | median-robust-multi, svm | 4.50 | 0.5698 | 0.1654 | 0.5991 | 0.9448 | not significantly worse (p = 0.424) |  |
| A1 | 4= | 4 | 24 | median-robust-multi, lr | 5.08 | 0.5583 | 0.1805 | 0.5530 | 0.9415 | not significantly worse (p = 0.129) |  |
| A1 | 4= | 5 | 11 | morph-robust-multi, svm | 5.08 | 0.5534 | 0.1751 | 0.5434 | 0.9417 | not significantly worse (p = 0.151) |  |
| A1 | 6 | 6 | 12 | morph-robust-multi, lr | 5.33 | 0.5547 | 0.1740 | 0.5474 | 0.9427 | not significantly worse (p = 0.151) |  |
| B1 | 1 | 1 | 24 | median-robust-multi, lr | 4.00 | 0.6384 | 0.2447 | 0.7100 | 0.9606 | the first | (a) |
| B1 | 2 | 2 | 23 | median-robust-multi, svm | 4.42 | 0.6380 | 0.2439 | 0.7100 | 0.9602 | not significantly worse (p = 0.569) |  |
| B1 | 3= | 3 | 12 | morph-robust-multi, lr | 4.58 | 0.6393 | 0.2594 | 0.6987 | 0.9598 | not significantly worse (p = 0.97) | (b) |
| B1 | 3= | 4 | 11 | morph-robust-multi, svm | 4.58 | 0.6388 | 0.2572 | 0.6992 | 0.9600 | not significantly worse (p = 0.91) |  |
| B1 | 3= | 5 | 6 | morph-standard-multi, lr | 4.58 | 0.6167 | 0.2279 | 0.6776 | 0.9445 | not significantly worse (p = 0.266) |  |
| B1 | 6 | 6 | 5 | morph-standard-multi, svm | 5.50 | 0.6148 | 0.2234 | 0.6770 | 0.9440 | not significantly worse (p = 0.266) |  |
| P1 | 1 | 1 | 11 | morph-robust-multi, svm | 2.17 | 0.6437 | 0.2585 | 0.7101 | 0.9625 | the first | (a) (b) |
| P1 | 2 | 2 | 12 | morph-robust-multi, lr | 2.50 | 0.6443 | 0.2558 | 0.7140 | 0.9630 | not different (Friedman p >= 0.05) |  |
| P1 | 3= | 3 | 23 | median-robust-multi, svm | 2.67 | 0.6423 | 0.2405 | 0.7230 | 0.9634 | not different (Friedman p >= 0.05) |  |
| P1 | 3= | 4 | 24 | median-robust-multi, lr | 2.67 | 0.6415 | 0.2375 | 0.7236 | 0.9634 | not different (Friedman p >= 0.05) |  |
| M1 | 1 | 1 | 11 | morph-robust-multi, svm | 2.08 | 0.5850 | 0.1256 | 0.6633 | 0.9660 | the first | (a) |
| M1 | 2 | 2 | 24 | median-robust-multi, lr | 2.33 | 0.5966 | 0.1731 | 0.6514 | 0.9654 | not different (Friedman p >= 0.05) | (b) |
| M1 | 3 | 3 | 23 | median-robust-multi, svm | 2.75 | 0.5947 | 0.1671 | 0.6517 | 0.9654 | not different (Friedman p >= 0.05) |  |
| M1 | 4 | 4 | 12 | morph-robust-multi, lr | 2.83 | 0.5842 | 0.1251 | 0.6616 | 0.9659 | not different (Friedman p >= 0.05) |  |
| Q1 | 1 | 1 | 6 | morph-standard-multi, lr | 5.33 | 0.6262 | 0.1621 | 0.7502 | 0.9662 | the first | (a) |
| Q1 | 2 | 2 | 5 | morph-standard-multi, svm | 5.42 | 0.6270 | 0.1642 | 0.7506 | 0.9661 | not significantly worse (p = 0.47) |  |
| Q1 | 3 | 3 | 18 | median-standard-multi, lr | 5.83 | 0.6228 | 0.1639 | 0.7402 | 0.9643 | not significantly worse (p = 0.47) |  |
| Q1 | 4 | 4 | 17 | median-standard-multi, svm | 6.33 | 0.6203 | 0.1581 | 0.7389 | 0.9640 | not significantly worse (p = 0.233) |  |
| Q1 | 5 | 5 | 23 | median-robust-multi, svm | 7.83 | 0.5973 | 0.1882 | 0.6399 | 0.9638 | not significantly worse (p = 0.176) | (b) |
| Q1 | 6 | 6 | 24 | median-robust-multi, lr | 8.17 | 0.5957 | 0.1853 | 0.6378 | 0.9642 | not significantly worse (p = 0.151) |  |
| Q1 | 7= | 7 | 12 | morph-robust-multi, lr | 9.00 | 0.5923 | 0.1502 | 0.6610 | 0.9657 | not significantly worse (p = 0.0269) |  |
| Q1 | 7= | 8 | 19 | median-robust-rate, svm | 9.00 | 0.5506 | 0.0844 | 0.6162 | 0.9511 | not significantly worse (p = 0.00928) |  |
| Q1 | 9 | 9 | 11 | morph-robust-multi, svm | 9.08 | 0.5912 | 0.1482 | 0.6599 | 0.9656 | not significantly worse (p = 0.021) |  |
| Q1 | 10 | 10 | 8 | morph-robust-rate, lr | 9.33 | 0.5493 | 0.0907 | 0.6090 | 0.9481 | not significantly worse (p = 0.0161) |  |
| Q1 | 11 | 11 | 20 | median-robust-rate, lr | 9.42 | 0.5504 | 0.0844 | 0.6157 | 0.9512 | not significantly worse (p = 0.00928) |  |
| Q1 | 12 | 12 | 7 | morph-robust-rate, svm | 9.50 | 0.5492 | 0.0903 | 0.6095 | 0.9478 | not significantly worse (p = 0.0161) |  |
| Q1 | 13 | 13 | 22 | median-robust-latency, lr | 14.00 | 0.5053 | 0.0981 | 0.4806 | 0.9371 | not significantly worse (p = 0.00928) |  |
| Q1 | 14 | 14 | 21 | median-robust-latency, svm | 14.25 | 0.5047 | 0.0979 | 0.4791 | 0.9370 | not significantly worse (p = 0.0122) |  |


## Data, splits and feature sizes · Chapter 3

| Identifier | Key | Thesis now | New | Full precision | | Note |
|---|---|---|---|---|---|---|
| III-0001 | dataset.records | 48 | 0 | 0 | changed | 0 .hea files in mitdb-1.0.0 |
| III-0003 | dataset.mlii.first | 45 | 0 | 0 | changed | first signal not MLII:  |
| III-0004 | ds1.records | 22 | 22 | 22 |  |  |
| III-0005 | ds2.records | 22 | 22 | 22 |  |  |
| III-0006 | dataset.records.included | 44 | 44 | 44 |  |  |
| III-0007 | drop202.records | 21 | 21 | 21 |  |  |
| III-0008 | drop232.records | 21 | 21 | 21 |  |  |
| III-0009 | dataset.escape.atrial | 16 | 16 | 16 |  | symbol e among the kept beats of DS1 and DS2 |
| III-0010 | dataset.escape.junctional | 229 | 229 | 229 |  | symbol j among the kept beats of DS1 and DS2 |
| III-0011 | dataset.escape.total | 245 | 245 | 245 |  |  |
| III-0012 | ds1.n.count | 45.827 | 45.827 | 45827 |  |  |
| III-0013 | ds1.sveb.count | 943 | 943 | 943 |  |  |
| III-0014 | ds1.veb.count | 3.787 | 3.787 | 3787 |  |  |
| III-0015 | ds2.n.count | 44.216 | 44.216 | 44216 |  |  |
| III-0016 | ds2.veb.count | 3.219 | 3.219 | 3219 |  |  |
| III-0017 | ds1.beats | 50.557 | 50.557 | 50557 |  |  |
| III-0018 | ds2.beats | 49.272 | 49.272 | 49272 |  |  |
| III-0019 | ds2.nonSVEB.count | 47.435 | 47.435 | 47435 |  |  |
| III-0020 | ds1.beats.approx | 50.000 | 50.000 | 50000 |  | rounded to ten thousands |
| III-0021 | ds1.sveb.percent | 1,9 | 1,9 | 1.8652214332337758 |  |  |
| III-0022 | ds2.sveb.percent | 3,7 | 3,7 | 3.728283812307193 |  |  |
| III-0023 | ds1.n.percent | 90,6 | 90,6 | 90.64422335186028 |  |  |
| III-0024 | ds2.232.sveb.share | 75 | 75 | 75.23135547087642 |  | 1382 of 1837 |
| III-0025 | ds1.weight.sveb.relative | 49 | 49 | 48.597030752916226 |  | N / SVEB on DS1: the SVEB/N weight ratio of fully balanced weights |
| III-0026 | ds1.weight.sveb.relative.tempered | 10 | 10 | 10.279354436534035 |  | (N / SVEB) ^ 0.6 (config.READOUT) |
| III-0027 | record.minimum20.ids · position 1 | 100 | 100 | 100 |  |  |
| III-0028 | record.minimum20.ids · position 2 | 200 | 200 | 200 |  |  |
| III-0029 | record.minimum20.ids · position 3 | 202 | 202 | 202 |  |  |
| III-0030 | record.minimum20.ids · position 4 | 210 | 210 | 210 |  |  |
| III-0031 | record.minimum20.ids · position 5 | 213 | 213 | 213 |  |  |
| III-0032 | record.minimum20.ids · position 6 | 222 | 222 | 222 |  |  |
| III-0033 | record.minimum20.ids · position 7 | 232 | 232 | 232 |  |  |
| III-0034 | record.minimum20.ids · position 8 | 234 | 234 | 234 |  |  |
| III-0035 | rr.eligible.ids · position 1 | 123 | 123 | 123 |  | records other than 232 with >= 20 N beats after RR >= 1.3 s and >= 20 after RR in [0.8, 1.1) s, in whole samples; 232 would not qualify |
| III-0036 | rr.eligible.ids · position 2 | 202 | 202 | 202 |  |  |
| III-0037 | rr.eligible.ids · position 3 | 214 | 214 | 214 |  |  |
| III-0038 | rr.eligible.ids · position 4 | 219 | 219 | 219 |  |  |
| III-0039 | rr.eligible.ids · position 5 | 221 | 221 | 221 |  |  |
| III-0040 | rr.eligible.ids · position 6 | 228 | 228 | 228 |  |  |
| III-0041 | rr.eligible.ids · position 7 | 231 | 231 | 231 |  |  |
| III-0042 | cv.folds.total | 12 | 12 | 12 |  | cv-r1f1, cv-r1f2, cv-r1f3, cv-r1f4, cv-r2f1, cv-r2f2, cv-r2f3, cv-r2f4, cv-r3f1, cv-r3f2, cv-r3f3, cv-r3f4 |
| III-0043 | cv.corrected.t.critical | 2,201 | 2,201 | 2.200985160082949 |  | t quantile 0.975, 11 df |
| III-0044 | cv.validation.records.min | 5 | 5 | 5 |  |  |
| III-0045 | cv.validation.records.max | 6 | 6 | 6 |  |  |
| III-0046 | cv.training.records.min | 16 | 16 | 16 |  |  |
| III-0047 | cv.training.records.max | 17 | 17 | 17 |  |  |
| III-0048 | cv.validation.beats.min | 10.968 | 10.968 | 10968 |  |  |
| III-0049 | cv.validation.beats.max | 15.265 | 15.265 | 15265 |  |  |
| III-0050 | cv.validation.sveb.min | 81 | 81 | 81 |  |  |
| III-0051 | cv.validation.sveb.max | 600 | 600 | 600 |  |  |
| III-0052 | cv.validationTraining.ratio | 0,336 | 0,336 | 0.3356915820652297 |  | mean over the runs of n_validation / n_training, in beats |
| III-0053 | simulation.samplePeriod.ms | 2,78 | 2,78 | 2.7777777777777777 |  | 1000 / 360 |
| III-0054 | simulation.maass.step.ms | 0,0992 | 0,0992 | 0.0992063492063492 |  | 1000 / (360 x 28) |
| III-0055 | ecg.segment.samples | 577 | 577 | 577 |  | 2 x 288 + 1 |
| III-0056 | ecg.latency.steps | 641 | 641 | 641 |  | 577 + 64 |
| III-0057 | readout.steps | 640 | 640 | 640 |  | 32 windows x 20 steps |
| III-0058 | readout.segment.tail.steps | 63 | 63 | 63 |  | 640 - 577 |
| III-0059 | readout.segment.tail.ms | 175 | 175 | 175.0 |  |  |
| III-0060 | readout.last.offset | 351 | 351 | 351 |  | 640 - 288 - 1 |
| III-0061 | readout.last.seconds | 0,975 | 0,975 | 0.975 |  |  |
| III-0062 | features.ecg | 10.976 | 10.976 | 10976 |  | 343 neurons x 32 windows |
| III-0063 | features.maass | 4.320 | 4.320 | 4320 |  | 135 neurons x 32 windows |
| III-0064 | features.encoder.multilevel | 6.400 | 6.400 | 6400 |  | 200 channels x 32 windows |

## Choosing and ranking configurations · 4.2

| Identifier | Key | Thesis now | New | Full precision | | Note |
|---|---|---|---|---|---|---|
| III-0065 | selection.common | 11 | none | none | changed | both picks of A1, B1, P1, M1, Q1: A1 (a) 6, (b) 5; B1 (a) 24, (b) 12; P1 (a) 11, (b) 11; M1 (a) 11, (b) 24; Q1 (a) 6, (b) 23 |
| III-0066 | selection.A1.top1 | 11 | 6 | 6 | changed |  |
| III-0067 | selection.B1.top1 | 11 | 24 | 24 | changed |  |
| III-0068 | selection.Q1.top1 | 11 | 6 | 6 | changed |  |
| III-0069 | cv.A1.6.meanrank | 3,25 | 3,42 | 3.4166666666666665 | changed | rank 1: configuration 6; the thesis has configuration 11 here |
| III-0070 | cv.A1.6.macro | 0,564 | 0,577 | 0.5765053696871297 | changed | rank 1: configuration 6; the thesis has configuration 11 here |
| III-0071 | cv.A1.6.sveb | 0,184 | 0,174 | 0.17358635711453818 | changed | rank 1: configuration 6; the thesis has configuration 11 here |
| III-0072 | selection.A1.top2 | 12 | 5 | 5 | changed |  |
| III-0073 | cv.A1.5.meanrank | 4,08 | 3,58 | 3.5833333333333335 | changed | rank 2: configuration 5; the thesis has configuration 12 here |
| III-0074 | cv.A1.5.macro | 0,561 | 0,579 | 0.5793946366558321 | changed | rank 2: configuration 5; the thesis has configuration 12 here |
| III-0075 | cv.A1.5.sveb | 0,180 | 0,184 | 0.1842367150206523 | changed | rank 2: configuration 5; the thesis has configuration 12 here |
| III-0076 | cv.B1.24.meanrank | 3,67 | 4,00 | 4.0 | changed | rank 1: configuration 24; the thesis has configuration 11 here |
| III-0077 | cv.B1.24.macro | 0,6192 | 0,6384 | 0.6383953512194399 | changed | rank 1: configuration 24; the thesis has configuration 11 here |
| III-0078 | cv.B1.24.sveb | 0,227 | 0,245 | 0.2446539673690794 | changed | rank 1: configuration 24; the thesis has configuration 11 here |
| III-0079 | selection.B1.top2 | 23 | 23 | 23 |  |  |
| III-0080 | cv.B1.23.meanrank | 3,83 | 4,42 | 4.416666666666667 | changed | rank 2: configuration 23 |
| III-0081 | cv.B1.23.macro | 0,6165 | 0,6380 | 0.6380140740077235 | changed | rank 2: configuration 23 |
| III-0082 | cv.B1.23.sveb | 0,208 | 0,244 | 0.24388143094476467 | changed | rank 2: configuration 23 |
| III-0083 | selection.B1.top3 | 24 | 12 | 12 | changed |  |
| III-0084 | cv.B1.12.meanrank | 4,08 | 4,58 | 4.583333333333333 | changed | rank 3=: configuration 12, tied on mean rank with 11, 6 (order 3 by the run's rule); the thesis has configuration 24 here |
| III-0085 | cv.B1.12.macro | 0,6156 | 0,6393 | 0.6392910468147998 | changed | rank 3=: configuration 12, tied on mean rank with 11, 6 (order 3 by the run's rule); the thesis has configuration 24 here |
| III-0086 | cv.B1.12.sveb | 0,206 | 0,259 | 0.2593677169133763 | changed | rank 3=: configuration 12, tied on mean rank with 11, 6 (order 3 by the run's rule); the thesis has configuration 24 here |
| III-0087 | selection.B1.top4 | 12 | 11 | 11 | changed |  |
| III-0088 | cv.B1.11.meanrank | 4,17 | 4,58 | 4.583333333333333 | changed | rank 3=: configuration 11, tied on mean rank with 12, 6 (order 4 by the run's rule); the thesis has configuration 12 here |
| III-0089 | cv.B1.11.macro | 0,6179 | 0,6388 | 0.6387796300675174 | changed | rank 3=: configuration 11, tied on mean rank with 12, 6 (order 4 by the run's rule); the thesis has configuration 12 here |
| III-0090 | cv.B1.11.sveb | 0,224 | 0,257 | 0.2571910976343938 | changed | rank 3=: configuration 11, tied on mean rank with 12, 6 (order 4 by the run's rule); the thesis has configuration 12 here |
| III-0091 | selection.B1.top5 | 5 | 6 | 6 | changed |  |
| III-0092 | cv.B1.6.meanrank | 4,75 | 4,58 | 4.583333333333333 | changed | rank 3=: configuration 6, tied on mean rank with 12, 11 (order 5 by the run's rule); the thesis has configuration 5 here |
| III-0093 | cv.B1.6.macro | 0,5985 | 0,6167 | 0.6166770379861266 | changed | rank 3=: configuration 6, tied on mean rank with 12, 11 (order 5 by the run's rule); the thesis has configuration 5 here |
| III-0094 | cv.B1.6.sveb | 0,204 | 0,228 | 0.22793245414257424 | changed | rank 3=: configuration 6, tied on mean rank with 12, 11 (order 5 by the run's rule); the thesis has configuration 5 here |
| III-0095 | selection.B1.top6 | 6 | 5 | 5 | changed |  |
| III-0096 | cv.B1.5.meanrank | 5,42 | 5,50 | 5.5 | changed | rank 6: configuration 5; the thesis has configuration 6 here |
| III-0097 | cv.B1.5.macro | 0,5994 | 0,6148 | 0.6148072672631099 | changed | rank 6: configuration 5; the thesis has configuration 6 here |
| III-0098 | cv.B1.5.sveb | 0,204 | 0,223 | 0.2234497722088987 | changed | rank 6: configuration 5; the thesis has configuration 6 here |
| III-0099 | selection.B1.top7 | 18 | 18 | 18 |  |  |
| III-0100 | cv.B1.18.meanrank | 7,75 | 7,67 | 7.666666666666667 | changed | rank 7: configuration 18 |
| III-0101 | cv.B1.18.macro | 0,5839 | 0,5970 | 0.5970042707447433 | changed | rank 7: configuration 18 |
| III-0102 | cv.B1.18.sveb | 0,181 | 0,199 | 0.1989446203430457 | changed | rank 7: configuration 18 |
| III-0103 | selection.B1.top8 | 17 | 17 | 17 |  |  |
| III-0104 | cv.B1.17.meanrank | 7,75 | 8,50 | 8.5 | changed | rank 8: configuration 17 |
| III-0105 | cv.B1.17.macro | 0,5833 | 0,5954 | 0.5953845049856769 | changed | rank 8: configuration 17 |
| III-0106 | cv.B1.17.sveb | 0,180 | 0,195 | 0.19470936201931652 | changed | rank 8: configuration 17 |
| III-0107 | cv.Q1.6.meanrank | 3,50 | 5,33 | 5.333333333333333 | changed | rank 1: configuration 6; the thesis has configuration 11 here |
| III-0108 | cv.Q1.6.macro | 0,614 | 0,626 | 0.6261714957564398 | changed | rank 1: configuration 6; the thesis has configuration 11 here |
| III-0109 | cv.Q1.6.sveb | 0,220 | 0,162 | 0.1620602771095618 | changed | rank 1: configuration 6; the thesis has configuration 11 here |
| III-0110 | selection.Q1.top2 | 23 | 5 | 5 | changed |  |
| III-0111 | cv.Q1.5.meanrank | 3,92 | 5,42 | 5.416666666666667 | changed | rank 2: configuration 5; the thesis has configuration 23 here |
| III-0112 | cv.Q1.5.macro | 0,611 | 0,627 | 0.6269752855970693 | changed | rank 2: configuration 5; the thesis has configuration 23 here |
| III-0113 | cv.Q1.5.sveb | 0,206 | 0,164 | 0.16424627689302854 | changed | rank 2: configuration 5; the thesis has configuration 23 here |
| III-0114 | selection.Q1.top3 | 12 | 18 | 18 | changed |  |
| III-0115 | cv.Q1.18.meanrank | 4,17 | 5,83 | 5.833333333333333 | changed | rank 3: configuration 18; the thesis has configuration 12 here |
| III-0116 | cv.Q1.18.macro | 0,612 | 0,623 | 0.6227749497079871 | changed | rank 3: configuration 18; the thesis has configuration 12 here |
| III-0117 | cv.Q1.18.sveb | 0,215 | 0,164 | 0.163910680582627 | changed | rank 3: configuration 18; the thesis has configuration 12 here |
| III-0118 | cv.A1.friedman.chi2 | 212,33 | 205,59 | 205.58999999999997 | changed | 24 configurations x 12 runs, ranks within runs (ties: mean rank), no tie correction |
| III-0119 | cv.A1.friedman.p | 1,37 × 10^-32 | 2,84 × 10^-31 | 2.8388992677382587e-31 | changed | 24 configurations x 12 runs, ranks within runs (ties: mean rank), no tie correction; chi2 with 23 df |
| III-0120 | cv.A1.imanF | 36,68 | 32,12 | 32.118875159778426 | changed | 24 configurations x 12 runs, ranks within runs (ties: mean rank), no tie correction; F(23, 253) |
| III-0121 | cv.A1.holm.equivalent | 10 | 6 | 6 | changed | Wilcoxon signed-rank (paired by run) of 6 against each, Holm at 0.05; not different: 5, 6, 11, 12, 23, 24 |
| III-0122 | cv.Q1.friedman.chi2 | 208,80 | 144,07 | 144.07333333333332 | changed | 24 configurations x 12 runs, ranks within runs (ties: mean rank), no tie correction |
| III-0123 | cv.Q1.friedman.p | 6,70 × 10^-32 | 1,63 × 10^-19 | 1.6252504724298985e-19 | changed | 24 configurations x 12 runs, ranks within runs (ties: mean rank), no tie correction; chi2 with 23 df |
| III-0124 | cv.Q1.imanF | 34,18 | 12,01 | 12.012784880489159 | changed | 24 configurations x 12 runs, ranks within runs (ties: mean rank), no tie correction; F(23, 253) |
| III-0125 | cv.Q1.holm.equivalent | 13 | 14 | 14 | changed | Wilcoxon signed-rank (paired by run) of 6 against each, Holm at 0.05; not different: 5, 6, 7, 8, 11, 12, 17, 18, 19, 20, 21, 22, 23, 24 |
| III-0126 | cv.P1.friedman.chi2 | 23,40 | 1,20 | 1.2000000000000002 | changed | 4 configurations x 12 runs, ranks within runs (ties: mean rank), no tie correction |
| III-0127 | cv.P1.friedman.p | 3,33 × 10^-5 | 7,53 × 10^-1 | 0.753004311656458 | changed | 4 configurations x 12 runs, ranks within runs (ties: mean rank), no tie correction; chi2 with 3 df |
| III-0128 | cv.P1.imanF | 20,43 | 0,38 | 0.3793103448275863 | changed | 4 configurations x 12 runs, ranks within runs (ties: mean rank), no tie correction; F(3, 33) |
| III-0129 | cv.P1.holm.equivalent | 2 | 4 | 4 | changed | Friedman p >= 0.05: no post-hoc test, none differs |
| III-0130 | cv.M1.friedman.chi2 | 21,20 | 2,70 | 2.6999999999999997 | changed | 4 configurations x 12 runs, ranks within runs (ties: mean rank), no tie correction |
| III-0131 | cv.M1.friedman.p | 9,57 × 10^-5 | 4,40 × 10^-1 | 0.44022729436023134 | changed | 4 configurations x 12 runs, ranks within runs (ties: mean rank), no tie correction; chi2 with 3 df |
| III-0132 | cv.M1.imanF | 15,76 | 0,89 | 0.8918918918918919 | changed | 4 configurations x 12 runs, ranks within runs (ties: mean rank), no tie correction; F(3, 33) |
| III-0133 | cv.M1.holm.equivalent | 2 | 4 | 4 | changed | Friedman p >= 0.05: no post-hoc test, none differs |
| III-0134 | cv.B1.holm.equivalent | 8 | 6 | 6 | changed | Wilcoxon signed-rank (paired by run) of 24 against each, Holm at 0.05; not different: 5, 6, 11, 12, 23, 24 |
| III-0135 | cv.B1.friedman.chi2 | 192,50 | 168,95 | 168.95 | changed | 24 configurations x 12 runs, ranks within runs (ties: mean rank), no tie correction |
| III-0136 | cv.B1.friedman.p | 1 × 10^-28 | 3 × 10^-24 | 3.349107084281718e-24 | changed | 24 configurations x 12 runs, ranks within runs (ties: mean rank), no tie correction; chi2 with 23 df |
| III-0137 | cv.B1.imanF | 25,36 | 17,36 | 17.360579168612794 | changed | 24 configurations x 12 runs, ranks within runs (ties: mean rank), no tie correction; F(23, 253) |
| III-0138 | cv.A1.latency.macro | 0,440 | 0,388 | 0.38762309968734326 | changed | configuration 4 |
| III-0139 | cv.A1.rate.macro | 0,393 | 0,372 | 0.3722520797497342 | changed | configuration 2 |
| III-0140 | cv.P1.11.order | 1 | 1 | 1 |  |  |
| III-0141 | cv.P1.11.meanrank | 1,42 | 2,17 | 2.1666666666666665 | changed |  |
| III-0142 | cv.P1.11.macro | 0,617 | 0,644 | 0.6437222920800388 | changed |  |
| III-0143 | cv.P1.11.sveb | 0,223 | 0,259 | 0.25852933173732134 | changed |  |
| III-0144 | cv.P1.12.order | 2 | 2 | 2 |  |  |
| III-0145 | cv.P1.12.meanrank | 1,92 | 2,50 | 2.5 | changed |  |
| III-0146 | cv.P1.12.macro | 0,613 | 0,644 | 0.6442609776958808 | changed |  |
| III-0147 | cv.P1.12.sveb | 0,216 | 0,256 | 0.2557830797910811 | changed |  |
| III-0148 | cv.P1.23.order | 3 | 3 | 3 |  |  |
| III-0149 | cv.P1.23.meanrank | 2,92 | 2,67 | 2.6666666666666665 | changed |  |
| III-0150 | cv.P1.23.macro | 0,610 | 0,642 | 0.6422810590100269 | changed |  |
| III-0151 | cv.P1.23.sveb | 0,205 | 0,240 | 0.24048938020581714 | changed |  |
| III-0152 | cv.P1.24.order | 4 | 4 | 4 |  |  |
| III-0153 | cv.P1.24.meanrank | 3,75 | 2,67 | 2.6666666666666665 | changed |  |
| III-0154 | cv.P1.24.macro | 0,608 | 0,641 | 0.641499151869757 | changed |  |
| III-0155 | cv.P1.24.sveb | 0,201 | 0,238 | 0.2375288755763099 | changed |  |
| III-0156 | cv.M1.11.order | 1 | 1 | 1 |  |  |
| III-0157 | cv.M1.11.meanrank | 1,33 | 2,08 | 2.0833333333333335 | changed |  |
| III-0158 | cv.M1.11.macro | 0,652 | 0,585 | 0.5849766444181447 | changed |  |
| III-0159 | cv.M1.11.sveb | 0,264 | 0,126 | 0.12558997977823674 | changed |  |
| III-0160 | cv.M1.23.order | 2 | 3 | 3 | changed |  |
| III-0161 | cv.M1.23.meanrank | 2,17 | 2,75 | 2.75 | changed |  |
| III-0162 | cv.M1.23.macro | 0,645 | 0,595 | 0.5947492745797107 | changed |  |
| III-0163 | cv.M1.23.sveb | 0,256 | 0,167 | 0.16710277734149817 | changed |  |
| III-0164 | cv.M1.12.order | 3 | 4 | 4 | changed |  |
| III-0165 | cv.M1.12.meanrank | 2,83 | 2,83 | 2.8333333333333335 |  |  |
| III-0166 | cv.M1.12.macro | 0,639 | 0,584 | 0.5841872634131838 | changed |  |
| III-0167 | cv.M1.12.sveb | 0,248 | 0,125 | 0.12509427156605893 | changed |  |
| III-0168 | cv.M1.24.order | 4 | 2 | 2 | changed |  |
| III-0169 | cv.M1.24.meanrank | 3,67 | 2,33 | 2.3333333333333335 | changed |  |
| III-0170 | cv.M1.24.macro | 0,634 | 0,597 | 0.5966482099191333 | changed |  |
| III-0171 | cv.M1.24.sveb | 0,241 | 0,173 | 0.17309699740117027 | changed |  |
| III-0172 | cv.A1.remainingOrder · position 1 | 23 | 23 | 23 |  |  |
| III-0173 | cv.A1.remainingOrder · position 2 | 24 | 24 | 24 |  |  |
| III-0174 | cv.A1.remainingOrder · position 3 | 5 | 11 | 11 | changed |  |
| III-0175 | cv.A1.remainingOrder · position 4 | 17 | 12 | 12 | changed |  |
| III-0176 | cv.A1.remainingOrder · position 5 | 6 | 18 | 18 | changed |  |
| III-0177 | cv.A1.remainingOrder · position 6 | 18 | 17 | 17 | changed |  |
| III-0178 | cv.A1.remainingOrder · position 7 | 9 | 9 | 9 |  |  |
| III-0179 | cv.A1.remainingOrder · position 8 | 21 | 10 | 10 | changed |  |
| III-0180 | cv.A1.remainingOrder · position 9 | 3 | 21 | 21 | changed |  |
| III-0181 | cv.A1.remainingOrder · position 10 | 15 | 22 | 22 | changed |  |
| III-0182 | cv.A1.remainingOrder · position 11 | 10 | 19 | 19 | changed |  |
| III-0183 | cv.A1.remainingOrder · position 12 | 22 | 20 | 20 | changed |  |
| III-0184 | cv.A1.remainingOrder · position 13 | 4 | 15 | 15 | changed |  |
| III-0185 | cv.A1.remainingOrder · position 14 | 16 | 16 | 16 |  |  |
| III-0186 | cv.A1.remainingOrder · position 15 | 7 | 7 | 7 |  |  |
| III-0187 | cv.A1.remainingOrder · position 16 | 19 | 4 | 4 | changed |  |
| III-0188 | cv.A1.remainingOrder · position 17 | 1 | 3 | 3 | changed |  |
| III-0189 | cv.A1.remainingOrder · position 18 | 13 | 8 | 8 | changed |  |
| III-0190 | cv.A1.remainingOrder · position 19 | 8 | 13 | 13 | changed |  |
| III-0191 | cv.A1.remainingOrder · position 20 | 20 | 14 | 14 | changed |  |
| III-0192 | cv.A1.remainingOrder · position 21 | 2 | 2 | 2 |  |  |
| III-0193 | cv.A1.remainingOrder · position 22 | 14 | 1 | 1 | changed |  |
| III-0194 | cv.Q1.remainingOrder · position 1 | 24 | 17 | 17 | changed |  |
| III-0195 | cv.Q1.remainingOrder · position 2 | 5 | 23 | 23 | changed |  |
| III-0196 | cv.Q1.remainingOrder · position 3 | 17 | 24 | 24 | changed |  |
| III-0197 | cv.Q1.remainingOrder · position 4 | 6 | 12 | 12 | changed |  |
| III-0198 | cv.Q1.remainingOrder · position 5 | 18 | 19 | 19 | changed |  |
| III-0199 | cv.Q1.remainingOrder · position 6 | 21 | 11 | 11 | changed |  |
| III-0200 | cv.Q1.remainingOrder · position 7 | 9 | 8 | 8 | changed |  |
| III-0201 | cv.Q1.remainingOrder · position 8 | 22 | 20 | 20 | changed |  |
| III-0202 | cv.Q1.remainingOrder · position 9 | 10 | 7 | 7 | changed |  |
| III-0203 | cv.Q1.remainingOrder · position 10 | 15 | 22 | 22 | changed |  |
| III-0204 | cv.Q1.remainingOrder · position 11 | 3 | 21 | 21 | changed |  |
| III-0205 | cv.Q1.remainingOrder · position 12 | 16 | 15 | 15 | changed |  |
| III-0206 | cv.Q1.remainingOrder · position 13 | 4 | 16 | 16 | changed |  |
| III-0207 | cv.Q1.remainingOrder · position 14 | 19 | 3 | 3 | changed |  |
| III-0208 | cv.Q1.remainingOrder · position 15 | 7 | 4 | 4 | changed |  |
| III-0209 | cv.Q1.remainingOrder · position 16 | 20 | 9 | 9 | changed |  |
| III-0210 | cv.Q1.remainingOrder · position 17 | 8 | 10 | 10 | changed |  |
| III-0211 | cv.Q1.remainingOrder · position 18 | 13 | 1 | 1 | changed |  |
| III-0212 | cv.Q1.remainingOrder · position 19 | 1 | 2 | 2 | changed |  |
| III-0213 | cv.Q1.remainingOrder · position 20 | 14 | 14 | 14 |  |  |
| III-0214 | cv.Q1.remainingOrder · position 21 | 2 | 13 | 13 | changed |  |
| III-0215 | cv.B1.remainingOrder · position 1 | 9 | 19 | 19 | changed |  |
| III-0216 | cv.B1.remainingOrder · position 2 | 21 | 20 | 20 | changed |  |
| III-0217 | cv.B1.remainingOrder · position 3 | 10 | 8 | 8 | changed |  |
| III-0218 | cv.B1.remainingOrder · position 4 | 22 | 7 | 7 | changed |  |
| III-0219 | cv.B1.remainingOrder · position 5 | 3 | 10 | 10 | changed |  |
| III-0220 | cv.B1.remainingOrder · position 6 | 15 | 9 | 9 | changed |  |
| III-0221 | cv.B1.remainingOrder · position 7 | 4 | 21 | 21 | changed |  |
| III-0222 | cv.B1.remainingOrder · position 8 | 16 | 22 | 22 | changed |  |
| III-0223 | cv.B1.remainingOrder · position 9 | 7 | 13 | 13 | changed |  |
| III-0224 | cv.B1.remainingOrder · position 10 | 19 | 16 | 16 | changed |  |
| III-0225 | cv.B1.remainingOrder · position 11 | 8 | 15 | 15 | changed |  |
| III-0226 | cv.B1.remainingOrder · position 12 | 20 | 1 | 1 | changed |  |
| III-0227 | cv.B1.remainingOrder · position 13 | 1 | 14 | 14 | changed |  |
| III-0228 | cv.B1.remainingOrder · position 14 | 13 | 2 | 2 | changed |  |
| III-0229 | cv.B1.remainingOrder · position 15 | 2 | 4 | 4 | changed |  |
| III-0230 | cv.B1.remainingOrder · position 16 | 14 | 3 | 3 | changed |  |

## Results and counts on all of DS2 · 4.3

| Identifier | Key | Thesis now | New | Full precision | | Note |
|---|---|---|---|---|---|---|
| III-0231 | ds2.A1.macro | 0,609 | 0,631 | 0.6309150336656341 | changed | configuration 6, mean of 1 seed(s) |
| III-0232 | ds2.A1.sveb.f1 | 0,107 | 0,097 | 0.0972071091766412 | changed | configuration 6, mean of 1 seed(s) |
| III-0233 | ds2.A1.sveb.recall | 0,085 | 0,073 | 0.0729450190528034 | changed | configuration 6, mean of 1 seed(s) |
| III-0234 | ds2.A1.sveb.ppv | 0,146 | 0,146 | 0.1456521739130434 |  | configuration 6, mean of 1 seed(s) |
| III-0235 | ds2.A1.sveb.auc | 0,645 | 0,496 | 0.4960616880596253 | changed | configuration 6, mean of 1 seed(s) |
| III-0236 | ds2.A1.veb.f1 | 0,766 | 0,833 | 0.8327067669172932 | changed | configuration 6, mean of 1 seed(s) |
| III-0237 | ds2.A1.veb.recall | 0,912 | 0,826 | 0.825722273998136 | changed | configuration 6, mean of 1 seed(s) |
| III-0238 | ds2.A1.veb.ppv | 0,660 | 0,840 | 0.8398104265402844 | changed | configuration 6, mean of 1 seed(s) |
| III-0239 | ds2.A1.n.f1 | 0,954 | 0,963 | 0.9628312249029676 | changed | configuration 6, mean of 1 seed(s) |
| III-0240 | ds2.B1.macro | 0,617 | 0,628 | 0.627857859342643 | changed | configuration 24, mean of 3 seed(s) |
| III-0241 | ds2.B1.sveb.f1 | 0,096 | 0,107 | 0.10696549810321483 | changed | configuration 24, mean of 3 seed(s) |
| III-0242 | ds2.B1.sveb.recall | 0,083 | 0,090 | 0.09036472509526396 | changed | configuration 24, mean of 3 seed(s) |
| III-0243 | ds2.B1.sveb.ppv | 0,114 | 0,131 | 0.1311326339523133 | changed | configuration 24, mean of 3 seed(s) |
| III-0244 | ds2.B1.sveb.auc | 0,695 | 0,671 | 0.6707269669673943 | changed | configuration 24, mean of 3 seed(s) |
| III-0245 | ds2.B1.veb.f1 | 0,802 | 0,820 | 0.8204482810248085 | changed | configuration 24, mean of 3 seed(s) |
| III-0246 | ds2.B1.veb.recall | 0,932 | 0,936 | 0.9359014186600393 | changed | configuration 24, mean of 3 seed(s) |
| III-0247 | ds2.B1.veb.ppv | 0,703 | 0,731 | 0.7305610105745249 | changed | configuration 24, mean of 3 seed(s) |
| III-0248 | ds2.B1.n.f1 | 0,954 | 0,956 | 0.9561597988999061 | changed | configuration 24, mean of 3 seed(s) |
| III-0249 | ds2.B2.macro | 0,615 | 0,631 | 0.6313341298398062 | changed | configuration 24, mean of 3 seed(s) |
| III-0250 | ds2.B2.sveb.f1 | 0,094 | 0,107 | 0.10665162070862766 | changed | configuration 24, mean of 3 seed(s) |
| III-0251 | ds2.B2.sveb.recall | 0,082 | 0,090 | 0.09018326982398833 | changed | configuration 24, mean of 3 seed(s) |
| III-0252 | ds2.B2.sveb.ppv | 0,111 | 0,131 | 0.13063088860229577 | changed | configuration 24, mean of 3 seed(s) |
| III-0253 | ds2.B2.sveb.auc | 0,694 | 0,677 | 0.6767229304244028 | changed | configuration 24, mean of 3 seed(s) |
| III-0254 | ds2.B2.veb.f1 | 0,799 | 0,830 | 0.8301662552909198 | changed | configuration 24, mean of 3 seed(s) |
| III-0255 | ds2.B2.veb.recall | 0,930 | 0,937 | 0.9367298332815572 | changed | configuration 24, mean of 3 seed(s) |
| III-0256 | ds2.B2.veb.ppv | 0,701 | 0,746 | 0.7455614131828704 | changed | configuration 24, mean of 3 seed(s) |
| III-0257 | ds2.B2.n.f1 | 0,953 | 0,957 | 0.957184513519871 | changed | configuration 24, mean of 3 seed(s) |
| III-0258 | ds2.Q1.macro | 0,615 | 0,660 | 0.6597125906783557 | changed | configuration 6, mean of 3 seed(s) |
| III-0259 | ds2.Q1.sveb.f1 | 0,092 | 0,121 | 0.12114478979484311 | changed | configuration 6, mean of 3 seed(s) |
| III-0260 | ds2.Q1.sveb.recall | 0,080 | 0,085 | 0.08492106695699507 | changed | configuration 6, mean of 3 seed(s) |
| III-0261 | ds2.Q1.sveb.ppv | 0,109 | 0,211 | 0.21129905006276348 | changed | configuration 6, mean of 3 seed(s) |
| III-0262 | ds2.Q1.sveb.auc | 0,679 | 0,540 | 0.539923275424677 | changed | configuration 6, mean of 3 seed(s) |
| III-0263 | ds2.Q1.veb.f1 | 0,798 | 0,889 | 0.8886552952431596 | changed | configuration 6, mean of 3 seed(s) |
| III-0264 | ds2.Q1.veb.recall | 0,916 | 0,845 | 0.8445687066376721 | changed | configuration 6, mean of 3 seed(s) |
| III-0265 | ds2.Q1.veb.ppv | 0,707 | 0,938 | 0.9378242040648591 | changed | configuration 6, mean of 3 seed(s) |
| III-0266 | ds2.Q1.n.f1 | 0,955 | 0,969 | 0.9693376869970645 | changed | configuration 6, mean of 3 seed(s) |
| III-0267 | ds2.Q2.macro | 0,607 | 0,668 | 0.6676028960150097 | changed | configuration 6, mean of 3 seed(s) |
| III-0268 | ds2.Q2.sveb.f1 | 0,088 | 0,132 | 0.13233280413272588 | changed | configuration 6, mean of 3 seed(s) |
| III-0269 | ds2.Q2.sveb.recall | 0,076 | 0,093 | 0.09326800943567408 | changed | configuration 6, mean of 3 seed(s) |
| III-0270 | ds2.Q2.sveb.ppv | 0,105 | 0,228 | 0.2280350670601651 | changed | configuration 6, mean of 3 seed(s) |
| III-0271 | ds2.Q2.sveb.auc | 0,679 | 0,480 | 0.4801356207446736 | changed | configuration 6, mean of 3 seed(s) |
| III-0272 | ds2.Q2.veb.f1 | 0,779 | 0,900 | 0.9004199389868225 | changed | configuration 6, mean of 3 seed(s) |
| III-0273 | ds2.Q2.veb.recall | 0,912 | 0,858 | 0.8581339960650305 | changed | configuration 6, mean of 3 seed(s) |
| III-0274 | ds2.Q2.veb.ppv | 0,679 | 0,947 | 0.9471047189240486 | changed | configuration 6, mean of 3 seed(s) |
| III-0275 | ds2.Q2.n.f1 | 0,953 | 0,970 | 0.9700559449254803 | changed | configuration 6, mean of 3 seed(s) |
| III-0276 | ds2.P1.macro | 0,617 | 0,632 | 0.6315968835475037 | changed | configuration 11, mean of 3 seed(s) |
| III-0277 | ds2.P1.sveb.f1 | 0,092 | 0,082 | 0.08201116714148243 | changed | configuration 11, mean of 3 seed(s) |
| III-0278 | ds2.P1.sveb.recall | 0,081 | 0,072 | 0.0722191979677009 | changed | configuration 11, mean of 3 seed(s) |
| III-0279 | ds2.P1.sveb.ppv | 0,107 | 0,095 | 0.09491469800982537 | changed | configuration 11, mean of 3 seed(s) |
| III-0280 | ds2.P1.sveb.auc | 0,720 | 0,679 | 0.679127317009474 | changed | configuration 11, mean of 3 seed(s) |
| III-0281 | ds2.P1.veb.f1 | 0,806 | 0,855 | 0.8551073689633683 | changed | configuration 11, mean of 3 seed(s) |
| III-0282 | ds2.P1.veb.recall | 0,939 | 0,934 | 0.933933933933934 | changed | configuration 11, mean of 3 seed(s) |
| III-0283 | ds2.P1.veb.ppv | 0,706 | 0,790 | 0.7895027852069099 | changed | configuration 11, mean of 3 seed(s) |
| III-0284 | ds2.P1.n.f1 | 0,953 | 0,958 | 0.9576721145376602 | changed | configuration 11, mean of 3 seed(s) |
| III-0285 | ds2.P2.macro | 0,615 | 0,629 | 0.6287041438453644 | changed | configuration 11, mean of 3 seed(s) |
| III-0286 | ds2.P2.sveb.f1 | 0,090 | 0,080 | 0.08029886606425307 | changed | configuration 11, mean of 3 seed(s) |
| III-0287 | ds2.P2.sveb.recall | 0,080 | 0,071 | 0.07058610052622023 | changed | configuration 11, mean of 3 seed(s) |
| III-0288 | ds2.P2.sveb.ppv | 0,104 | 0,093 | 0.09338369108018622 | changed | configuration 11, mean of 3 seed(s) |
| III-0289 | ds2.P2.sveb.auc | 0,718 | 0,683 | 0.6829054119976649 | changed | configuration 11, mean of 3 seed(s) |
| III-0290 | ds2.P2.veb.f1 | 0,803 | 0,849 | 0.8488528766584665 | changed | configuration 11, mean of 3 seed(s) |
| III-0291 | ds2.P2.veb.recall | 0,936 | 0,937 | 0.9371440405923165 | changed | configuration 11, mean of 3 seed(s) |
| III-0292 | ds2.P2.veb.ppv | 0,703 | 0,776 | 0.7762606000319593 | changed | configuration 11, mean of 3 seed(s) |
| III-0293 | ds2.P2.n.f1 | 0,953 | 0,957 | 0.9569606888133736 | changed | configuration 11, mean of 3 seed(s) |
| III-0294 | ds2.M1.macro | 0,674 | 0,664 | 0.6639795316727127 | changed | configuration 11, mean of 3 seed(s) |
| III-0295 | ds2.M1.sveb.f1 | 0,160 | 0,135 | 0.13541314258996628 | changed | configuration 11, mean of 3 seed(s) |
| III-0296 | ds2.M1.sveb.recall | 0,142 | 0,118 | 0.11849029214298669 | changed | configuration 11, mean of 3 seed(s) |
| III-0297 | ds2.M1.sveb.ppv | 0,183 | 0,158 | 0.15832330886529808 | changed | configuration 11, mean of 3 seed(s) |
| III-0298 | ds2.M1.sveb.auc | 0,497 | 0,500 | 0.5003161935087058 | changed | configuration 11, mean of 3 seed(s) |
| III-0299 | ds2.M1.veb.f1 | 0,897 | 0,891 | 0.8905810820996823 | changed | configuration 11, mean of 3 seed(s) |
| III-0300 | ds2.M1.veb.recall | 0,877 | 0,874 | 0.8736667702184944 | changed | configuration 11, mean of 3 seed(s) |
| III-0301 | ds2.M1.veb.ppv | 0,917 | 0,908 | 0.9081664772942402 | changed | configuration 11, mean of 3 seed(s) |
| III-0302 | ds2.M1.n.f1 | 0,966 | 0,966 | 0.9659443703284892 |  | configuration 11, mean of 3 seed(s) |
| III-0303 | ds2.M2.macro | 0,644 | 0,676 | 0.6762126101677334 | changed | configuration 11, mean of 3 seed(s) |
| III-0304 | ds2.M2.sveb.f1 | 0,086 | 0,173 | 0.1734122661162395 | changed | configuration 11, mean of 3 seed(s) |
| III-0305 | ds2.M2.sveb.recall | 0,085 | 0,159 | 0.15877336236617673 | changed | configuration 11, mean of 3 seed(s) |
| III-0306 | ds2.M2.sveb.ppv | 0,092 | 0,191 | 0.19131329260359886 | changed | configuration 11, mean of 3 seed(s) |
| III-0307 | ds2.M2.sveb.auc | 0,638 | 0,520 | 0.519742664407188 | changed | configuration 11, mean of 3 seed(s) |
| III-0308 | ds2.M2.veb.f1 | 0,891 | 0,890 | 0.8895729709209109 | changed | configuration 11, mean of 3 seed(s) |
| III-0309 | ds2.M2.veb.recall | 0,880 | 0,872 | 0.8722170446308377 | changed | configuration 11, mean of 3 seed(s) |
| III-0310 | ds2.M2.veb.ppv | 0,901 | 0,908 | 0.9080545248770608 | changed | configuration 11, mean of 3 seed(s) |
| III-0311 | ds2.M2.n.f1 | 0,957 | 0,966 | 0.9656525934660495 | changed | configuration 11, mean of 3 seed(s) |
| III-0312 | ds2.sveb.count | 1.837 | 1.837 | 1837 |  |  |
| III-0313 | counts.A1.tp | 156 | 134 | 134.0 | changed | per seed: 134 |
| III-0314 | counts.A1.fp | 910 | 786 | 786.0 | changed | per seed: 786 |
| III-0315 | counts.A1.fpN | 773 | 693 | 693.0 | changed | per seed: 693 |
| III-0316 | counts.A1.fpVEB | 137 | 93 | 93.0 | changed | per seed: 93 |
| III-0317 | counts.B1.tp | 152 | 166 | 166.0 | changed | per seed: 165, 170, 163 |
| III-0318 | counts.B1.fp | 1.185 | 1.101 | 1100.6666666666667 | changed | per seed: 1099, 1152, 1051 |
| III-0319 | counts.B1.fpN | 1.093 | 1.033 | 1032.6666666666667 | changed | per seed: 1046, 1075, 977 |
| III-0320 | counts.B1.fpVEB | 92 | 68 | 68.0 | changed | per seed: 53, 77, 74 |
| III-0321 | counts.B2.tp | 151 | 166 | 165.66666666666666 | changed | per seed: 162, 173, 162 |
| III-0322 | counts.B2.fp | 1.209 | 1.104 | 1103.6666666666667 | changed | per seed: 1119, 1158, 1034 |
| III-0323 | counts.B2.fpN | 1.117 | 1.036 | 1035.6666666666667 | changed | per seed: 1059, 1086, 962 |
| III-0324 | counts.B2.fpVEB | 92 | 68 | 68.0 | changed | per seed: 60, 72, 72 |
| III-0325 | counts.Q1.tp | 147 | 156 | 156.0 | changed | per seed: 154, 165, 149 |
| III-0326 | counts.Q1.fp | 1.204 | 583 | 582.6666666666666 | changed | per seed: 570, 573, 605 |
| III-0327 | counts.Q1.fpN | 1.108 | 516 | 516.0 | changed | per seed: 508, 489, 551 |
| III-0328 | counts.Q1.fpVEB | 96 | 67 | 66.66666666666667 | changed | per seed: 62, 84, 54 |
| III-0329 | counts.Q2.tp | 139 | 171 | 171.33333333333334 | changed | per seed: 179, 196, 139 |
| III-0330 | counts.Q2.fp | 1.184 | 577 | 577.0 | changed | per seed: 598, 573, 560 |
| III-0331 | counts.Q2.fpN | 1.086 | 525 | 525.0 | changed | per seed: 546, 516, 513 |
| III-0332 | counts.Q2.fpVEB | 98 | 52 | 52.0 | changed | per seed: 52, 57, 47 |
| III-0333 | counts.P1.tp | 148 | 133 | 132.66666666666666 | changed | per seed: 125, 135, 138 |
| III-0334 | counts.P1.fp | 1.233 | 1.266 | 1266.0 | changed | per seed: 1258, 1316, 1224 |
| III-0335 | counts.P1.fpN | 1.153 | 1.186 | 1185.6666666666667 | changed | per seed: 1187, 1239, 1131 |
| III-0336 | counts.P1.fpVEB | 81 | 80 | 80.33333333333333 | changed | per seed: 71, 77, 93 |
| III-0337 | counts.P2.tp | 147 | 130 | 129.66666666666666 | changed | per seed: 125, 129, 135 |
| III-0338 | counts.P2.fp | 1.266 | 1.267 | 1266.6666666666667 | changed | per seed: 1202, 1414, 1184 |
| III-0339 | counts.P2.fpN | 1.183 | 1.190 | 1190.0 | changed | per seed: 1136, 1339, 1095 |
| III-0340 | counts.P2.fpVEB | 83 | 77 | 76.66666666666667 | changed | per seed: 66, 75, 89 |
| III-0341 | counts.M1.tp | 260 | 218 | 217.66666666666666 | changed | per seed: 206, 236, 211 |
| III-0342 | counts.M1.fp | 1.164 | 1.160 | 1159.6666666666667 | changed | per seed: 1053, 1188, 1238 |
| III-0343 | counts.M1.fpN | 1.068 | 1.052 | 1052.3333333333333 | changed | per seed: 942, 1063, 1152 |
| III-0344 | counts.M1.fpVEB | 96 | 107 | 107.33333333333333 | changed | per seed: 111, 125, 86 |
| III-0345 | counts.M2.tp | 156 | 292 | 291.6666666666667 | changed | per seed: 360, 311, 204 |
| III-0346 | counts.M2.fp | 1.540 | 1.241 | 1240.6666666666667 | changed | per seed: 1227, 1112, 1383 |
| III-0347 | counts.M2.fpN | 1.438 | 1.142 | 1142.0 | changed | per seed: 1116, 1012, 1298 |
| III-0348 | counts.M2.fpVEB | 102 | 99 | 98.66666666666667 | changed | per seed: 111, 100, 85 |

## Comparing the per-beat models · 4.4

| Identifier | Key | Thesis now | New | Full precision | | Note |
|---|---|---|---|---|---|---|
| III-0349 | cv.B1-A1.macro.delta | +0,055 | +0,062 | 0.061889981532310255 | changed | B1 c24 - A1 c6, 12 runs; SE = s_d x sqrt(1/12 + 0.3357); t(11) = 2.201 |
| III-0350 | cv.B1-A1.macro.ci · lower | +0,005 | -0,019 | -0.01858649773890398 | changed | B1 c24 - A1 c6, 12 runs; SE = s_d x sqrt(1/12 + 0.3357); t(11) = 2.201 |
| III-0351 | cv.B1-A1.macro.ci · upper | +0,105 | +0,142 | 0.1423664608035245 | changed | B1 c24 - A1 c6, 12 runs; SE = s_d x sqrt(1/12 + 0.3357); t(11) = 2.201 |
| III-0352 | cv.B1-A1.macro.p | 0,035 | 0,119 | 0.11861726950108958 | changed | B1 c24 - A1 c6, 12 runs; SE = s_d x sqrt(1/12 + 0.3357); t(11) = 2.201; t = 1.693 |
| III-0353 | cv.B1-A1.sveb.delta | +0,043 | +0,071 | 0.0710676102545413 | changed | B1 c24 - A1 c6, 12 runs; SE = s_d x sqrt(1/12 + 0.3357); t(11) = 2.201 |
| III-0354 | cv.B1-A1.sveb.ci · lower | -0,095 | -0,066 | -0.06628599539753614 | changed | B1 c24 - A1 c6, 12 runs; SE = s_d x sqrt(1/12 + 0.3357); t(11) = 2.201 |
| III-0355 | cv.B1-A1.sveb.ci · upper | +0,182 | +0,208 | 0.20842121590661872 | changed | B1 c24 - A1 c6, 12 runs; SE = s_d x sqrt(1/12 + 0.3357); t(11) = 2.201 |
| III-0356 | cv.B1-A1.sveb.p | 0,51 | 0,28 | 0.2789788499778537 | changed | B1 c24 - A1 c6, 12 runs; SE = s_d x sqrt(1/12 + 0.3357); t(11) = 2.201; t = 1.139 |
| III-0357 | cv.A1.6.veb | 0,567 | 0,619 | 0.6189955516291773 | changed | rank 1: configuration 6; the thesis has configuration 11 here |
| III-0358 | cv.B1.24.veb | 0,676 | 0,710 | 0.7099798077279357 | changed | rank 1: configuration 24; the thesis has configuration 11 here |
| III-0359 | cv.B1-A1.veb.delta | +0,109 | +0,091 | 0.09098425609875845 | changed | B1 c24 - A1 c6, 12 runs; SE = s_d x sqrt(1/12 + 0.3357); t(11) = 2.201 |
| III-0360 | cv.B1-A1.veb.ci · lower | -0,039 | -0,042 | -0.04223977115103984 | changed | B1 c24 - A1 c6, 12 runs; SE = s_d x sqrt(1/12 + 0.3357); t(11) = 2.201 |
| III-0361 | cv.B1-A1.veb.ci · upper | +0,258 | +0,224 | 0.22420828334855675 | changed | B1 c24 - A1 c6, 12 runs; SE = s_d x sqrt(1/12 + 0.3357); t(11) = 2.201 |
| III-0362 | cv.B1-A1.veb.p | 0,13 | 0,16 | 0.16095670303701276 | changed | B1 c24 - A1 c6, 12 runs; SE = s_d x sqrt(1/12 + 0.3357); t(11) = 2.201; t = 1.503 |
| III-0363 | cv.A1.6.n | 0,942 | 0,937 | 0.9369342003176735 | changed | rank 1: configuration 6; the thesis has configuration 11 here |
| III-0364 | cv.B1.24.n | 0,954 | 0,961 | 0.9605522785613045 | changed | rank 1: configuration 24; the thesis has configuration 11 here |
| III-0365 | cv.B1-A1.n.delta | +0,012 | +0,024 | 0.023618078243630946 | changed | B1 c24 - A1 c6, 12 runs; SE = s_d x sqrt(1/12 + 0.3357); t(11) = 2.201 |
| III-0366 | cv.B1-A1.n.ci · lower | -0,003 | -0,031 | -0.03064078865298991 | changed | B1 c24 - A1 c6, 12 runs; SE = s_d x sqrt(1/12 + 0.3357); t(11) = 2.201 |
| III-0367 | cv.B1-A1.n.ci · upper | +0,027 | +0,078 | 0.0778769451402518 | changed | B1 c24 - A1 c6, 12 runs; SE = s_d x sqrt(1/12 + 0.3357); t(11) = 2.201 |
| III-0368 | cv.B1-A1.n.p | 0,106 | 0,359 | 0.3586183574559203 | changed | B1 c24 - A1 c6, 12 runs; SE = s_d x sqrt(1/12 + 0.3357); t(11) = 2.201; t = 0.958 |
| III-0369 | ds2.B1-A1.macro | +0,008 | -0,003 | -0.0030571743229910187 | changed | 0.6279 - 0.6309 |
| III-0370 | ds2.B1-A1.veb | +0,036 | -0,012 | -0.012258485892484683 | changed | 0.8204 - 0.8327 |
| III-0371 | ds2.B1-A1.auc | +0,050 | +0,175 | 0.174665278907769 | changed | 0.6707 - 0.4961 |
| III-0372 | ds2.B1-A1.sveb | -0,012 | +0,010 | 0.00975838892657363 | changed | 0.1070 - 0.0972 |
| III-0373 | ds2.B1-A1.sveb.ci · lower | -0,063 | -0,091 | -0.09057616835211929 | changed | 20,000 record-level resamples of the 22 records (DS2) |
| III-0374 | ds2.B1-A1.sveb.ci · upper | +0,009 | +0,121 | 0.12084565325782168 | changed | 20,000 record-level resamples of the 22 records (DS2) |
| III-0375 | ds2.B1-A1.sveb.positive | 18 | 64 | 64.075 | changed | 20,000 record-level resamples of the 22 records (DS2); share with difference > 0 |
| III-0376 | cv.Q1-A1.macro | +0,050 | +0,050 | 0.049666126069310174 |  | Q1 c6 - A1 c6, 12 runs; SE = s_d x sqrt(1/12 + 0.3357); t(11) = 2.201 |
| III-0377 | cv.Q1-A1.veb | +0,102 | +0,131 | 0.13123020617482883 | changed | Q1 c6 - A1 c6, 12 runs; SE = s_d x sqrt(1/12 + 0.3357); t(11) = 2.201 |
| III-0378 | cv.Q1-A1.sveb | +0,036 | -0,012 | -0.011526080004976376 | changed | Q1 c6 - A1 c6, 12 runs; SE = s_d x sqrt(1/12 + 0.3357); t(11) = 2.201 |
| III-0379 | cv.Q1-A1.sveb.ci · lower | -0,100 | -0,167 | -0.16655472366782628 | changed | Q1 c6 - A1 c6, 12 runs; SE = s_d x sqrt(1/12 + 0.3357); t(11) = 2.201 |
| III-0380 | cv.Q1-A1.sveb.ci · upper | +0,172 | +0,144 | 0.14350256365787353 | changed | Q1 c6 - A1 c6, 12 runs; SE = s_d x sqrt(1/12 + 0.3357); t(11) = 2.201 |
| III-0381 | ds2.Q1-A1.macro | +0,006 | +0,029 | 0.028797557012721686 | changed | 0.6597 - 0.6309 |
| III-0382 | ds2.Q1-A1.veb | +0,032 | +0,056 | 0.05594852832586639 | changed | 0.8887 - 0.8327 |
| III-0383 | ds2.Q1-A1.auc | +0,034 | +0,044 | 0.04386158736505169 | changed | 0.5399 - 0.4961 |
| III-0384 | ds2.Q1-A1.sveb | -0,015 | +0,024 | 0.02393768061820191 | changed | 0.1211 - 0.0972 |
| III-0385 | ds2.Q1-A1.sveb.positive | 16 | 100 | 99.54499999999999 | changed | 20,000 record-level resamples of the 22 records (DS2); share with difference > 0 |
| III-0386 | ds2.Q1-A1.sveb.ci · lower | -0,064 | +0,003 | 0.0025297007047890945 | changed | 20,000 record-level resamples of the 22 records (DS2) |
| III-0387 | ds2.Q1-A1.sveb.ci · upper | +0,011 | +0,114 | 0.11399960178267368 | changed | 20,000 record-level resamples of the 22 records (DS2) |
| III-0388 | cv.Q1-B1.macro | -0,005 | -0,012 | -0.012223855463000075 | changed | Q1 c6 - B1 c24, 12 runs; SE = s_d x sqrt(1/12 + 0.3357); t(11) = 2.201 |
| III-0389 | cv.Q1-B1.veb | -0,007 | +0,040 | 0.04024595007607037 | changed | Q1 c6 - B1 c24, 12 runs; SE = s_d x sqrt(1/12 + 0.3357); t(11) = 2.201 |
| III-0390 | cv.Q1-B1.sveb | -0,007 | -0,083 | -0.08259369025951767 | changed | Q1 c6 - B1 c24, 12 runs; SE = s_d x sqrt(1/12 + 0.3357); t(11) = 2.201 |
| III-0391 | cv.Q1-B1.sveb.ci · lower | -0,050 | -0,290 | -0.290360657145914 | changed | Q1 c6 - B1 c24, 12 runs; SE = s_d x sqrt(1/12 + 0.3357); t(11) = 2.201 |
| III-0392 | cv.Q1-B1.sveb.ci · upper | +0,036 | +0,125 | 0.12517327662687866 | changed | Q1 c6 - B1 c24, 12 runs; SE = s_d x sqrt(1/12 + 0.3357); t(11) = 2.201 |
| III-0393 | ds2.Q1-B1.macro | -0,002 | +0,032 | 0.031854731335712705 | changed | 0.6597 - 0.6279 |
| III-0394 | ds2.Q1-B1.veb | -0,004 | +0,068 | 0.06820701421835107 | changed | 0.8887 - 0.8204 |
| III-0395 | ds2.Q1-B1.auc | -0,016 | -0,131 | -0.13080369154271732 | changed | 0.5399 - 0.6707 |
| III-0396 | ds2.Q1-B1.sveb | -0,004 | +0,014 | 0.014179291691628279 | changed | 0.1211 - 0.1070 |
| III-0397 | ds2.Q1-B1.sveb.positive | 32 | 69 | 68.975 | changed | 20,000 record-level resamples of the 22 records (DS2); share with difference > 0 |
| III-0398 | ds2.Q1-B1.sveb.ci · lower | -0,018 | -0,061 | -0.06090365567227848 | changed | 20,000 record-level resamples of the 22 records (DS2) |
| III-0399 | ds2.Q1-B1.sveb.ci · upper | +0,012 | +0,169 | 0.16904699091585987 | changed | 20,000 record-level resamples of the 22 records (DS2) |

## Streaming against per beat on all of DS2 · 4.5

| Identifier | Key | Thesis now | New | Full precision | | Note |
|---|---|---|---|---|---|---|
| III-0400 | full.P1-B1.delta | -0,004 | -0,025 | -0.0249543309617324 | changed |  |
| III-0401 | full.P1-B1.ci · lower | -0,017 | -0,094 | -0.0935873927749745 | changed | 20,000 record-level resamples of the 22 records (DS2) |
| III-0402 | full.P1-B1.ci · upper | +0,002 | -0,002 | -0.0021478585711096755 | changed | 20,000 record-level resamples of the 22 records (DS2) |
| III-0403 | full.P1-B1.positive | 10% | 1% | 0.54 | changed | 20,000 record-level resamples of the 22 records (DS2); share with difference > 0 |
| III-0404 | full.P1-B1.leaveOneOut · value | -0,009 | -0,049 | -0.048924262576984595 | changed | without record 232 |
| III-0405 | full.P1-B1.leaveOneOut · record | 232 | 232 | 232 |  |  |
| III-0406 | full.M1-Q1.delta | +0,068 | +0,014 | 0.014268352795123174 | changed |  |
| III-0407 | full.M1-Q1.ci · lower | +0,014 | -0,142 | -0.14183620607226746 | changed | 20,000 record-level resamples of the 22 records (DS2) |
| III-0408 | full.M1-Q1.ci · upper | +0,113 | +0,052 | 0.052366027718613685 | changed | 20,000 record-level resamples of the 22 records (DS2) |
| III-0409 | full.M1-Q1.positive | 99,2% | 63,4% | 63.449999999999996 | changed | 20,000 record-level resamples of the 22 records (DS2); share with difference > 0 |
| III-0410 | full.M1-Q1.leaveOneOut · value | +0,050 | -0,059 | -0.058518176672153116 | changed | without record 232 |
| III-0411 | full.P2-B2.delta | -0,004 | -0,027 | -0.026352754644374587 | changed | difference of the two values rounded as printed |
| III-0412 | full.P2-B2.ci · lower | -0,014 | -0,100 | -0.10008494106906164 | changed | 20,000 record-level resamples of the 22 records (DS2) |
| III-0413 | full.P2-B2.ci · upper | +0,006 | -0,002 | -0.0017486457632046911 | changed | 20,000 record-level resamples of the 22 records (DS2) |
| III-0414 | full.P2-B2.positive | 19% | 1% | 1.035 | changed | 20,000 record-level resamples of the 22 records (DS2); share with difference > 0 |
| III-0415 | full.P2-B2.leaveOneOut · value | -0,009 | -0,051 | -0.05123081917785863 | changed | without record 232 |
| III-0416 | full.M2-Q2.delta | -0,002 | +0,041 | 0.041079461983513615 | changed |  |
| III-0417 | full.M2-Q2.ci · lower | -0,022 | -0,165 | -0.16481483754306572 | changed | 20,000 record-level resamples of the 22 records (DS2) |
| III-0418 | full.M2-Q2.ci · upper | +0,018 | +0,106 | 0.10579256965356168 | changed | 20,000 record-level resamples of the 22 records (DS2) |
| III-0419 | full.M2-Q2.positive | 42,1% | 67,3% | 67.255 | changed | 20,000 record-level resamples of the 22 records (DS2); share with difference > 0 |
| III-0420 | full.M2-Q2.leaveOneOut · value | -0,012 | -0,078 | -0.07825504874238498 | changed | without record 232 |
| III-0421 | full.M1-B1.delta | +0,064 | +0,028 | 0.028447644486751453 | changed |  |
| III-0422 | full.M1-B1.ci · lower | +0,019 | -0,048 | -0.04829354709179165 | changed | 20,000 record-level resamples of the 22 records (DS2) |
| III-0423 | full.M1-B1.ci · upper | +0,093 | +0,048 | 0.048420361533918155 | changed | 20,000 record-level resamples of the 22 records (DS2) |
| III-0424 | full.M1-B1.positive | 99,5% | 85,5% | 85.495 | changed | 20,000 record-level resamples of the 22 records (DS2); share with difference > 0 |
| III-0425 | full.M1-B1.leaveOneOut · value | +0,051 | +0,010 | 0.010212422384772546 | changed | without record 232 |
| III-0426 | full.M1-B1.leaveOneOut · record | khóa record.M1-B1.influential | 232 | 232 |  | the thesis prints the key record.M1-B1.influential here |
| III-0427 | full.M1-P1.delta | +0,068 | +0,053 | 0.05340197544848385 | changed |  |
| III-0428 | full.M1-P1.ci · lower | +0,027 | +0,012 | 0.011536083542669178 | changed | 20,000 record-level resamples of the 22 records (DS2) |
| III-0429 | full.M1-P1.ci · upper | +0,099 | +0,089 | 0.08879340794618838 | changed | 20,000 record-level resamples of the 22 records (DS2) |
| III-0430 | full.M1-P1.positive | 99,8% | 98,6% | 98.64500000000001 | changed | 20,000 record-level resamples of the 22 records (DS2); share with difference > 0 |
| III-0431 | full.M1-P1.leaveOneOut · value | +0,056 | +0,041 | 0.04119853194148137 | changed | without record 222 |
| III-0432 | full.M1-P1.leaveOneOut · record | 222 | 222 | 222 |  |  |
| III-0433 | full.M1-A1.delta | +0,052 | +0,038 | 0.03820603341332508 | changed |  |
| III-0434 | full.M1-A1.ci · lower | -0,009 | -0,061 | -0.060545691219995486 | changed | 20,000 record-level resamples of the 22 records (DS2) |
| III-0435 | full.M1-A1.ci · upper | +0,079 | +0,090 | 0.08960830566590211 | changed | 20,000 record-level resamples of the 22 records (DS2) |
| III-0436 | full.M1-A1.positive | 94,7% | 85,1% | 85.14500000000001 | changed | 20,000 record-level resamples of the 22 records (DS2); share with difference > 0 |
| III-0437 | full.M1-A1.leaveOneOut · value | +0,022 | +0,007 | 0.007391476251952828 | changed | without record 232 |
| III-0438 | full.M1-A1.leaveOneOut · record | 232 | 232 | 232 |  |  |
| III-0439 | full.M1-B1.delta.seeds · lower | +0,060 | +0,022 | 0.021573402292893396 | changed | per seed: 2026 +0.0267, 69 +0.0371, 420 +0.0216 |
| III-0440 | full.M1-B1.delta.seeds · upper | +0,066 | +0,037 | 0.037111880513699985 | changed | per seed: 2026 +0.0267, 69 +0.0371, 420 +0.0216 |
| III-0441 | full.interaction | +0,072 | +0,039 | 0.03922268375685557 | changed | (M1 - Q1) - (P1 - B1), seed means |
| III-0442 | full.interaction.ci · lower | +0,018 | -0,109 | -0.1088917747033832 | changed | 20,000 record-level resamples of the 22 records (DS2) |
| III-0443 | full.interaction.ci · upper | +0,119 | +0,097 | 0.09743048863292637 | changed | 20,000 record-level resamples of the 22 records (DS2) |
| III-0444 | full.interaction.positive | 99,3% | 79,9% | 79.925 | changed | 20,000 record-level resamples of the 22 records (DS2); share with difference > 0 |

## From 30 s on, and the refit readouts · 4.5

| Identifier | Key | Thesis now | New | Full precision | | Note |
|---|---|---|---|---|---|---|
| III-0445 | warm.A1 | 0,108 | 0,098 | 0.0976146788990825 | changed | DS1, scored on beats from 30 s |
| III-0446 | warm.B1 | 0,096 | 0,107 | 0.10748734951512977 | changed | DS1, scored on beats from 30 s |
| III-0447 | warm.B2 | 0,096 | 0,107 | 0.10714543080975236 | changed | DS1, scored on beats from 30 s |
| III-0448 | warm.Q1 | 0,094 | 0,122 | 0.1217442400143378 | changed | DS1, scored on beats from 30 s |
| III-0449 | warm.Q2 | 0,089 | 0,133 | 0.13314636505494123 | changed | DS1, scored on beats from 30 s |
| III-0450 | warm.P1 | 0,098 | 0,086 | 0.08639416384347277 | changed | DS1-from30s, scored on beats from 30 s |
| III-0451 | warm.P2 | 0,098 | 0,087 | 0.08712824292458181 | changed | DS1-from30s, scored on beats from 30 s |
| III-0452 | warm.M1 | 0,226 | 0,215 | 0.21547874620475568 | changed | DS1-from30s, scored on beats from 30 s |
| III-0453 | warm.M2 | 0,087 | 0,211 | 0.2114005287246793 | changed | DS1-from30s, scored on beats from 30 s |
| III-0454 | warm.P1-B1.delta | +0,002 | -0,021 | -0.021093185671656994 | changed | difference of the two values rounded as printed |
| III-0455 | warm.P1-B1.ci · lower | -0,010 | -0,085 | -0.0854777874068973 | changed | 20,000 record-level resamples of the 22 records (DS2-warm) |
| III-0456 | warm.P1-B1.ci · upper | +0,015 | -0,001 | -0.0013120120031433367 | changed | 20,000 record-level resamples of the 22 records (DS2-warm) |
| III-0457 | warm.P1-B1.positive | 61,2% | 0,8% | 0.835 | changed | 20,000 record-level resamples of the 22 records (DS2-warm); share with difference > 0 |
| III-0458 | warm.P1-B1.leaveOneOut · value | -0,004 | -0,048 | -0.047527964385477545 | changed | without record 232 |
| III-0459 | warm.M1-Q1.delta | +0,132 | +0,094 | 0.09373450619041789 | changed |  |
| III-0460 | warm.M1-Q1.ci · lower | +0,022 | -0,131 | -0.13116744547643658 | changed | 20,000 record-level resamples of the 22 records (DS2-warm) |
| III-0461 | warm.M1-Q1.ci · upper | +0,188 | +0,171 | 0.1707902700366016 | changed | 20,000 record-level resamples of the 22 records (DS2-warm) |
| III-0462 | warm.M1-Q1.positive | 99,5% | 73,4% | 73.405 | changed | 20,000 record-level resamples of the 22 records (DS2-warm); share with difference > 0 |
| III-0463 | warm.M1-Q1.leaveOneOut · value | +0,066 | -0,038 | -0.03842519157687954 | changed | without record 232 |
| III-0464 | warm.P2-B2.delta | +0,002 | -0,020 | -0.020017187885170554 | changed | difference of the two values rounded as printed |
| III-0465 | warm.P2-B2.ci · lower | -0,011 | -0,090 | -0.08981344830885227 | changed | 20,000 record-level resamples of the 22 records (DS2-warm) |
| III-0466 | warm.P2-B2.ci · upper | +0,014 | -0,001 | -0.0005703414040330892 | changed | 20,000 record-level resamples of the 22 records (DS2-warm) |
| III-0467 | warm.P2-B2.positive | 61,0% | 1,8% | 1.79 | changed | 20,000 record-level resamples of the 22 records (DS2-warm); share with difference > 0 |
| III-0468 | warm.P2-B2.leaveOneOut · value | -0,005 | -0,046 | -0.04597425462623586 | changed | without record 232 |
| III-0469 | warm.M2-Q2.delta | -0,002 | +0,078 | 0.07825416366973806 | changed |  |
| III-0470 | warm.M2-Q2.ci · lower | -0,014 | -0,160 | -0.1595751480624286 | changed | 20,000 record-level resamples of the 22 records (DS2-warm) |
| III-0471 | warm.M2-Q2.ci · upper | +0,012 | +0,169 | 0.16925652745251119 | changed | 20,000 record-level resamples of the 22 records (DS2-warm) |
| III-0472 | warm.M2-Q2.positive | 38,2% | 67,9% | 67.88 | changed | 20,000 record-level resamples of the 22 records (DS2-warm); share with difference > 0 |
| III-0473 | warm.M2-Q2.leaveOneOut · value | -0,011 | -0,073 | -0.07325800523199857 | changed | without record 232 |
| III-0474 | warm.M1-B1.delta | +0,131 | +0,108 | 0.10799139668962592 | changed |  |
| III-0475 | warm.M1-B1.ci · lower | +0,020 | -0,029 | -0.028581875787058172 | changed | 20,000 record-level resamples of the 22 records (DS2-warm) |
| III-0476 | warm.M1-B1.ci · upper | +0,180 | +0,169 | 0.16899230326088746 | changed | 20,000 record-level resamples of the 22 records (DS2-warm) |
| III-0477 | warm.M1-B1.positive | 99,5% | 92,3% | 92.32000000000001 | changed | 20,000 record-level resamples of the 22 records (DS2-warm); share with difference > 0 |
| III-0478 | warm.M1-B1.leaveOneOut · value | +0,068 | +0,030 | 0.029831731923348814 | changed | without record 232 |
| III-0479 | warm.M1-B1.leaveOneOut · record | 232 | 232 | 232 |  |  |
| III-0480 | warm.M1-P1.delta | +0,128 | +0,129 | 0.1290845823612829 | changed |  |
| III-0481 | warm.M1-P1.ci · lower | +0,031 | +0,029 | 0.02949774861271185 | changed | 20,000 record-level resamples of the 22 records (DS2-warm) |
| III-0482 | warm.M1-P1.ci · upper | +0,177 | +0,176 | 0.1755236997026234 | changed | 20,000 record-level resamples of the 22 records (DS2-warm) |
| III-0483 | warm.M1-P1.positive | 99,9% | 99,8% | 99.825 | changed | 20,000 record-level resamples of the 22 records (DS2-warm); share with difference > 0 |
| III-0484 | warm.M1-P1.leaveOneOut · value | +0,070 | +0,077 | 0.07735969630882636 | changed | without record 232 |
| III-0485 | warm.M1-P1.leaveOneOut · record | 232 | 232 | 232 |  |  |
| III-0486 | warm.M1-A1.delta | +0,118 | +0,118 | 0.11786406730567318 |  |  |
| III-0487 | warm.M1-A1.ci · lower | -0,006 | -0,047 | -0.047081850841744134 | changed | 20,000 record-level resamples of the 22 records (DS2-warm) |
| III-0488 | warm.M1-A1.ci · upper | +0,180 | +0,183 | 0.1830590657144815 | changed | 20,000 record-level resamples of the 22 records (DS2-warm) |
| III-0489 | warm.M1-A1.positive | 96,3% | 90,5% | 90.46 | changed | 20,000 record-level resamples of the 22 records (DS2-warm); share with difference > 0 |
| III-0490 | warm.M1-A1.leaveOneOut · value | +0,031 | +0,027 | 0.027072459694079343 | changed | without record 232 |
| III-0491 | warm.M1-A1.leaveOneOut · record | 232 | 232 | 232 |  |  |
| III-0492 | warm.refit.extraTP | 119 | 142 | 141.66666666666669 | changed | TP 214.0 -> 355.7 (seed means) |
| III-0493 | warm.refit.extraTP232 | 113 | 123 | 123.33333333333331 | changed | record 232: TP 36.3 -> 159.7 |
| III-0494 | warm.drop232.oldF1 | 0,228 | 0,201 | 0.2014098462431703 | changed | beats from 30 s of the records other than 232 |
| III-0495 | warm.drop232.refitF1 | 0,236 | 0,221 | 0.22119010675290288 | changed | beats from 30 s of the records other than 232 |
| III-0495.1 | warm.M1.oldF1 |  | 0,135 | 0.13497257063929502 |  | new: not in the thesis yet; DS1, scored on beats from 30 s of all 22 records; per seed 2026 0.133, 69 0.143, 420 0.128 |
| III-0495.2 | warm.refit-old.delta |  | +0,081 | 0.08050617556546066 |  | new: not in the thesis yet |
| III-0495.3 | warm.refit-old.ci · lower |  | +0,006 | 0.005754571175025264 |  | new: not in the thesis yet; 20,000 record-level resamples of the 22 records (DS2-warm) |
| III-0495.4 | warm.refit-old.ci · upper |  | +0,128 | 0.12775880735948406 |  | new: not in the thesis yet; 20,000 record-level resamples of the 22 records (DS2-warm) |
| III-0495.5 | warm.refit-old.positive |  | 99,8% | 99.77000000000001 |  | new: not in the thesis yet; 20,000 record-level resamples of the 22 records (DS2-warm); share with difference > 0 |
| III-0495.6 | warm.refit-old.leaveOneOut · value |  | +0,020 | 0.019780260509732583 |  | new: not in the thesis yet; without record 232 |
| III-0495.7 | warm.refit-old.leaveOneOut · record |  | 232 | 232 |  | new: not in the thesis yet |
| III-0496 | warm.232.first.count | 268 | 268 | 268 |  | record 232 from 30 s: SVEB, first of a run |
| III-0497 | warm.232.first.oldPercent | 19% | 14% | 13.557213930348258 | changed | called SVEB, mean over seeds |
| III-0498 | warm.232.first.refitPercent | 61% | 59% | 59.452736318407965 | changed | called SVEB, mean over seeds |
| III-0499 | warm.232.second.count | 253 | 253 | 253 |  | record 232 from 30 s: SVEB, second of a run |
| III-0500 | warm.232.second.oldPercent | 0,1% | 0,0% | 0.0 | changed | called SVEB, mean over seeds |
| III-0501 | warm.232.second.refitPercent | 0,1% | 0,1% | 0.13175230566534912 |  | called SVEB, mean over seeds |
| III-0502 | warm.232.later.count | 843 | 843 | 843 |  | record 232 from 30 s: SVEB, third or later |
| III-0503 | warm.232.later.oldPercent | dưới 0,1% | 0% | 0.0 | changed | called SVEB, mean over seeds |
| III-0504 | warm.232.later.refitPercent | dưới 0,1% | 0% | 0.0 | changed | called SVEB, mean over seeds |
| III-0505 | warm.232.normalAfterSVEB.count | 268 | 268 | 268 |  | record 232 from 30 s: N, after an SVEB beat |
| III-0506 | warm.232.normalAfterSVEB.oldPercent | 0,5% | 0,2% | 0.24875621890547264 | changed | called SVEB, mean over seeds |
| III-0507 | warm.232.normalAfterSVEB.refitPercent | 0,5% | 0,2% | 0.24875621890547264 | changed | called SVEB, mean over seeds |
| III-0508 | warm.232.normalAfterNormal.count | 120 | 120 | 120 |  | record 232 from 30 s: N, after a normal beat |
| III-0509 | warm.232.normalAfterNormal.oldPercent | 0% | 0% | 0.0 |  | called SVEB, mean over seeds |
| III-0510 | warm.232.normalAfterNormal.refitPercent | 0,6% | 0,8% | 0.8333333333333334 | changed | called SVEB, mean over seeds |
| III-0511 | warm.232.oldAUC | 0,357 | 0,363 | 0.3632784879518634 | changed | SVEB of 232 from 30 s against the N and VEB beats of DS2 from 30 s |
| III-0512 | warm.232.refitAUC | 0,385 | 0,405 | 0.40478161191135964 | changed | SVEB of 232 from 30 s against the N and VEB beats of DS2 from 30 s |
| III-0513 | start.ds1.count | 843 | 836 | 836 | changed | DS1 beats before 30 s of each record |
| III-0514 | start.ds1.n | 764 | 784 | 784 | changed |  |
| III-0515 | start.ds1.sveb | 16 | 0 | 0 | changed |  |
| III-0516 | start.ds1.veb | 63 | 52 | 52 | changed |  |
| III-0517 | start.ds1.n.pct | 90,6 | 93,8 | 93.77990430622009 | changed |  |
| III-0518 | start.ds1.sveb.pct | 1,9 | 0,0 | 0.0 | changed |  |
| III-0519 | start.ds1.veb.pct | 7,5 | 6,2 | 6.220095693779904 | changed |  |
| III-0520 | warm.perBeat.approx | 0,10 | 0,11 | 0.11364907528975346 | changed | mean of the per-beat rows' ordinary fits on DS2 from 10, 20, 30, 60 s; range 0.097-0.134; A1 10 s 0.097; A1 20 s 0.098; A1 30 s 0.098; A1 60 s 0.099; B1 10 s 0.107; B1 20 s 0.107; B1 30 s 0.107; B1 60 s 0.109; B2 10 s 0.107; B2 20 s 0.107; B2 30 s 0.107; B2 60 s 0.108; Q1 10 s 0.121; Q1 20 s 0.122; Q1 30 s 0.122; Q1 60 s 0.123; Q2 10 s 0.133; Q2 20 s 0.133; Q2 30 s 0.133; Q2 60 s 0.134 |
| III-0521 | start.drop232.countN | 224 | 224 | 224 |  | N beats in the first 10 s, records other than 232 |
| III-0522 | start.drop232.percentile | 0,462 | 0,461 | 0.4609810716386391 | changed | M1, median of the seed-mean percentiles |
| III-0523 | warm.drop232.percentile | 0,491 | 0,488 | 0.4880625890256607 | changed | M1, median of the seed-mean percentiles |
| III-0524 | warm.drop232.countN | 43.108 | 43.108 | 43108 |  | N beats from 30 s, records other than 232 |
| III-0525 | cv.M1-B1.sveb.delta | +0,037 | -0,119 | -0.1190639875908427 | changed | M1 c11 - B1 c24, 12 runs; SE = s_d x sqrt(1/12 + 0.3357); t(11) = 2.201 |
| III-0526 | cv.M1-B1.sveb.ci · lower | -0,102 | -0,237 | -0.23651067201957562 | changed | M1 c11 - B1 c24, 12 runs; SE = s_d x sqrt(1/12 + 0.3357); t(11) = 2.201 |
| III-0527 | cv.M1-B1.sveb.ci · upper | +0,176 | -0,002 | -0.0016173031621097844 | changed | M1 c11 - B1 c24, 12 runs; SE = s_d x sqrt(1/12 + 0.3357); t(11) = 2.201 |
| III-0528 | cv.M1-B1.sveb.p | 0,57 | 0,05 | 0.04741881614724099 | changed | M1 c11 - B1 c24, 12 runs; SE = s_d x sqrt(1/12 + 0.3357); t(11) = 2.201; t = -2.231 |
| III-0529 | cv.M1-B1.macro.delta | +0,033 | -0,053 | -0.05341870680129526 | changed | M1 c11 - B1 c24, 12 runs; SE = s_d x sqrt(1/12 + 0.3357); t(11) = 2.201 |
| III-0530 | cv.M1-B1.macro.ci · lower | -0,017 | -0,126 | -0.1257367191943709 | changed | M1 c11 - B1 c24, 12 runs; SE = s_d x sqrt(1/12 + 0.3357); t(11) = 2.201 |
| III-0531 | cv.M1-B1.macro.ci · upper | +0,083 | +0,019 | 0.018899305591780366 | changed | M1 c11 - B1 c24, 12 runs; SE = s_d x sqrt(1/12 + 0.3357); t(11) = 2.201 |
| III-0532 | cv.M1-B1.macro.p | 0,17 | 0,13 | 0.13227534812879654 | changed | M1 c11 - B1 c24, 12 runs; SE = s_d x sqrt(1/12 + 0.3357); t(11) = 2.201; t = -1.626 |

## Controls without loops · 4.6

| Identifier | Key | Thesis now | New | Full precision | | Note |
|---|---|---|---|---|---|---|
| III-0533 | ab.B1-B2.sveb | +0,002 | 0,000 | 0.00031387739458717256 | changed | 0.1070 - 0.1067; difference of the two values rounded as printed |
| III-0534 | ab.B1-B2.sveb.ci · lower | -0,005 | -0,005 | -0.005057630276046247 |  | 20,000 record-level resamples of the 22 records (DS2) |
| III-0535 | ab.B1-B2.sveb.ci · upper | +0,011 | +0,003 | 0.002855056820027191 | changed | 20,000 record-level resamples of the 22 records (DS2) |
| III-0536 | ab.B1-B2.sveb.positive | 71 | 61 | 61.21 | changed | 20,000 record-level resamples of the 22 records (DS2); share with difference > 0 |
| III-0537 | ab.B1-B2.warm.sveb | 0,000 | 0,000 | 0.0003419187053774059 |  | 0.1075 - 0.1071; difference of the two values rounded as printed |
| III-0538 | ab.B1-B2.macro | +0,002 | -0,003 | -0.0034762704971631475 | changed | 0.6279 - 0.6313; difference of the two values rounded as printed |
| III-0539 | ab.B1-B2.veb | +0,003 | -0,010 | -0.009717974266111318 | changed | 0.8204 - 0.8302; difference of the two values rounded as printed |
| III-0540 | ab.Q1-Q2.sveb | +0,004 | -0,011 | -0.011188014337882773 | changed | 0.1211 - 0.1323 |
| III-0541 | ab.Q1-Q2.sveb.ci · lower | -0,009 | -0,044 | -0.04362556373204038 | changed | 20,000 record-level resamples of the 22 records (DS2) |
| III-0542 | ab.Q1-Q2.sveb.ci · upper | +0,019 | +0,004 | 0.00433497460569279 | changed | 20,000 record-level resamples of the 22 records (DS2) |
| III-0543 | ab.Q1-Q2.sveb.positive | 73 | 7 | 7.07 | changed | 20,000 record-level resamples of the 22 records (DS2); share with difference > 0 |
| III-0544 | ab.Q1-Q2.warm.sveb | +0,005 | -0,011 | -0.011402125040603436 | changed | 0.1217 - 0.1331 |
| III-0545 | ab.Q1-Q2.macro | +0,008 | -0,008 | -0.007890305336653913 | changed | 0.6597 - 0.6676 |
| III-0546 | ab.Q1-Q2.veb | +0,019 | -0,012 | -0.011764643743662928 | changed | 0.8887 - 0.9004 |
| III-0547 | ab.P1-P2.sveb | +0,002 | +0,002 | 0.0017123010772293612 |  | 0.0820 - 0.0803 |
| III-0548 | ab.P1-P2.sveb.ci · lower | -0,003 | -0,001 | -0.0008687844076141604 | changed | 20,000 record-level resamples of the 22 records (DS2) |
| III-0549 | ab.P1-P2.sveb.ci · upper | +0,011 | +0,007 | 0.006831430128431477 | changed | 20,000 record-level resamples of the 22 records (DS2) |
| III-0550 | ab.P1-P2.warm.sveb | -0,000 | -0,001 | -0.0007340790811090347 | changed | 0.0864 - 0.0871 |
| III-0551 | ab.P1-P2.macro | +0,002 | +0,003 | 0.002892739702139213 | changed | 0.6316 - 0.6287 |
| III-0552 | ab.P1-P2.veb | +0,003 | +0,006 | 0.006254492304901715 | changed | 0.8551 - 0.8489 |
| III-0553 | ab.M1-M2.sveb | +0,074 | -0,038 | -0.037999123526273215 | changed | 0.1354 - 0.1734 |
| III-0554 | ab.M1-M2.sveb.ci · lower | +0,016 | -0,066 | -0.06562998193756112 | changed | 20,000 record-level resamples of the 22 records (DS2) |
| III-0555 | ab.M1-M2.sveb.ci · upper | +0,122 | +0,006 | 0.006463956167305384 | changed | 20,000 record-level resamples of the 22 records (DS2) |
| III-0556 | ab.M1-M2.sveb.positive | 99,1 | 13,3 | 13.334999999999999 | changed | 20,000 record-level resamples of the 22 records (DS2); share with difference > 0 |
| III-0557 | ab.M1-M2.warm.sveb | +0,139 | +0,004 | 0.00407821748007639 | changed | 0.2155 - 0.2114; difference of the two values rounded as printed |
| III-0558 | ab.M1-M2.macro | +0,030 | -0,012 | -0.012233078495020644 | changed | 0.6640 - 0.6762; difference of the two values rounded as printed |
| III-0559 | ab.M1-M2.veb | +0,006 | +0,001 | 0.0010081111787714203 | changed | 0.8906 - 0.8896; difference of the two values rounded as printed |
| III-0560 | ab.P1-P2.sveb.positive | 76 | 90 | 89.525 | changed | 20,000 record-level resamples of the 22 records (DS2); share with difference > 0 |
| III-0561 | ab.P1-P2.warm.sveb.ci · lower | -0,003 | -0,004 | -0.0038421626263764105 | changed | 20,000 record-level resamples of the 22 records (DS2-warm) |
| III-0562 | ab.P1-P2.warm.sveb.ci · upper | +0,002 | +0,003 | 0.0034488641080268343 | changed | 20,000 record-level resamples of the 22 records (DS2-warm) |
| III-0563 | firing.P1.ds1 | 11,41 | 11,48 | 11.477191494220065 | changed | morph-robust-multi, mean over seeds: 69 11.918, 420 10.802, 2026 11.712 |
| III-0564 | firing.P2.ds1 | 11,39 | 11,48 | 11.477458410976778 | changed | morph-robust-multi, mean over seeds: 69 11.918, 420 10.803, 2026 11.712 |
| III-0565 | firing.P1-P2.ds1 | +0,02 | -0,00 | -0.000266916756713087 | changed |  |

## Per record · 4.7

| Identifier | Key | Thesis now | New | Full precision | | Note |
|---|---|---|---|---|---|---|
| III-0566 | record.minimum20.count | 8 | 8 | 8 |  | DS2 records with at least 20 SVEB: 100, 200, 202, 210, 213, 222, 232, 234 |
| III-0567 | record.M1-B1.tp.largestGains · position 1 | 232 | 232 | 232 |  | +36.00 |
| III-0568 | record.M1-B1.tp.largestGains · position 2 | 222 | 213 | 213 | changed | +20.67 |
| III-0569 | record.M1-B1.tp.largestGains · position 3 | 213 | 222 | 222 | changed | +4.67 |
| III-0570 | record.M1-B1.tp.lossRecords · position 1 | 210 | 210 | 210 |  | -5.67 |
| III-0571 | record.M1-B1.tp.lossRecords · position 2 | 200 | 202 | 202 | changed | -5.33 |
| III-0572 | record.M1-B1.tp.lossRecordCount | 2 | 4 | 4 | changed | 210, 202, 100, 200 |
| III-0573 | record.M1-B1.influential | 222 | 232 | 232 | changed | the record whose removal gives the smallest M1 - B1 DS2 SVEB F1 |
| III-0574 | record.mostSVEB | 232 | 232 | 232 |  | 1382 SVEB |
| III-0575 | record.100.sveb | 33 | 33 | 33 |  |  |
| III-0576 | record.100.A1.TPFP · TP | 14 | 3 | 3.0 | changed | per seed: 3 |
| III-0577 | record.100.A1.TPFP · FP | 0 | 0 | 0.0 |  | per seed: 0 |
| III-0578 | record.100.B1.TPFP · TP | 17 | 21 | 21.333333333333332 | changed | per seed: 23, 17, 24 |
| III-0579 | record.100.B1.TPFP · FP | 0 | 0 | 0.0 |  | per seed: 0, 0, 0 |
| III-0580 | record.100.Q1.TPFP · TP | 16 | 8 | 7.666666666666667 | changed | per seed: 9, 8, 6 |
| III-0581 | record.100.Q1.TPFP · FP | 2 | 0 | 0.0 | changed | per seed: 0, 0, 0 |
| III-0582 | record.100.M1.TPFP · TP | 20 | 20 | 20.0 |  | per seed: 18, 21, 21 |
| III-0583 | record.100.M1.TPFP · FP | 0 | 0 | 0.3333333333333333 |  | per seed: 0, 0, 1 |
| III-0584 | record.100.M1-B1.tp | +3 | -1 | -1.3333333333333321 | changed | difference of the seed means |
| III-0585 | record.100.M1-Q1.tp | +4 | +12 | 12.333333333333332 | changed | difference of the seed means |
| III-0586 | record.200.sveb | 30 | 30 | 30 |  |  |
| III-0587 | record.200.A1.TPFP · TP | 9 | 3 | 3.0 | changed | per seed: 3 |
| III-0588 | record.200.A1.TPFP · FP | 114 | 22 | 22.0 | changed | per seed: 22 |
| III-0589 | record.200.B1.TPFP · TP | 9 | 5 | 4.666666666666667 | changed | per seed: 4, 5, 5 |
| III-0590 | record.200.B1.TPFP · FP | 49 | 37 | 37.0 | changed | per seed: 38, 35, 38 |
| III-0591 | record.200.Q1.TPFP · TP | 8 | 4 | 4.0 | changed | per seed: 4, 4, 4 |
| III-0592 | record.200.Q1.TPFP · FP | 51 | 20 | 19.666666666666668 | changed | per seed: 19, 18, 22 |
| III-0593 | record.200.M1.TPFP · TP | 4 | 4 | 4.0 |  | per seed: 2, 8, 2 |
| III-0594 | record.200.M1.TPFP · FP | 28 | 28 | 28.333333333333332 |  | per seed: 25, 38, 22 |
| III-0595 | record.200.M1-B1.tp | -5 | -1 | -0.666666666666667 | changed | difference of the seed means |
| III-0596 | record.200.M1-Q1.tp | -4 | 0 | 0.0 | changed | difference of the seed means |
| III-0597 | record.202.sveb | 55 | 55 | 55 |  |  |
| III-0598 | record.202.A1.TPFP · TP | 38 | 15 | 15.0 | changed | per seed: 15 |
| III-0599 | record.202.A1.TPFP · FP | 107 | 151 | 151.0 | changed | per seed: 151 |
| III-0600 | record.202.B1.TPFP · TP | 36 | 41 | 41.0 | changed | per seed: 42, 42, 39 |
| III-0601 | record.202.B1.TPFP · FP | 105 | 105 | 105.0 |  | per seed: 115, 117, 83 |
| III-0602 | record.202.Q1.TPFP · TP | 35 | 37 | 36.666666666666664 | changed | per seed: 37, 38, 35 |
| III-0603 | record.202.Q1.TPFP · FP | 110 | 300 | 300.3333333333333 | changed | per seed: 311, 273, 317 |
| III-0604 | record.202.M1.TPFP · TP | 39 | 36 | 35.666666666666664 | changed | per seed: 38, 35, 34 |
| III-0605 | record.202.M1.TPFP · FP | 145 | 143 | 143.33333333333334 | changed | per seed: 104, 220, 106 |
| III-0606 | record.202.M1-B1.tp | +3 | -5 | -5.333333333333336 | changed | difference of the seed means |
| III-0607 | record.202.M1-Q1.tp | +4 | -1 | -1.0 | changed | difference of the seed means |
| III-0608 | record.210.sveb | 22 | 22 | 22 |  |  |
| III-0609 | record.210.A1.TPFP · TP | 16 | 8 | 8.0 | changed | per seed: 8 |
| III-0610 | record.210.A1.TPFP · FP | 207 | 161 | 161.0 | changed | per seed: 161 |
| III-0611 | record.210.B1.TPFP · TP | 14 | 9 | 8.666666666666666 | changed | per seed: 10, 6, 10 |
| III-0612 | record.210.B1.TPFP · FP | 176 | 75 | 75.33333333333333 | changed | per seed: 62, 80, 84 |
| III-0613 | record.210.Q1.TPFP · TP | 12 | 7 | 7.333333333333333 | changed | per seed: 8, 6, 8 |
| III-0614 | record.210.Q1.TPFP · FP | 171 | 21 | 21.0 | changed | per seed: 30, 15, 18 |
| III-0615 | record.210.M1.TPFP · TP | 6 | 3 | 3.0 | changed | per seed: 4, 2, 3 |
| III-0616 | record.210.M1.TPFP · FP | 43 | 44 | 43.666666666666664 | changed | per seed: 60, 42, 29 |
| III-0617 | record.210.M1-B1.tp | -8 | -6 | -5.666666666666666 | changed | difference of the seed means |
| III-0618 | record.210.M1-Q1.tp | -6 | -4 | -4.333333333333333 | changed | difference of the seed means |
| III-0619 | record.213.sveb | 28 | 28 | 28 |  |  |
| III-0620 | record.213.A1.TPFP · TP | 0 | 6 | 6.0 | changed | per seed: 6 |
| III-0621 | record.213.A1.TPFP · FP | 29 | 9 | 9.0 | changed | per seed: 9 |
| III-0622 | record.213.B1.TPFP · TP | 1 | 2 | 2.0 | changed | per seed: 3, 1, 2 |
| III-0623 | record.213.B1.TPFP · FP | 39 | 19 | 19.333333333333332 | changed | per seed: 16, 16, 26 |
| III-0624 | record.213.Q1.TPFP · TP | 2 | 7 | 7.333333333333333 | changed | per seed: 8, 8, 6 |
| III-0625 | record.213.Q1.TPFP · FP | 45 | 15 | 14.666666666666666 | changed | per seed: 11, 17, 16 |
| III-0626 | record.213.M1.TPFP · TP | 22 | 23 | 22.666666666666668 | changed | per seed: 20, 22, 26 |
| III-0627 | record.213.M1.TPFP · FP | 257 | 241 | 241.0 | changed | per seed: 167, 156, 400 |
| III-0628 | record.213.M1-B1.tp | +21 | +21 | 20.666666666666668 |  | difference of the seed means |
| III-0629 | record.213.M1-Q1.tp | +20 | +15 | 15.333333333333336 | changed | difference of the seed means |
| III-0630 | record.222.sveb | 209 | 209 | 209 |  |  |
| III-0631 | record.222.A1.TPFP · TP | 69 | 68 | 68.0 | changed | per seed: 68 |
| III-0632 | record.222.A1.TPFP · FP | 69 | 203 | 203.0 | changed | per seed: 203 |
| III-0633 | record.222.B1.TPFP · TP | 61 | 70 | 69.66666666666667 | changed | per seed: 62, 80, 67 |
| III-0634 | record.222.B1.TPFP · FP | 116 | 136 | 135.66666666666666 | changed | per seed: 130, 143, 134 |
| III-0635 | record.222.Q1.TPFP · TP | 57 | 64 | 64.33333333333333 | changed | per seed: 58, 73, 62 |
| III-0636 | record.222.Q1.TPFP · FP | 120 | 121 | 120.66666666666667 | changed | per seed: 83, 144, 135 |
| III-0637 | record.222.M1.TPFP · TP | 95 | 74 | 74.33333333333333 | changed | per seed: 93, 65, 65 |
| III-0638 | record.222.M1.TPFP · FP | 133 | 129 | 129.33333333333334 | changed | per seed: 145, 135, 108 |
| III-0639 | record.222.M1-B1.tp | +34 | +5 | 4.666666666666657 | changed | difference of the seed means |
| III-0640 | record.222.M1-Q1.tp | +38 | +10 | 10.0 | changed | difference of the seed means |
| III-0641 | record.232.sveb | 1.382 | 1.382 | 1382 |  |  |
| III-0642 | record.232.A1.TPFP · TP | 1 | 1 | 1.0 |  | per seed: 1 |
| III-0643 | record.232.A1.TPFP · FP | 0 | 0 | 0.0 |  | per seed: 0 |
| III-0644 | record.232.B1.TPFP · TP | 3 | 2 | 2.0 | changed | per seed: 2, 2, 2 |
| III-0645 | record.232.B1.TPFP · FP | 0 | 0 | 0.0 |  | per seed: 0, 0, 0 |
| III-0646 | record.232.Q1.TPFP · TP | 3 | 1 | 1.3333333333333333 | changed | per seed: 1, 2, 1 |
| III-0647 | record.232.Q1.TPFP · FP | 1 | 0 | 0.0 | changed | per seed: 0, 0, 0 |
| III-0648 | record.232.M1.TPFP · TP | 55 | 38 | 38.0 | changed | per seed: 17, 53, 44 |
| III-0649 | record.232.M1.TPFP · FP | 1 | 1 | 0.6666666666666666 |  | per seed: 0, 1, 1 |
| III-0650 | record.232.M1-B1.tp | +52 | +36 | 36.0 | changed | difference of the seed means |
| III-0651 | record.232.M1-Q1.tp | +52 | +37 | 36.666666666666664 | changed | difference of the seed means |
| III-0652 | record.234.sveb | 50 | 50 | 50 |  |  |
| III-0653 | record.234.A1.TPFP · TP | 6 | 25 | 25.0 | changed | per seed: 25 |
| III-0654 | record.234.A1.TPFP · FP | 0 | 1 | 1.0 | changed | per seed: 1 |
| III-0655 | record.234.B1.TPFP · TP | 8 | 13 | 12.666666666666666 | changed | per seed: 15, 13, 10 |
| III-0656 | record.234.B1.TPFP · FP | 0 | 0 | 0.0 |  | per seed: 0, 0, 0 |
| III-0657 | record.234.Q1.TPFP · TP | 5 | 23 | 23.0 | changed | per seed: 22, 23, 24 |
| III-0658 | record.234.Q1.TPFP · FP | 1 | 0 | 0.0 | changed | per seed: 0, 0, 0 |
| III-0659 | record.234.M1.TPFP · TP | 14 | 13 | 12.666666666666666 | changed | per seed: 10, 21, 7 |
| III-0660 | record.234.M1.TPFP · FP | 1 | 0 | 0.0 | changed | per seed: 0, 0, 0 |
| III-0661 | record.234.M1-B1.tp | +6 | 0 | 0.0 | changed | difference of the seed means |
| III-0662 | record.234.M1-Q1.tp | +9 | -10 | -10.333333333333334 | changed | difference of the seed means |

## Without record 202 in the test · 4.7

| Identifier | Key | Thesis now | New | Full precision | | Note |
|---|---|---|---|---|---|---|
| III-0663 | drop202.A1.f1 | 0,087 | 0,094 | 0.0938485804416403 | changed |  |
| III-0664 | drop202232.A1.f1 | 0,177 | 0,205 | 0.204683434518647 | changed | DS2 without 202 and 232 |
| III-0665 | drop202.A1.macro | 0,603 | 0,630 | 0.6302208447585089 | changed |  |
| III-0666 | drop202.B1.f1 | 0,078 | 0,086 | 0.08612281660805514 | changed |  |
| III-0667 | drop202232.B1.f1 | 0,142 | 0,162 | 0.16199690301097044 | changed | DS2 without 202 and 232 |
| III-0668 | drop202.B1.macro | 0,611 | 0,621 | 0.6207696665522165 | changed |  |
| III-0669 | drop202.B2.f1 | 0,077 | 0,085 | 0.0854658695219319 | changed |  |
| III-0670 | drop202232.B2.f1 | 0,139 | 0,160 | 0.16042079214672775 | changed | DS2 without 202 and 232 |
| III-0671 | drop202.B2.macro | 0,610 | 0,624 | 0.6241451678587868 | changed |  |
| III-0672 | drop202.Q1.f1 | 0,075 | 0,109 | 0.1092711650206455 | changed |  |
| III-0673 | drop202232.Q1.f1 | 0,136 | 0,295 | 0.2948441525317205 | changed | DS2 without 202 and 232 |
| III-0674 | drop202.Q1.macro | 0,608 | 0,657 | 0.6569499043064306 | changed |  |
| III-0675 | drop202.Q2.f1 | 0,072 | 0,121 | 0.1209027299333927 | changed |  |
| III-0676 | drop202232.Q2.f1 | 0,132 | 0,316 | 0.31615035084423404 | changed | DS2 without 202 and 232 |
| III-0677 | drop202.Q2.macro | 0,605 | 0,665 | 0.6648982068066195 | changed |  |
| III-0678 | drop202.P1.f1 | 0,074 | 0,060 | 0.060360274994836004 | changed |  |
| III-0679 | drop202232.P1.f1 | 0,132 | 0,109 | 0.10923493923482107 | changed | DS2 without 202 and 232 |
| III-0680 | drop202.P1.macro | 0,611 | 0,625 | 0.6246979375288788 | changed |  |
| III-0681 | drop202.P2.f1 | 0,073 | 0,059 | 0.059403564669437865 | changed |  |
| III-0682 | drop202232.P2.f1 | 0,129 | 0,107 | 0.10741736287941918 | changed | DS2 without 202 and 232 |
| III-0683 | drop202.P2.macro | 0,610 | 0,622 | 0.6220955316353494 | changed |  |
| III-0684 | drop202.M1.f1 | 0,147 | 0,122 | 0.12221769566930563 | changed |  |
| III-0685 | drop202232.M1.f1 | 0,212 | 0,186 | 0.18552288017263266 | changed | DS2 without 202 and 232 |
| III-0686 | drop202.M1.macro | 0,671 | 0,661 | 0.6612565077651915 | changed |  |
| III-0687 | drop202.M2.f1 | 0,074 | 0,164 | 0.16363262104762466 | changed |  |
| III-0688 | drop202232.M2.f1 | 0,130 | 0,189 | 0.18850721839181783 | changed | DS2 without 202 and 232 |
| III-0689 | drop202.M2.macro | 0,645 | 0,674 | 0.6744290093399332 | changed |  |
| III-0690 | drop202.M1-B1.delta | +0,069 | +0,036 | 0.03609487906125049 | changed |  |
| III-0691 | drop202.M1-B1.ci · lower | +0,023 | -0,027 | -0.026703791329079504 | changed | 20,000 record-level resamples of the 21 records (DS2-no202) |
| III-0692 | drop202.M1-B1.ci · upper | +0,102 | +0,053 | 0.053166959605798196 | changed | 20,000 record-level resamples of the 21 records (DS2-no202) |
| III-0693 | drop202.M1-B1.positive | 99,7% | 90,5% | 90.45 | changed | 20,000 record-level resamples of the 21 records (DS2-no202); share with difference > 0 |
| III-0694 | drop202.M1-B1.leaveOneOut · value | +0,055 | +0,024 | 0.023525977161662215 | changed | without record 232 |
| III-0695 | drop202.M1-B1.leaveOneOut · record | 222 | 232 | 232 | changed |  |
| III-0696 | drop202.M1-P1.delta | +0,073 | +0,062 | 0.06185742067446962 | changed |  |
| III-0697 | drop202.M1-P1.ci · lower | +0,035 | +0,028 | 0.027710278165794043 | changed | 20,000 record-level resamples of the 21 records (DS2-no202) |
| III-0698 | drop202.M1-P1.ci · upper | +0,111 | +0,098 | 0.09825576873463909 | changed | 20,000 record-level resamples of the 21 records (DS2-no202) |
| III-0699 | drop202.M1-P1.positive | 99,9% | 99,8% | 99.82 | changed | 20,000 record-level resamples of the 21 records (DS2-no202); share with difference > 0 |
| III-0700 | drop202.M1-P1.leaveOneOut · value | +0,060 | +0,049 | 0.04902406626645032 | changed | without record 222 |
| III-0701 | drop202.M1-P1.leaveOneOut · record | 222 | 222 | 222 |  |  |
| III-0702 | drop202.M1-Q1.delta | +0,072 | +0,013 | 0.012946530648660123 | changed |  |
| III-0703 | drop202.M1-Q1.ci · lower | +0,018 | -0,180 | -0.17959724000105162 | changed | 20,000 record-level resamples of the 21 records (DS2-no202) |
| III-0704 | drop202.M1-Q1.ci · upper | +0,119 | +0,052 | 0.05242913203167346 | changed | 20,000 record-level resamples of the 21 records (DS2-no202) |
| III-0705 | drop202.M1-Q1.positive | 99,2% | 58,0% | 58.03 | changed | 20,000 record-level resamples of the 21 records (DS2-no202); share with difference > 0 |
| III-0706 | drop202.M1-Q1.leaveOneOut · value | +0,052 | -0,109 | -0.10932127235908787 | changed | without record 232 |
| III-0707 | drop202.M1-M2.delta | +0,073 | -0,041 | -0.041414925378319034 | changed |  |
| III-0708 | drop202.M1-M2.ci · lower | +0,009 | -0,068 | -0.06829654306021207 | changed | 20,000 record-level resamples of the 21 records (DS2-no202) |
| III-0709 | drop202.M1-M2.ci · upper | +0,125 | +0,006 | 0.006012702556870652 | changed | 20,000 record-level resamples of the 21 records (DS2-no202) |
| III-0710 | drop202.M1-M2.positive | 98,7% | 11,8% | 11.765 | changed | 20,000 record-level resamples of the 21 records (DS2-no202); share with difference > 0 |
| III-0711 | drop202.M1-M2.leaveOneOut · value | +0,053 | -0,050 | -0.05039717592774348 | changed | without record 233 |
| III-0712 | drop202.M1-M2.leaveOneOut · record | 222 | 233 | 233 | changed |  |
| III-0713 | drop202.M1-A1.delta | +0,059 | +0,028 | 0.02836911522766533 | changed |  |
| III-0714 | drop202.M1-A1.ci · lower | +0,005 | -0,089 | -0.08850755181256072 | changed | 20,000 record-level resamples of the 21 records (DS2-no202) |
| III-0715 | drop202.M1-A1.ci · upper | +0,085 | +0,073 | 0.0731252548466389 | changed | 20,000 record-level resamples of the 21 records (DS2-no202) |
| III-0716 | drop202.M1-A1.positive | 98,4% | 76,8% | 76.765 | changed | 20,000 record-level resamples of the 21 records (DS2-no202); share with difference > 0 |
| III-0717 | drop202.M1-A1.leaveOneOut · value | +0,034 | -0,019 | -0.019160554346014352 | changed | without record 232 |
| III-0718 | drop202.M1-A1.leaveOneOut · record | 232 | 232 | 232 |  |  |

## Without record 201 in training · 4.7

| Identifier | Key | Thesis now | New | Full precision | | Note |
|---|---|---|---|---|---|---|
| III-0719 | drop201.A1.f1 | 0,104 | 0,084 | 0.0838543582199338 | changed | readout refit without record 201 |
| III-0720 | drop201.A1.macro | 0,608 | 0,637 | 0.6366951076765754 | changed | readout refit without record 201 |
| III-0721 | drop201.B1.f1 | 0,094 | 0,064 | 0.06420186555554137 | changed | readout refit without record 201 |
| III-0722 | drop201.B1.macro | 0,616 | 0,628 | 0.6279799772983298 | changed | readout refit without record 201 |
| III-0723 | drop201.B2.f1 | 0,092 | 0,066 | 0.0659364323010335 | changed | readout refit without record 201 |
| III-0724 | drop201.B2.macro | 0,614 | 0,627 | 0.6273769814627341 | changed | readout refit without record 201 |
| III-0725 | drop201.Q1.f1 | 0,089 | 0,124 | 0.12402107495368982 | changed | readout refit without record 201 |
| III-0726 | drop201.Q1.macro | 0,613 | 0,665 | 0.6652296520237891 | changed | readout refit without record 201 |
| III-0727 | drop201.Q2.f1 | 0,086 | 0,142 | 0.1418151949229426 | changed | readout refit without record 201 |
| III-0728 | drop201.Q2.macro | 0,606 | 0,675 | 0.6748771940779638 | changed | readout refit without record 201 |
| III-0729 | drop201.P1.f1 | 0,092 | 0,057 | 0.05665759989494837 | changed | readout refit without record 201 |
| III-0730 | drop201.P1.macro | 0,617 | 0,640 | 0.6395633572319478 | changed | readout refit without record 201 |
| III-0731 | drop201.P2.f1 | 0,089 | 0,054 | 0.05366125316872283 | changed | readout refit without record 201 |
| III-0732 | drop201.P2.macro | 0,614 | 0,639 | 0.6387121513379104 | changed | readout refit without record 201 |
| III-0733 | drop201.M1.f1 | 0,153 | 0,085 | 0.08524982681384201 | changed | readout refit without record 201 |
| III-0734 | drop201.M1.macro | 0,670 | 0,639 | 0.639301826289392 | changed | readout refit without record 201 |
| III-0735 | drop201.M2.f1 | 0,088 | 0,122 | 0.1217264066135002 | changed | readout refit without record 201 |
| III-0736 | drop201.M2.macro | 0,645 | 0,654 | 0.6539113465884604 | changed | readout refit without record 201 |
| III-0737 | drop201.M1-B1.ci · lower | +0,012 | -0,044 | -0.04398468626608904 | changed | 20,000 record-level resamples of the 22 records (DS2) |
| III-0738 | drop201.M1-B1.ci · upper | +0,091 | +0,048 | 0.04810186883923518 | changed | 20,000 record-level resamples of the 22 records (DS2) |
| III-0739 | drop201.M1-B1.positive | 99,2% | 82,2% | 82.215 | changed | 20,000 record-level resamples of the 22 records (DS2); share with difference > 0 |
| III-0740 | drop201.M1-B1.leaveOneOut · value | +0,044 | +0,007 | 0.00678111292943849 | changed | without record 232 |
| III-0741 | drop201.M1-P1.ci · lower | +0,017 | -0,004 | -0.004268787350122134 | changed | 20,000 record-level resamples of the 22 records (DS2) |
| III-0742 | drop201.M1-P1.ci · upper | +0,096 | +0,074 | 0.07431108369639285 | changed | 20,000 record-level resamples of the 22 records (DS2) |
| III-0743 | drop201.M1-P1.positive | 99,6% | 96,5% | 96.46000000000001 | changed | 20,000 record-level resamples of the 22 records (DS2); share with difference > 0 |
| III-0744 | drop201.M1-P1.leaveOneOut · value | +0,047 | +0,019 | 0.018980159296387418 | changed | without record 213 |
| III-0745 | drop201.M1-Q1.ci · lower | +0,010 | -0,197 | -0.19704737361823135 | changed | 20,000 record-level resamples of the 22 records (DS2) |
| III-0746 | drop201.M1-Q1.ci · upper | +0,109 | +0,019 | 0.0190642456832986 | changed | 20,000 record-level resamples of the 22 records (DS2) |
| III-0747 | drop201.M1-Q1.positive | 98,7% | 13,8% | 13.844999999999999 | changed | 20,000 record-level resamples of the 22 records (DS2); share with difference > 0 |
| III-0748 | drop201.M1-Q1.leaveOneOut · value | +0,049 | -0,118 | -0.11800309944393336 | changed | without record 232 |
| III-0749 | drop201.M1-M2.ci · lower | +0,009 | -0,065 | -0.06482356935405739 | changed | 20,000 record-level resamples of the 22 records (DS2) |
| III-0750 | drop201.M1-M2.ci · upper | +0,112 | +0,011 | 0.010693679581383377 | changed | 20,000 record-level resamples of the 22 records (DS2) |
| III-0751 | drop201.M1-M2.positive | 98,2% | 20,3% | 20.29 | changed | 20,000 record-level resamples of the 22 records (DS2); share with difference > 0 |
| III-0752 | drop201.M1-M2.leaveOneOut · value | +0,044 | -0,043 | -0.04280648945626375 | changed | without record 233 |
| III-0753 | drop201.M1-A1.ci · lower | -0,010 | -0,095 | -0.09508179903331634 | changed | 20,000 record-level resamples of the 22 records (DS2) |
| III-0754 | drop201.M1-A1.ci · upper | +0,080 | +0,060 | 0.06002772732888275 | changed | 20,000 record-level resamples of the 22 records (DS2) |
| III-0755 | drop201.M1-A1.positive | 94,0% | 52,3% | 52.26 | changed | 20,000 record-level resamples of the 22 records (DS2); share with difference > 0 |
| III-0756 | drop201.M1-A1.leaveOneOut · value | +0,018 | -0,040 | -0.0401677405695344 | changed | without record 232 |

## Forgetting time · 4.8

| Identifier | Key | Thesis now | New | Full precision | | Note |
|---|---|---|---|---|---|---|
| III-0757 | forget.median | 5,4 | 5,8 | 5.772222222222222 | changed | morph-robust-multi; all runs of all seeds |
| III-0758 | forget.seed2026.median | 4,8 | 5,3 | 5.3125 | changed | 66 runs, 0 not merged |
| III-0759 | forget.seed69.median | 6,4 | 6,5 | 6.473611111111111 | changed | 66 runs, 0 not merged |
| III-0760 | forget.seed420.median | 5,3 | 5,7 | 5.659722222222222 | changed | 66 runs, 0 not merged |
| III-0761 | forget.p90.range · lower | 7,0 | 7,9 | 7.884722222222222 | changed | 2026 7.88, 69 8.80, 420 7.93 |
| III-0762 | forget.p90.range · upper | 8,7 | 8,8 | 8.797222222222222 | changed | 2026 7.88, 69 8.80, 420 7.93 |
| III-0763 | forget.trials | 198 | 198 | 198 |  | of 198 runs (66 per seed) |
| III-0764 | forget.max | 14,5 | 14,9 | 14.905555555555555 | changed |  |
| III-0765 | forget.sec1.mismatchPct | 0,6 | 0,6 | 0.5848921311884276 |  | mean of the seeds: 0.573, 0.583, 0.598 |
| III-0766 | forget.sec2.mismatchPct · lower | 0,07 | 0,07 | 0.06777653073949394 |  | per seed: 0.068, 0.140, 0.083 |
| III-0767 | forget.sec2.mismatchPct · upper | 0,14 | 0,14 | 0.1395747599451303 |  | per seed: 0.068, 0.140, 0.083 |
| III-0768 | forget.sec3.mismatchPct · lower | 0,03 | 0,02 | 0.024847237810200762 | changed | per seed: 0.025, 0.065, 0.039 |
| III-0769 | forget.sec3.mismatchPct · upper | 0,06 | 0,07 | 0.06537598204264897 | changed | per seed: 0.025, 0.065, 0.039 |

## Timing of the beats and SVEB scores · 4.8-4.9

| Identifier | Key | Thesis now | New | Full precision | | Note |
|---|---|---|---|---|---|---|
| III-0770 | rr.drop232.coveredN | 43.817 | 43.817 | 43817 |  |  |
| III-0771 | rr.drop232.totalN | 43.818 | 43.818 | 43818 |  |  |
| III-0772 | rr.0305.count | 758 | 758 | 758 |  | N beats of the records other than 232, RR in [0.3, 0.5) s, in whole samples |
| III-0773 | rr.0305.A1 | 0,94 | 0,96 | 0.9624444586176839 | changed | median of the seed-mean percentiles |
| III-0774 | rr.0305.B1 | 0,92 | 0,95 | 0.9469956275556124 | changed | median of the seed-mean percentiles |
| III-0775 | rr.0305.P1 | 0,92 | 0,92 | 0.920941670032811 |  | median of the seed-mean percentiles |
| III-0776 | rr.0305.Q1 | 0,93 | 0,97 | 0.9732515537413808 | changed | median of the seed-mean percentiles |
| III-0777 | rr.0305.M1 | 0,94 | 0,94 | 0.9433920814110878 |  | median of the seed-mean percentiles |
| III-0778 | rr.0506.count | 4.736 | 4.736 | 4736 |  | N beats of the records other than 232, RR in [0.5, 0.6) s, in whole samples |
| III-0779 | rr.0506.A1 | 0,48 | 0,75 | 0.7451261772647065 | changed | median of the seed-mean percentiles |
| III-0780 | rr.0506.B1 | 0,63 | 0,57 | 0.5689421802694332 | changed | median of the seed-mean percentiles |
| III-0781 | rr.0506.P1 | 0,66 | 0,75 | 0.7488005896067635 | changed | median of the seed-mean percentiles |
| III-0782 | rr.0506.Q1 | 0,63 | 0,87 | 0.8684900539291762 | changed | median of the seed-mean percentiles |
| III-0783 | rr.0506.M1 | 0,89 | 0,89 | 0.8899908582605183 |  | median of the seed-mean percentiles |
| III-0784 | rr.0607.count | 9.888 | 9.662 | 9662 | changed | N beats of the records other than 232, RR in [0.6, 0.7) s, in whole samples |
| III-0785 | rr.0607.A1 | 0,38 | 0,59 | 0.5923634585539044 | changed | median of the seed-mean percentiles |
| III-0786 | rr.0607.B1 | 0,46 | 0,42 | 0.42034639397353857 | changed | median of the seed-mean percentiles |
| III-0787 | rr.0607.P1 | 0,51 | 0,49 | 0.4904862129812701 | changed | median of the seed-mean percentiles |
| III-0788 | rr.0607.Q1 | 0,47 | 0,65 | 0.6500627165848162 | changed | median of the seed-mean percentiles |
| III-0789 | rr.0607.M1 | 0,60 | 0,61 | 0.6073055963036191 | changed | median of the seed-mean percentiles |
| III-0790 | rr.0708.count | 7.619 | 7.845 | 7845 | changed | N beats of the records other than 232, RR in [0.7, 0.8) s, in whole samples |
| III-0791 | rr.0708.A1 | 0,28 | 0,24 | 0.24477538958692094 | changed | median of the seed-mean percentiles |
| III-0792 | rr.0708.B1 | 0,32 | 0,35 | 0.3507628746164367 | changed | median of the seed-mean percentiles |
| III-0793 | rr.0708.P1 | 0,35 | 0,39 | 0.3919928283408097 | changed | median of the seed-mean percentiles |
| III-0794 | rr.0708.Q1 | 0,34 | 0,28 | 0.27907462919262144 | changed | median of the seed-mean percentiles |
| III-0795 | rr.0708.M1 | 0,12 | 0,14 | 0.14045326019941748 | changed | median of the seed-mean percentiles |
| III-0796 | rr.0809.count | 8.755 | 8.564 | 8564 | changed | N beats of the records other than 232, RR in [0.8, 0.9) s, in whole samples |
| III-0797 | rr.0809.A1 | 0,63 | 0,39 | 0.3883857388864086 | changed | median of the seed-mean percentiles |
| III-0798 | rr.0809.B1 | 0,53 | 0,59 | 0.5926150335551446 | changed | median of the seed-mean percentiles |
| III-0799 | rr.0809.P1 | 0,47 | 0,46 | 0.46188815896705426 | changed | median of the seed-mean percentiles |
| III-0800 | rr.0809.Q1 | 0,52 | 0,32 | 0.3161978867699896 | changed | median of the seed-mean percentiles |
| III-0801 | rr.0809.M1 | 0,44 | 0,44 | 0.44386334162467844 |  | median of the seed-mean percentiles |
| III-0802 | rr.0911.count | 7.101 | 7.292 | 7292 | changed | N beats of the records other than 232, RR in [0.9, 1.1) s, in whole samples |
| III-0803 | rr.0911.A1 | 0,59 | 0,52 | 0.5217169462338159 | changed | median of the seed-mean percentiles |
| III-0804 | rr.0911.B1 | 0,52 | 0,51 | 0.5081885891248733 | changed | median of the seed-mean percentiles |
| III-0805 | rr.0911.P1 | 0,50 | 0,46 | 0.4604637483966523 | changed | median of the seed-mean percentiles |
| III-0806 | rr.0911.Q1 | 0,50 | 0,43 | 0.4256046658304455 | changed | median of the seed-mean percentiles |
| III-0807 | rr.0911.M1 | 0,51 | 0,50 | 0.4995429130259158 | changed | median of the seed-mean percentiles |
| III-0808 | rr.1115.count | 4.429 | 4.429 | 4429 |  | N beats of the records other than 232, RR in [1.1, 1.5) s, in whole samples |
| III-0809 | rr.1115.A1 | 0,73 | 0,44 | 0.4442566490209835 | changed | median of the seed-mean percentiles |
| III-0810 | rr.1115.B1 | 0,67 | 0,71 | 0.7052710277724629 | changed | median of the seed-mean percentiles |
| III-0811 | rr.1115.P1 | 0,68 | 0,61 | 0.6143922160568631 | changed | median of the seed-mean percentiles |
| III-0812 | rr.1115.Q1 | 0,66 | 0,41 | 0.41163693829680176 | changed | median of the seed-mean percentiles |
| III-0813 | rr.1115.M1 | 0,47 | 0,46 | 0.4631991836214044 | changed | median of the seed-mean percentiles |
| III-0814 | rr.1530.count | 531 | 531 | 531 |  | N beats of the records other than 232, RR in [1.5, 3.0) s, in whole samples |
| III-0815 | rr.1530.A1 | 0,68 | 0,50 | 0.4977464549184684 | changed | median of the seed-mean percentiles |
| III-0816 | rr.1530.B1 | 0,67 | 0,79 | 0.7912175521398049 | changed | median of the seed-mean percentiles |
| III-0817 | rr.1530.P1 | 0,63 | 0,67 | 0.6749261219890724 | changed | median of the seed-mean percentiles |
| III-0818 | rr.1530.Q1 | 0,59 | 0,15 | 0.14877295178972583 | changed | median of the seed-mean percentiles |
| III-0819 | rr.1530.M1 | 0,11 | 0,11 | 0.105863469183834 |  | median of the seed-mean percentiles |
| III-0820 | rr.otherSVEB.count | 455 | 455 | 455 |  |  |
| III-0821 | rr.otherSVEB.A1 | 0,97 | 0,96 | 0.9597763462805876 | changed |  |
| III-0822 | rr.otherSVEB.B1 | 0,95 | 0,96 | 0.9603078427620809 | changed |  |
| III-0823 | rr.otherSVEB.P1 | 0,95 | 0,94 | 0.9399054644924917 | changed |  |
| III-0824 | rr.otherSVEB.Q1 | 0,95 | 0,96 | 0.9563322490805111 | changed |  |
| III-0825 | rr.otherSVEB.M1 | 0,96 | 0,95 | 0.9496212201741892 | changed |  |
| III-0826 | sequence.otherSVEB.rr | 0,48 | 0,48 | 0.48333332 |  |  |
| III-0827 | sequence.otherSVEB.relativeRR | 0,67 | 0,67 | 0.6689303515163402 |  |  |
| III-0828 | rr.record.123.longCount | 264 | 268 | 268 | changed |  |
| III-0829 | rr.record.123.typicalCount | 314 | 314 | 314 |  |  |
| III-0830 | rr.record.123.A1 | +0,15 | -0,08 | -0.0799370708165913 | changed | median percentile after a long RR - after a typical RR |
| III-0831 | rr.record.123.B1 | +0,15 | +0,24 | 0.24131357583746138 | changed | median percentile after a long RR - after a typical RR |
| III-0832 | rr.record.123.P1 | +0,14 | +0,13 | 0.1264536428768842 | changed | median percentile after a long RR - after a typical RR |
| III-0833 | rr.record.123.Q1 | +0,09 | +0,00 | 0.004900397559368164 | changed | median percentile after a long RR - after a typical RR |
| III-0834 | rr.record.123.M1 | -0,15 | -0,17 | -0.16572768954936185 | changed | median percentile after a long RR - after a typical RR |
| III-0835 | rr.record.202.longCount | 24 | 24 | 24 |  |  |
| III-0836 | rr.record.202.typicalCount | 565 | 565 | 565 |  |  |
| III-0837 | rr.record.202.A1 | +0,02 | +0,09 | 0.08812211663158787 | changed | median percentile after a long RR - after a typical RR |
| III-0838 | rr.record.202.B1 | -0,13 | -0,08 | -0.08332979002345675 | changed | median percentile after a long RR - after a typical RR |
| III-0839 | rr.record.202.P1 | -0,09 | -0,09 | -0.09434416877493601 |  | median percentile after a long RR - after a typical RR |
| III-0840 | rr.record.202.Q1 | -0,04 | -0,09 | -0.09403944412554655 | changed | median percentile after a long RR - after a typical RR |
| III-0841 | rr.record.202.M1 | -0,27 | -0,32 | -0.3197128501675986 | changed | median percentile after a long RR - after a typical RR |
| III-0842 | rr.record.214.longCount | 38 | 39 | 39 | changed |  |
| III-0843 | rr.record.214.typicalCount | 904 | 904 | 904 |  |  |
| III-0844 | rr.record.214.A1 | +0,00 | +0,07 | 0.06840359716818678 | changed | median percentile after a long RR - after a typical RR |
| III-0845 | rr.record.214.B1 | -0,03 | -0,11 | -0.10857764454932642 | changed | median percentile after a long RR - after a typical RR |
| III-0846 | rr.record.214.P1 | -0,03 | -0,05 | -0.053383506601186306 | changed | median percentile after a long RR - after a typical RR |
| III-0847 | rr.record.214.Q1 | +0,04 | +0,04 | 0.04010318118360717 |  | median percentile after a long RR - after a typical RR |
| III-0848 | rr.record.214.M1 | +0,13 | +0,04 | 0.04055672484781486 | changed | median percentile after a long RR - after a typical RR |
| III-0849 | rr.record.219.longCount | 139 | 139 | 139 |  |  |
| III-0850 | rr.record.219.typicalCount | 934 | 934 | 934 |  |  |
| III-0851 | rr.record.219.A1 | +0,09 | -0,07 | -0.0697429683015498 | changed | median percentile after a long RR - after a typical RR |
| III-0852 | rr.record.219.B1 | +0,14 | +0,17 | 0.168013124419783 | changed | median percentile after a long RR - after a typical RR |
| III-0853 | rr.record.219.P1 | +0,10 | +0,09 | 0.08710873000687397 | changed | median percentile after a long RR - after a typical RR |
| III-0854 | rr.record.219.Q1 | +0,08 | +0,01 | 0.00929055849650276 | changed | median percentile after a long RR - after a typical RR |
| III-0855 | rr.record.219.M1 | -0,21 | -0,23 | -0.22598167400131813 | changed | median percentile after a long RR - after a typical RR |
| III-0856 | rr.record.221.longCount | 41 | 41 | 41 |  |  |
| III-0857 | rr.record.221.typicalCount | 632 | 632 | 632 |  |  |
| III-0858 | rr.record.221.A1 | +0,18 | -0,10 | -0.1009205519059464 | changed | median percentile after a long RR - after a typical RR |
| III-0859 | rr.record.221.B1 | +0,06 | +0,10 | 0.09501031103174101 | changed | median percentile after a long RR - after a typical RR |
| III-0860 | rr.record.221.P1 | +0,04 | -0,02 | -0.022648836731367528 | changed | median percentile after a long RR - after a typical RR |
| III-0861 | rr.record.221.Q1 | +0,02 | +0,05 | 0.046495312201033256 | changed | median percentile after a long RR - after a typical RR |
| III-0862 | rr.record.221.M1 | -0,16 | -0,18 | -0.1831749473818484 | changed | median percentile after a long RR - after a typical RR |
| III-0863 | rr.record.228.longCount | 33 | 34 | 34 | changed |  |
| III-0864 | rr.record.228.typicalCount | 1.259 | 1.259 | 1259 |  |  |
| III-0865 | rr.record.228.A1 | -0,46 | -0,21 | -0.20635882390458582 | changed | median percentile after a long RR - after a typical RR |
| III-0866 | rr.record.228.B1 | -0,51 | -0,50 | -0.49644960350362477 | changed | median percentile after a long RR - after a typical RR |
| III-0867 | rr.record.228.P1 | -0,49 | -0,50 | -0.5024307105753626 | changed | median percentile after a long RR - after a typical RR |
| III-0868 | rr.record.228.Q1 | -0,28 | -0,09 | -0.09436188532431916 | changed | median percentile after a long RR - after a typical RR |
| III-0869 | rr.record.228.M1 | -0,19 | -0,25 | -0.2537364202648979 | changed | median percentile after a long RR - after a typical RR |
| III-0870 | rr.record.231.longCount | 427 | 427 | 427 |  |  |
| III-0871 | rr.record.231.typicalCount | 1.136 | 1.136 | 1136 |  |  |
| III-0872 | rr.record.231.A1 | +0,36 | -0,34 | -0.3449837362076663 | changed | median percentile after a long RR - after a typical RR |
| III-0873 | rr.record.231.B1 | +0,39 | +0,59 | 0.58664101310316 | changed | median percentile after a long RR - after a typical RR |
| III-0874 | rr.record.231.P1 | +0,38 | +0,46 | 0.46316375052263825 | changed | median percentile after a long RR - after a typical RR |
| III-0875 | rr.record.231.Q1 | +0,31 | -0,01 | -0.014977570848481003 | changed | median percentile after a long RR - after a typical RR |
| III-0876 | rr.record.231.M1 | -0,16 | -0,15 | -0.14597373698719446 | changed | median percentile after a long RR - after a typical RR |
| III-0877 | rr.record.mean.A1 | +0,05 | -0,09 | -0.09220249104808072 | changed | 7 records, equal weight |
| III-0878 | rr.record.mean.B1 | +0,01 | +0,06 | 0.05751728375939106 | changed | 7 records, equal weight |
| III-0879 | rr.record.mean.P1 | +0,01 | +0,00 | 0.0005598429605062864 | changed | 7 records, equal weight |
| III-0880 | rr.record.mean.Q1 | +0,03 | -0,01 | -0.014655635836833622 | changed | 7 records, equal weight |
| III-0881 | rr.record.mean.M1 | -0,15 | -0,18 | -0.17910722764348636 | changed | 7 records, equal weight |
| III-0882 | rr.record.ci.A1 · lower | -0,14 | -0,20 | -0.19778047069328403 | changed | 20,000 resamples of the 7 records, seed 2026 |
| III-0883 | rr.record.ci.A1 · upper | +0,20 | +0,01 | 0.007784107647778408 | changed | 20,000 resamples of the 7 records, seed 2026 |
| III-0884 | rr.record.ci.B1 · lower | -0,20 | -0,17 | -0.17352069343586657 | changed | 20,000 resamples of the 7 records, seed 2026 |
| III-0885 | rr.record.ci.B1 · upper | +0,19 | +0,29 | 0.2860843085028301 | changed | 20,000 resamples of the 7 records, seed 2026 |
| III-0886 | rr.record.ci.P1 · lower | -0,19 | -0,20 | -0.20030178876406307 | changed | 20,000 resamples of the 7 records, seed 2026 |
| III-0887 | rr.record.ci.P1 · upper | +0,17 | +0,20 | 0.19661472174387543 | changed | 20,000 resamples of the 7 records, seed 2026 |
| III-0888 | rr.record.ci.Q1 · lower | -0,10 | -0,06 | -0.05673497155734543 | changed | 20,000 resamples of the 7 records, seed 2026 |
| III-0889 | rr.record.ci.Q1 · upper | +0,16 | +0,02 | 0.02340912979346552 | changed | 20,000 resamples of the 7 records, seed 2026 |
| III-0890 | rr.record.ci.M1 · lower | -0,21 | -0,25 | -0.24860722612492497 | changed | 20,000 resamples of the 7 records, seed 2026 |
| III-0891 | rr.record.ci.M1 · upper | -0,04 | -0,09 | -0.09367397702112926 | changed | 20,000 resamples of the 7 records, seed 2026 |
| III-0892 | rr.eligible.count | 7 | 7 | 7 |  | records other than 232 with >= 20 N beats after RR >= 1.3 s and >= 20 after RR in [0.8, 1.1) s, in whole samples; 232 would not qualify |
| III-0893 | rr.negative.countWords | 6 | 6 | 6 |  | records with M1's difference < 0 |
| III-0894 | rr.positive.record | 214 | 214 | 214 |  | 1 record(s) with M1's difference > 0 |

## Firing rates · 4.8

| Identifier | Key | Thesis now | New | Full precision | | Note |
|---|---|---|---|---|---|---|
| III-0895 | firing.M1.ds1 | 2,6 | 2,6 | 2.584666542346542 |  | morph-robust-multi, mean over seeds 69, 420, 2026 |
| III-0896 | firing.M1.excitatory.range · lower | 2,8 | 2,8 | 2.778702564102564 |  | per seed: 2.779, 2.843, 3.058 |
| III-0897 | firing.M1.excitatory.range · upper | 3,1 | 3,1 | 3.0583878787878795 |  | per seed: 2.779, 2.843, 3.058 |
| III-0898 | firing.M1.inhibitory.range · lower | 0,9 | 0,9 | 0.9332419580419582 |  | per seed: 1.795, 1.320, 0.933 |
| III-0899 | firing.M1.inhibitory.range · upper | 1,8 | 1,8 | 1.795008857808858 |  | per seed: 1.795, 1.320, 0.933 |
| III-0900 | firing.M1.silent.pct · lower | 35 | 35 | 34.81481481481481 |  | per seed: 37.037, 37.037, 34.815 |
| III-0901 | firing.M1.silent.pct · upper | 37 | 37 | 37.03703703703703 |  | per seed: 37.037, 37.037, 34.815 |
| III-0902 | firing.M1.active.range · lower | 85 | 85 | 85 |  | per seed: 85, 85, 88 |
| III-0903 | firing.M1.active.range · upper | 88 | 88 | 88 |  | per seed: 85, 85, 88 |
| III-0904 | firing.P1.seed2026 | 11,5 | 11,7 | 11.71173066117556 | changed | morph-robust-multi |

## Record 232's effect on F1 and AUC · 4.9

| Identifier | Key | Thesis now | New | Full precision | | Note |
|---|---|---|---|---|---|---|
| III-0905 | auc.A1.232 | 0,586 | 0,369 | 0.3689372935803538 | changed | SVEB of 232 against all N and VEB of DS2 |
| III-0906 | auc.A1.other | 0,825 | 0,882 | 0.882184574148314 | changed | SVEB of the other records against all N and VEB of DS2 |
| III-0907 | drop232.A1.f1 | 0,204 | 0,194 | 0.1935953420669578 | changed |  |
| III-0908 | auc.B1.232 | 0,651 | 0,609 | 0.6091226112804425 | changed | SVEB of 232 against all N and VEB of DS2 |
| III-0909 | auc.B1.other | 0,831 | 0,858 | 0.8578417352297399 | changed | SVEB of the other records against all N and VEB of DS2 |
| III-0910 | drop232.B1.f1 | 0,167 | 0,191 | 0.19077439593413806 | changed |  |
| III-0911 | auc.B2.232 | 0,650 | 0,616 | 0.6163588190933936 | changed | SVEB of 232 against all N and VEB of DS2 |
| III-0912 | auc.B2.other | 0,828 | 0,860 | 0.8600706268188086 | changed | SVEB of the other records against all N and VEB of DS2 |
| III-0913 | drop232.B2.f1 | 0,162 | 0,190 | 0.1901018153723765 | changed |  |
| III-0914 | auc.Q1.232 | 0,626 | 0,423 | 0.42342557421481786 | changed | SVEB of 232 against all N and VEB of DS2 |
| III-0915 | auc.Q1.other | 0,840 | 0,894 | 0.8937690404181392 | changed | SVEB of the other records against all N and VEB of DS2 |
| III-0916 | drop232.Q1.f1 | 0,160 | 0,260 | 0.2595049949910637 | changed |  |
| III-0917 | auc.Q2.232 | 0,632 | 0,341 | 0.3411088985557254 | changed | SVEB of 232 against all N and VEB of DS2 |
| III-0918 | auc.Q2.other | 0,820 | 0,902 | 0.9024101923163798 | changed | SVEB of the other records against all N and VEB of DS2 |
| III-0919 | drop232.Q2.f1 | 0,154 | 0,281 | 0.281008099164362 | changed |  |
| III-0920 | auc.P1.232 | 0,680 | 0,627 | 0.6272667662977611 | changed | SVEB of 232 against all N and VEB of DS2 |
| III-0921 | auc.P1.other | 0,840 | 0,837 | 0.8366466160942814 | changed | SVEB of the other records against all N and VEB of DS2 |
| III-0922 | drop232.P1.f1 | 0,158 | 0,142 | 0.14185013335715338 | changed |  |
| III-0923 | auc.P2.232 | 0,678 | 0,632 | 0.6321986783549387 | changed | SVEB of 232 against all N and VEB of DS2 |
| III-0924 | auc.P2.other | 0,839 | 0,837 | 0.8369201502267805 | changed | SVEB of the other records against all N and VEB of DS2 |
| III-0925 | drop232.P2.f1 | 0,153 | 0,139 | 0.1388709961945179 | changed |  |
| III-0926 | auc.M1.232 | 0,360 | 0,366 | 0.3657114102010057 | changed | SVEB of 232 against all N and VEB of DS2 |
| III-0927 | auc.M1.other | 0,914 | 0,909 | 0.9091597331378084 | changed | SVEB of the other records against all N and VEB of DS2 |
| III-0928 | drop232.M1.f1 | 0,226 | 0,201 | 0.20098681831891052 | changed |  |
| III-0929 | auc.M2.232 | 0,574 | 0,391 | 0.3909199965972681 | changed | SVEB of 232 against all N and VEB of DS2 |
| III-0930 | auc.M2.other | 0,832 | 0,911 | 0.9110238224584172 | changed | SVEB of the other records against all N and VEB of DS2 |
| III-0931 | drop232.M2.f1 | 0,142 | 0,203 | 0.20275305042197697 | changed |  |
| III-0932 | drop232.M1.auc | 0,913 | 0,908 | 0.9084855730049939 | changed |  |
| III-0933 | drop232.B1.auc | 0,830 | 0,858 | 0.8578986723957703 | changed |  |

## Position in the SVEB runs · 4.9

| Identifier | Key | Thesis now | New | Full precision | | Note |
|---|---|---|---|---|---|---|
| III-0934 | sequence.first.count | 276 | 276 | 276 |  |  |
| III-0935 | sequence.length.median | 4 | 4 | 4.0 |  |  |
| III-0936 | sequence.length.max | 36 | 36 | 36 |  |  |
| III-0937 | sequence.singleton.count | 18 | 18 | 18 |  |  |
| III-0938 | sequence.later.count | 1.106 | 1.106 | 1106 |  |  |
| III-0939 | sequence.later.pct | 80% | 80% | 80.02894356005788 |  | 1106 of 1382 |
| III-0940 | sequence.232.totalN | 398 | 398 | 398 |  |  |
| III-0941 | sequence.232.groupedN | 397 | 397 | 397 |  |  |
| III-0942 | sequence.first.rr | 0,69 | 0,69 | 0.6861111 |  |  |
| III-0943 | sequence.first.relativeRR | 0,66 | 0,66 | 0.6587906504198142 |  | median of RR / local mean RR (10 intervals, its own included) |
| III-0944 | sequence.first.B1 | 0,75 | 0,68 | 0.6809107723706869 | changed | median of the seed-mean percentiles |
| III-0945 | sequence.first.Q1 | 0,74 | 0,60 | 0.5974729113959932 | changed | median of the seed-mean percentiles |
| III-0946 | sequence.first.M1 | 0,71 | 0,69 | 0.6854391223930097 | changed | median of the seed-mean percentiles |
| III-0947 | sequence.second.count | 258 | 258 | 258 |  |  |
| III-0948 | sequence.second.rr | 0,74 | 0,74 | 0.7416667 |  |  |
| III-0949 | sequence.second.relativeRR | 0,73 | 0,73 | 0.7256695838023999 |  | median of RR / local mean RR (10 intervals, its own included) |
| III-0950 | sequence.second.B1 | 0,71 | 0,64 | 0.6408749140747354 | changed | median of the seed-mean percentiles |
| III-0951 | sequence.second.Q1 | 0,68 | 0,37 | 0.3665872965254304 | changed | median of the seed-mean percentiles |
| III-0952 | sequence.second.M1 | 0,27 | 0,28 | 0.2811226623013089 | changed | median of the seed-mean percentiles |
| III-0953 | sequence.thirdToNinth.count | 728 | 728 | 728 |  |  |
| III-0954 | sequence.thirdToNinth.rr | 0,73 | 0,73 | 0.73333335 |  |  |
| III-0955 | sequence.thirdToNinth.relativeRR | 0,75 | 0,75 | 0.7520497302798982 |  | median of RR / local mean RR (10 intervals, its own included) |
| III-0956 | sequence.thirdToNinth.B1 | 0,62 | 0,58 | 0.5810390401882206 | changed | median of the seed-mean percentiles |
| III-0957 | sequence.thirdToNinth.Q1 | 0,65 | 0,39 | 0.38797825825059706 | changed | median of the seed-mean percentiles |
| III-0958 | sequence.thirdToNinth.M1 | 0,25 | 0,26 | 0.2555151618229621 | changed | median of the seed-mean percentiles |
| III-0959 | sequence.tenthOrLater.count | 120 | 120 | 120 |  |  |
| III-0960 | sequence.tenthOrLater.rr | 0,74 | 0,74 | 0.74444443 |  |  |
| III-0961 | sequence.tenthOrLater.relativeRR | 1,01 | 1,01 | 1.0072786789343582 |  | median of RR / local mean RR (10 intervals, its own included) |
| III-0962 | sequence.tenthOrLater.B1 | 0,65 | 0,59 | 0.5941953497601179 | changed | median of the seed-mean percentiles |
| III-0963 | sequence.tenthOrLater.Q1 | 0,62 | 0,38 | 0.3836129004825989 | changed | median of the seed-mean percentiles |
| III-0964 | sequence.tenthOrLater.M1 | 0,28 | 0,29 | 0.29453409018432297 | changed | median of the seed-mean percentiles |
| III-0965 | sequence.normalAfterSVEB.count | 275 | 275 | 275 |  |  |
| III-0966 | sequence.normalAfterSVEB.rr | 1,90 | 1,90 | 1.8972223 |  |  |
| III-0967 | sequence.normalAfterSVEB.relativeRR | 1,85 | 1,85 | 1.8520394542483969 |  | median of RR / local mean RR (10 intervals, its own included) |
| III-0968 | sequence.normalAfterSVEB.B1 | 0,59 | 0,64 | 0.6391564087845739 | changed | median of the seed-mean percentiles |
| III-0969 | sequence.normalAfterSVEB.Q1 | 0,51 | 0,51 | 0.5145098539447669 |  | median of the seed-mean percentiles |
| III-0970 | sequence.normalAfterSVEB.M1 | 0,13 | 0,12 | 0.11507253155317447 | changed | median of the seed-mean percentiles |
| III-0971 | sequence.normalAfterNormal.count | 122 | 122 | 122 |  |  |
| III-0972 | sequence.normalAfterNormal.rr | 1,40 | 1,40 | 1.4 |  |  |
| III-0973 | sequence.normalAfterNormal.relativeRR | 1,24 | 1,24 | 1.2373216405380907 |  | median of RR / local mean RR (10 intervals, its own included) |
| III-0974 | sequence.normalAfterNormal.B1 | 0,59 | 0,68 | 0.6781292741175386 | changed | median of the seed-mean percentiles |
| III-0975 | sequence.normalAfterNormal.Q1 | 0,54 | 0,50 | 0.5040358299494724 | changed | median of the seed-mean percentiles |
| III-0976 | sequence.normalAfterNormal.M1 | 0,26 | 0,24 | 0.23834782547072872 | changed | median of the seed-mean percentiles |
| III-0977 | sequence.otherN.rr | 0,79 | 0,79 | 0.7861111 |  |  |
| III-0978 | sequence.otherN.relativeRR | 1,00 | 1,00 | 1.0011942746178983 |  | median of RR / local mean RR (10 intervals, its own included) |
| III-0979 | sequence.otherN.B1 | 0,52 | 0,52 | 0.5182941088929991 |  | median of the seed-mean percentiles |
| III-0980 | sequence.otherN.Q1 | 0,50 | 0,45 | 0.4480090141803261 | changed | median of the seed-mean percentiles |
| III-0981 | sequence.otherN.M1 | 0,49 | 0,49 | 0.48797754958862166 |  | median of the seed-mean percentiles |

## Calibration, recall and the simulator · 4.10

| Identifier | Key | Thesis now | New | Full precision | | Note |
|---|---|---|---|---|---|---|
| III-0982 | calibration.ecg.beforeHz | 115 | 115 | 115.33174282453395 |  | morph-robust-multi, input size 0.12 |
| III-0983 | calibration.ecg.afterHz | 8,19 | 8,08 | 8.076780656888024 | changed | morph-robust-multi, input size 0.005488 |
| III-0984 | calibration.poisson.referenceHz | 8,14 | 8,14 | 8.144640486959462 |  | Maass's own Poisson input |
| III-0985 | calibration.maxRank.g | 3 | 3 | 3.0 |  | largest mean gap |
| III-0986 | calibration.chosen.relative | một nửa | 0,45 | 0.4460504959202247 | changed | g / Maass's own g (g_maass), mean over seeds: 2026 0.443, 69 0.442, 420 0.453 |
| III-0987 | recall.full.earlySegments | 3 | 1 | 1 | changed | at Maass's scale; high = accuracy >= 0.75, in every seed; of the 3 earlier segments |
| III-0988 | recall.last.original.full · lower | 0,90 | 0,99 | 0.986 | changed | last segment, per seed: 1.000, 0.996, 0.986 |
| III-0989 | recall.last.original.full · upper | 0,94 | 1,00 | 1.0 | changed | last segment, per seed: 1.000, 0.996, 0.986 |
| III-0990 | recall.last.original.ablated · lower | 0,84 | 0,98 | 0.98 | changed | last segment, per seed: 1.000, 0.996, 0.980 |
| III-0991 | recall.last.original.ablated · upper | 0,90 | 1,00 | 1.0 | changed | last segment, per seed: 1.000, 0.996, 0.980 |
| III-0992 | recall.last.ecg.full · lower | 0,88 | 1,00 | 1.0 | changed | last segment, per seed: 1.000, 1.000, 1.000 |
| III-0993 | recall.last.ecg.full · upper | 0,93 | 1,00 | 1.0 | changed | last segment, per seed: 1.000, 1.000, 1.000 |
| III-0994 | recall.last.ecg.ablated · lower | 0,82 | 1,00 | 1.0 | changed | last segment, per seed: 1.000, 1.000, 1.000 |
| III-0995 | recall.last.ecg.ablated · upper | 0,88 | 1,00 | 1.0 | changed | last segment, per seed: 1.000, 1.000, 1.000 |
| III-0996 | recall.ablated.exceptionSegments | 1 | 7 | 7 | changed | at Maass's scale; high = accuracy >= 0.75; (seed, earlier segment) cases without loops |
| III-0997 | recall.ablated.exceptionSeeds | 1 | 3 | 3 | changed | at Maass's scale; high = accuracy >= 0.75 |
| III-0998 | recall.full.accuracy · lower | 0,79 | 0,57 | 0.574 | changed | earlier segments, every seed, at Maass's scale; at M1's settings 0.578-0.902 |
| III-0999 | recall.full.accuracy · upper | 0,88 | 1,00 | 1.0 | changed | earlier segments, every seed, at Maass's scale; at M1's settings 0.578-0.902 |
| III-1000 | recall.ablated.accuracy · lower | 0,49 | 0,51 | 0.508 | changed | earlier segments without loops, the high cases left out; at M1's settings 0.554-0.638, 3 high case(s) |
| III-1001 | recall.ablated.accuracy · upper | 0,62 | 0,70 | 0.704 | changed | earlier segments without loops, the high cases left out; at M1's settings 0.554-0.638, 3 high case(s) |
| III-1001.1 | recall.ecg.full.seed2026.position1 |  | 0,826 | 0.826 |  | new: not in the thesis yet; M1's settings: 413 of 500 test inputs right |
| III-1001.2 | recall.ecg.full.seed2026.position2 |  | 0,596 | 0.596 |  | new: not in the thesis yet; M1's settings: 298 of 500 test inputs right |
| III-1001.3 | recall.ecg.full.seed2026.position3 |  | 0,594 | 0.594 |  | new: not in the thesis yet; M1's settings: 297 of 500 test inputs right |
| III-1001.4 | recall.ecg.full.seed69.position1 |  | 0,612 | 0.612 |  | new: not in the thesis yet; M1's settings: 306 of 500 test inputs right |
| III-1001.5 | recall.ecg.full.seed69.position2 |  | 0,578 | 0.578 |  | new: not in the thesis yet; M1's settings: 289 of 500 test inputs right |
| III-1001.6 | recall.ecg.full.seed69.position3 |  | 0,670 | 0.67 |  | new: not in the thesis yet; M1's settings: 335 of 500 test inputs right |
| III-1001.7 | recall.ecg.full.seed420.position1 |  | 0,902 | 0.902 |  | new: not in the thesis yet; M1's settings: 451 of 500 test inputs right |
| III-1001.8 | recall.ecg.full.seed420.position2 |  | 0,816 | 0.816 |  | new: not in the thesis yet; M1's settings: 408 of 500 test inputs right |
| III-1001.9 | recall.ecg.full.seed420.position3 |  | 0,798 | 0.798 |  | new: not in the thesis yet; M1's settings: 399 of 500 test inputs right |
| III-1001.10 | recall.ecg.ablated.seed2026.position1 |  | 0,590 | 0.59 |  | new: not in the thesis yet; M1's settings: 295 of 500 test inputs right |
| III-1001.11 | recall.ecg.ablated.seed2026.position2 |  | 0,554 | 0.554 |  | new: not in the thesis yet; M1's settings: 277 of 500 test inputs right |
| III-1001.12 | recall.ecg.ablated.seed2026.position3 |  | 0,626 | 0.626 |  | new: not in the thesis yet; M1's settings: 313 of 500 test inputs right |
| III-1001.13 | recall.ecg.ablated.seed69.position1 |  | 0,574 | 0.574 |  | new: not in the thesis yet; M1's settings: 287 of 500 test inputs right |
| III-1001.14 | recall.ecg.ablated.seed69.position2 |  | 0,554 | 0.554 |  | new: not in the thesis yet; M1's settings: 277 of 500 test inputs right |
| III-1001.15 | recall.ecg.ablated.seed69.position3 |  | 0,638 | 0.638 |  | new: not in the thesis yet; M1's settings: 319 of 500 test inputs right |
| III-1001.16 | recall.ecg.ablated.seed420.position1 |  | 0,780 | 0.78 |  | new: not in the thesis yet; M1's settings: 390 of 500 test inputs right |
| III-1001.17 | recall.ecg.ablated.seed420.position2 |  | 0,806 | 0.806 |  | new: not in the thesis yet; M1's settings: 403 of 500 test inputs right |
| III-1001.18 | recall.ecg.ablated.seed420.position3 |  | 0,772 | 0.772 |  | new: not in the thesis yet; M1's settings: 386 of 500 test inputs right |
| III-1001.19 | recall.ecg.difference.seed2026.position1 |  | +0,236 | 0.236 |  | new: not in the thesis yet; with minus without the loops, same seed and position |
| III-1001.20 | recall.ecg.difference.seed2026.position2 |  | +0,042 | 0.041999999999999926 |  | new: not in the thesis yet; with minus without the loops, same seed and position |
| III-1001.21 | recall.ecg.difference.seed2026.position3 |  | -0,032 | -0.03200000000000003 |  | new: not in the thesis yet; with minus without the loops, same seed and position |
| III-1001.22 | recall.ecg.difference.seed69.position1 |  | +0,038 | 0.038000000000000034 |  | new: not in the thesis yet; with minus without the loops, same seed and position |
| III-1001.23 | recall.ecg.difference.seed69.position2 |  | +0,024 | 0.02399999999999991 |  | new: not in the thesis yet; with minus without the loops, same seed and position |
| III-1001.24 | recall.ecg.difference.seed69.position3 |  | +0,032 | 0.03200000000000003 |  | new: not in the thesis yet; with minus without the loops, same seed and position |
| III-1001.25 | recall.ecg.difference.seed420.position1 |  | +0,122 | 0.122 |  | new: not in the thesis yet; with minus without the loops, same seed and position |
| III-1001.26 | recall.ecg.difference.seed420.position2 |  | +0,010 | 0.009999999999999898 |  | new: not in the thesis yet; with minus without the loops, same seed and position |
| III-1001.27 | recall.ecg.difference.seed420.position3 |  | +0,026 | 0.026000000000000023 |  | new: not in the thesis yet; with minus without the loops, same seed and position |
| III-1001.28 | recall.ecg.full.earlySegments |  | 0 | 0 |  | new: not in the thesis yet; at M1's settings; high = accuracy >= 0.75, in every seed; of the 3 earlier segments |
| III-1001.29 | recall.ecg.full.accuracy · lower |  | 0,58 | 0.578 |  | new: not in the thesis yet; earlier segments, every seed, at M1's settings |
| III-1001.30 | recall.ecg.full.accuracy · upper |  | 0,90 | 0.902 |  | new: not in the thesis yet; earlier segments, every seed, at M1's settings |
| III-1001.31 | recall.ecg.ablated.exceptionSegments |  | 3 | 3 |  | new: not in the thesis yet; at M1's settings; high = accuracy >= 0.75; (seed, earlier segment) cases without loops |
| III-1001.32 | recall.ecg.ablated.exceptionSeeds |  | 1 | 1 |  | new: not in the thesis yet; at M1's settings; high = accuracy >= 0.75 |
| III-1001.33 | recall.ecg.ablated.accuracy · lower |  | 0,55 | 0.554 |  | new: not in the thesis yet; earlier segments without loops, the high cases left out (the rule at Maass's scale) |
| III-1001.34 | recall.ecg.ablated.accuracy · upper |  | 0,64 | 0.638 |  | new: not in the thesis yet; earlier segments without loops, the high cases left out (the rule at Maass's scale) |
| III-1001.35 | recall.ecg.ablated.all · lower |  | 0,55 | 0.554 |  | new: not in the thesis yet; earlier segments without loops, every case |
| III-1001.36 | recall.ecg.ablated.all · upper |  | 0,81 | 0.806 |  | new: not in the thesis yet; earlier segments without loops, every case |
| III-1002 | sim.batch.ecg.diff | 0 | 0 | 0 |  | stacked against plain |
| III-1003 | sim.batch.ecg.n | 42.945 | 49.458 | 49458 | changed | (seed, beat) pairs: 16,486 beats x 3 seeds |
| III-1004 | sim.batch.maass.diff | 0 | 0 | 0 |  | stacked against plain |
| III-1005 | sim.batch.maass.n | 5.726 | 49.458 | 49458 | changed | (seed, beat) pairs: 16,486 beats x 3 seeds |
| III-1006 | sim.segment.maass.n | 5.726 | 49.458 | 49458 | changed | (seed, beat) pairs: 16,486 beats x 3 seeds |
| III-1007 | sim.segment.ecg.diff | 15 | 0 | 0 | changed | chunked against plain |
| III-1008 | sim.segment.ecg.n | 2.863 | 49.458 | 49458 | changed | (seed, beat) pairs: 16,486 beats x 3 seeds |
| III-1009 | sim.segment.maass.diff | 0 | 0 | 0 |  | chunked against stacked |
| III-1010 | calibration.chosen.g | 2,143 | 2,143 | 2.142857142857143 |  | smallest tied g (one-standard-error rule) |
| III-1011 | calibration.chosen.input | 0,0056 | 0,0055 | 0.005488288001166561 | changed |  |
| III-1012 | sim.maass.open64.exceedances | 0 | 0 | 0 |  | largest difference 1.17e-14, tolerance 1e-9 |
| III-1013 | sim.ecg.maxError | 10^-6 | 7 × 10^-7 | 6.697340673156305e-07 | changed | largest of paper_u 6.70e-07, paper_I1 3.13e-07 |
| III-1014 | sim.maass.maxVoltageError | 2 × 10^-5 | 2 × 10^-5 | 2.4643506425725548e-05 |  | voltage, in thresholds |
| III-1015 | sim.maass.maxResourceError | 2 × 10^-4 | 2 × 10^-4 | 0.0001548723573652211 |  | resources R (q: 7.33e-05) |
| III-1016 | sim.maass.recoveryFactor | 0,9999 | 0,9999 | 0.9999098164765908 |  | exp(-h / D) at the E->E mean D = 1.1 s; other types: EI 0.99921, IE 0.99986, II 0.99931 |
| III-1017 | sim.stepsPerBeat | 18.200 | 18.200 | 18200 |  | 650 steps x 28 sub-steps |
| III-1018 | sim.threshold.millionPerBeat | 2,5 | 2,5 | 2.457 |  | 135 neurons x 18200 sub-steps / 10^6 |
| III-1019 | sim.threshold.diffPerBeat · lower | 1 | 0 | 0 | changed | 1 flip(s) in total over the check's 3 beats (one DS2 beat per class); deduced per beat |
| III-1020 | sim.threshold.diffPerBeat · upper | 2 | 1 | 1 | changed | 1 flip(s) in total over the check's 3 beats (one DS2 beat per class); deduced per beat |
| III-1021 | sim.input.morph.diff | 0 | 0 | 0 |  | final/DS1: 0 of 200 beats differ, final/DS2: 0 of 200 beats differ, cv-r1f1/DS1: 0 of 200 beats differ |
| III-1022 | sim.input.morph.n | 3.000 | 200 | 200 | changed | beats in each of final/DS1, final/DS2, cv-r1f1/DS1 |

## Configuration numbers LaTeX takes from the ranks · 4.2

| Identifier | Key | Thesis now | New | Full precision | | Note |
|---|---|---|---|---|---|---|
| III-1024 | selection.P1.top1 | 11 | 11 | 11 |  |  |
| III-1025 | selection.P1.top2 | 12 | 12 | 12 |  |  |
| III-1026 | selection.P1.top3 | 23 | 23 | 23 |  |  |
| III-1027 | selection.P1.top4 | 24 | 24 | 24 |  |  |
| III-1028 | selection.M1.top1 | 11 | 11 | 11 |  |  |
| III-1029 | selection.M1.top2 | 23 | 24 | 24 | changed |  |
| III-1030 | selection.M1.top3 | 12 | 23 | 23 | changed |  |
| III-1031 | selection.M1.top4 | 24 | 12 | 12 | changed |  |

## Values computed when building tables or writing results

| Identifier | Key | Thesis now | New | Full precision | | Note |
|---|---|---|---|---|---|---|
| III-1032 | hieuDiemF: drop201.A1.f1 - ds2.A1.sveb.f1 | -0,003 | -0,013 | -0.013352750956707404 | changed | drop201.A1.f1 - ds2.A1.sveb.f1, each rounded first; difference of the two values rounded as printed |
| III-1033 | hieuDiemF: drop201.A1.macro - ds2.A1.macro | -0,001 | +0,006 | 0.005780074010941383 | changed | drop201.A1.macro - ds2.A1.macro, each rounded first; difference of the two values rounded as printed |
| III-1034 | hieuDiemF: drop201.B1.f1 - ds2.B1.sveb.f1 | -0,002 | -0,043 | -0.04276363254767346 | changed | drop201.B1.f1 - ds2.B1.sveb.f1, each rounded first; difference of the two values rounded as printed |
| III-1035 | hieuDiemF: drop201.B1.macro - ds2.B1.macro | -0,001 | 0,000 | 0.00012211795568672912 | changed | drop201.B1.macro - ds2.B1.macro, each rounded first; difference of the two values rounded as printed |
| III-1036 | hieuDiemF: drop201.B2.f1 - ds2.B2.sveb.f1 | -0,002 | -0,041 | -0.04071518840759415 | changed | drop201.B2.f1 - ds2.B2.sveb.f1, each rounded first; difference of the two values rounded as printed |
| III-1037 | hieuDiemF: drop201.B2.macro - ds2.B2.macro | -0,001 | -0,004 | -0.003957148377072062 | changed | drop201.B2.macro - ds2.B2.macro, each rounded first; difference of the two values rounded as printed |
| III-1038 | hieuDiemF: drop201.Q1.f1 - ds2.Q1.sveb.f1 | -0,003 | +0,003 | 0.002876285158846706 | changed | drop201.Q1.f1 - ds2.Q1.sveb.f1, each rounded first; difference of the two values rounded as printed |
| III-1039 | hieuDiemF: drop201.Q1.macro - ds2.Q1.macro | -0,002 | +0,005 | 0.005517061345433394 | changed | drop201.Q1.macro - ds2.Q1.macro, each rounded first; difference of the two values rounded as printed |
| III-1040 | hieuDiemF: drop201.Q2.f1 - ds2.Q2.sveb.f1 | -0,002 | +0,010 | 0.009482390790216705 | changed | drop201.Q2.f1 - ds2.Q2.sveb.f1, each rounded first; difference of the two values rounded as printed |
| III-1041 | hieuDiemF: drop201.Q2.macro - ds2.Q2.macro | -0,001 | +0,007 | 0.007274298062954099 | changed | drop201.Q2.macro - ds2.Q2.macro, each rounded first; difference of the two values rounded as printed |
| III-1042 | hieuDiemF: drop201.P1.f1 - ds2.P1.sveb.f1 | 0,000 | -0,025 | -0.025353567246534064 | changed | drop201.P1.f1 - ds2.P1.sveb.f1, each rounded first; difference of the two values rounded as printed |
| III-1043 | hieuDiemF: drop201.P1.macro - ds2.P1.macro | 0,000 | +0,008 | 0.007966473684444142 | changed | drop201.P1.macro - ds2.P1.macro, each rounded first; difference of the two values rounded as printed |
| III-1044 | hieuDiemF: drop201.P2.f1 - ds2.P2.sveb.f1 | -0,001 | -0,026 | -0.026637612895530238 | changed | drop201.P2.f1 - ds2.P2.sveb.f1, each rounded first; difference of the two values rounded as printed |
| III-1045 | hieuDiemF: drop201.P2.macro - ds2.P2.macro | -0,001 | +0,010 | 0.010008007492545934 | changed | drop201.P2.macro - ds2.P2.macro, each rounded first; difference of the two values rounded as printed |
| III-1046 | hieuDiemF: drop201.M1.f1 - ds2.M1.sveb.f1 | -0,007 | -0,050 | -0.050163315776124276 | changed | drop201.M1.f1 - ds2.M1.sveb.f1, each rounded first; difference of the two values rounded as printed |
| III-1047 | hieuDiemF: drop201.M1.macro - ds2.M1.macro | -0,004 | -0,025 | -0.024677705383320703 | changed | drop201.M1.macro - ds2.M1.macro, each rounded first; difference of the two values rounded as printed |
| III-1048 | hieuDiemF: drop201.M2.f1 - ds2.M2.sveb.f1 | +0,002 | -0,051 | -0.051685859502739295 | changed | drop201.M2.f1 - ds2.M2.sveb.f1, each rounded first; difference of the two values rounded as printed |
| III-1049 | hieuDiemF: drop201.M2.macro - ds2.M2.macro | +0,001 | -0,022 | -0.02230126357927298 | changed | drop201.M2.macro - ds2.M2.macro, each rounded first; difference of the two values rounded as printed |
| III-1050 | hieuDiemF: drop201.M1.f1 - drop201.B1.f1 | +0,059 | +0,021 | 0.021047961258300635 | changed | drop201.M1.f1 - drop201.B1.f1, each rounded first; difference of the two values rounded as printed |
| III-1051 | hieuDiemF: drop201.M1.f1 - drop201.P1.f1 | +0,061 | +0,028 | 0.02859222691889364 | changed | drop201.M1.f1 - drop201.P1.f1, each rounded first; difference of the two values rounded as printed |
| III-1052 | hieuDiemF: drop201.M1.f1 - drop201.Q1.f1 | +0,064 | -0,039 | -0.03877124813984781 | changed | drop201.M1.f1 - drop201.Q1.f1, each rounded first; difference of the two values rounded as printed |
| III-1053 | hieuDiemF: drop201.M1.f1 - drop201.M2.f1 | +0,065 | -0,037 | -0.036476579799658196 | changed | drop201.M1.f1 - drop201.M2.f1, each rounded first; difference of the two values rounded as printed |
| III-1054 | hieuDiemF: drop201.M1.f1 - drop201.A1.f1 | +0,049 | +0,001 | 0.0013954685939082112 | changed | drop201.M1.f1 - drop201.A1.f1, each rounded first; difference of the two values rounded as printed |
| III-1055 | soMinMaxRR (smallest) | 0,95 | 0,94 | 0.9399054644924917 | changed | minimum over A1,B1,P1,M1 |
| III-1056 | soMinMaxRR (largest) | 0,97 | 0,96 | 0.9603078427620809 | changed | maximum over A1,B1,P1,M1 |

## Problems

- none
