# The thesis as specification: notes for the review

The code implements Chapter 3 of the thesis draft. Below: where the code follows the thesis rather than the
authors' code or the previous notebook, the details the code had to fix that the thesis does not state, and the
thesis results the run does not produce.

## 1. Where the code follows the thesis, not the authors' code or the previous notebook

1. **Record 114 reads MLII by name (3.2).** The thesis says only MLII is used and that record 114 has its two
   signals swapped. The authors' `load_ecg` takes the first signal, which in record 114 is V5; the previous notebook
   did the same. Here MLII is chosen by name, so record 114's beats (a DS1 record) differ from the previous runs.
2. **One normalisation path (3.3).** Robust: the percentiles of the split's training beats, applied by the authors'
   `robust_minmax_apply` (float32) in every split. The previous notebook used float64 on the final split for the
   liquids (the authors' script 01) and float32 elsewhere.
3. **A_in over all training beats (3.4).** The previous notebook measured it on 5,000 of them.
4. **Rate coding's random spikes** are drawn per batch of `SIMULATION_BATCH_COUNT` beats with a seed from the front end, split,
   set and batch, so A1 and every liquid model see the same spikes (3.7: the same encoded input). The seeds differ
   from the previous notebook's.
5. Dropped from the previous notebook: the replication checks (`REPLICATION_DIR`, `T1_ROWS`), the factor ladder.
6. Added to the run, since the thesis reports them as methods: the memory test at Maass's own scaling (3.4) next
   to M1's settings, and M1's forgetting time (4.8.1).
7. **Q1 and Q2 are model rows of the design** (Section 3.7, Table 3.7): Q1 is Maass's liquid fed per beat exactly
   as Section 3.5 defines per beat (each beat from rest, 650 steps, input silent after the segment), through the same
   selection as B1: all 24 configurations on the CV splits, its own two picks (3.8.1). For a seed its liquid is M1's
   network (the same neurons and recurrent synapses) with as many input channels as the encoding has (200, 64 or 10),
   at its front end's own calibration. Q2 is Q1 without loops, at Q1's picks. Q1 replaces the earlier
   M0 variation (random starting voltages, run once on DS2); the numbers in Chapter 4 come from the official run.
8. **Maass's calibration per front end** (3.4): the input size and the gain are set for every front end Maass's liquid
   runs on (M1's two, and Q1's twelve, which hold them), by the same unlabelled steps on DS1 beats, and are fixed
   across the CV splits. The previous notebook calibrated M1's front end per filter.
9. **The final split (DS1 -> DS2) runs at the picks only** (3.8): A1, B1, P1, M1 and Q1 simulate and fit DS1 -> DS2
   only for the configurations their pick chose, once the pick is done; the refits, the controls, the memory test and
   the forgetting time follow the picks. The previous notebook ran the final split over the whole grid.
10. **The controls B2, P2, M2 and Q2 are their parent without loops** (3.7): the fewest internal synapses are removed
   so that no chain of synapses leads from a neuron back to itself (the minimum feedback arc set), so activity still
   spreads through the liquid but never comes back. Removing every internal synapse instead would also cut the
   spread: in Maass's liquid only 41 of the 135 neurons receive the input, and the other 94 would fall silent. The
   exact minimum of each parent liquid is stored in `lsm_ecg/liquids/loop_removals.json` (made once by
   `make_loop_removals.py`, an integer program): 116, 110 and 128 of 620, 621 and 679 synapses of Maass's network
   (seeds 2026, 69, 420), 2, 4 and 3 of 157, 153 and 134 of the liquid of [1]. The memory test's "off" version
   (3.4) is the same: its liquid without loops. Only the input-size calibration still removes every internal synapse,
   since it matches the rate of the neurons that receive the input on their own.

## 2. Details the code fixes that the thesis does not state

| Thesis | What the code does |
|---|---|
| Table 3.5, Maass's weights "times the gain g" | g = 1 puts the mean first-spike push of E→E synapses at 0.020 of the threshold (the paper's μ_EE), the other types in Maass's ratios (EI 0.2, IE 0.633, II 0.811 of EE); his own scale is g ≈ 4.7–4.9 per seed (as 3.4 says). A push is w g u R / Ū, so a first spike with U = Ū gives w g. |
| Table 3.5, Maass's input | The 30% input neurons get every channel; base weights Gamma(shape 1) with mean 1 onto E and 0.5 onto I neurons (Maass's 18 / 9 nA); the input size multiplies them. |
| Table 3.5, U, D, F spread | Normal with SD 50% of the mean; a draw at or below 0 is redrawn uniformly on (0, 2 × mean); U at most 1. |
| Table 3.5, connections | No self-connections (both liquids). |
| 3.9, the time grid | Delays and refractory periods rounded to whole sub-steps: E→E 15, others 8 sub-steps; refractory 30 (E) and 20 (I) sub-steps. |
| 3.4, the rank measure | "Rank" is the effective rank (exp of the entropy of the normalised singular values) of the centred matrix of states; a state is the spikes filtered with 30 ms, read at R + 300 ms; each input starts from voltages uniform between rest and threshold. g = 0 is measured, never chosen. |
| 3.4, the input calibration | The input-receiving neurons' rate over each input's steps (577; 641 for latency coding), from random starting voltages as above, on the 500 kernel-quality beats; bisection until within 1%. Rate-coded beats are drawn with a seed from the front end and the beats. |
| 3.4, the memory test | 1,000 training and 500 test inputs; a least-squares readout to ±1 of the filtered state at the end; at M1's settings the templates are 200 channels of spikes with a fixed probability per sample, the rate found by bisection. |
| 3.5, streams | Maass's liquid starts at rest (0.9); with chunking a beat belongs to the piece holding its window start. |
| 4.8.1, the forgetting time | Spikes compared per ECG sample and neuron; DS1 records normalised as the final split, at M1's picked front end (the memory test too). |

## 3. Thesis results the run does not produce

- The variations of Section 5.2 (M3, M3f, M4, M5, P3-P5).
- The statistics of Chapter 4 (Friedman, Wilcoxon and Holm, the corrected t-test, the bootstrap, leave-one-record-out,
  the AUC split, Tables 4.13 and 4.14): the run saves every prediction and score they need (`export/`), and computes
  none of them.
