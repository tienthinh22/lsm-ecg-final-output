"""Every number of Part III of the code-and-data check that can be calculated, from the output folder of a FULL run.

Put this file in the output folder (the run's WORK_DIRECTORY, with fits/, states/, liquids/, picks/, checks/ and
export/) and run it there:

    python thesis_numbers.py

or give the folder: python thesis_numbers.py PATH. Options:
    --code PATH      the repository's src folder, for the code's constants (Part III asks for some of them). Found by
                     itself when the output folder sits in the repository or next to its src folder.
    --input PATH     the MIT-BIH folder, for III-0001 and III-0003. Read from checks/env_*.json by default.
    --pick a|b       the pick of A1, B1, P1, M1 and Q1 the DS2 numbers use: (a) mean rank, as in [1] (default), or
                     (b) mean SVEB F1. The controls and Q2 follow their parent.
    --samples N      bootstrap samples (default 20,000).

It prints the list and writes it to thesis_numbers.md, thesis_numbers.csv and thesis_numbers_rankings.csv in the
output folder. Each line has the questionnaire's identifier, the key in so_lieu.tex, the thesis's current value, the
new value in the same format, the value at full precision, and a note. Lines whose value differs from the thesis are marked. Where the code fixes no
rule (the RR groups, the bootstrap, the 'high' recall level, ...), the rule this file uses is written in the note.
Rank lines follow the run's real ranking: each gives the configuration now at that rank, under its own key, and says
when it ties with others on mean rank. The rankings themselves (each self-picking model's top 5 at least, every
configuration not significantly worse than the first, and all ties at the cut) open thesis_numbers.md and are written
to thesis_numbers_rankings.csv, so the writer knows which configuration each number belongs to.
III-0002 and III-1023 cannot be calculated (Why_No.md) and are left out. Lines III-0495.1 to .7 (M1's first readout
on DS2's beats from 30 s, and the refit's gain over it) and III-1001.1 to .36 (the memory test's positions 1 to 3 at
M1's settings) are new keys: the thesis has no value for them yet.

Needs numpy, pandas, scipy and scikit-learn, as the run does. Reads the output and writes only the three files above.
"""
import argparse
import decimal
import glob
import importlib.util
import json
import math
import os
import re

import numpy
import pandas
import scipy.stats
import sklearn.metrics

# ---------------------------------------------------------------- the analysis's own rules (the code fixes none of these)
BOOTSTRAP_SAMPLES = 20000                  # record-level bootstrap (4.1.4)
BOOTSTRAP_SEED = 2026                      # one draw per scored set, shared by every comparison on that set
ALPHA = 0.05                               # Friedman and Wilcoxon-Holm (4.1.3)
SELF_PICKING_ROWS = ("A1", "B1", "P1", "M1", "Q1")
PARENT_OF_ROW = {"B2": "B1", "P2": "P1", "M2": "M1", "Q2": "Q1"}
ALL_ROWS = ("A1", "B1", "B2", "Q1", "Q2", "P1", "P2", "M1", "M2")
STREAMING_ROWS = ("P1", "P2", "M1", "M2")  # refit without each record's first 30 s (3.8); the others keep their readout
WARM_SECONDS = 30                          # the drop-30 s refit and test (3.8)
START_SECONDS = 10                         # "the first 10 s" of a record (4.5)
RECORD_201, RECORD_202, RECORD_232 = "201", "202", "232"
MINIMUM_SVEB = 20                          # Table 4.10: records with at least 20 SVEB
RR_GROUPS = (
    ("0305", 0.3, 0.5),
    ("0506", 0.5, 0.6),
    ("0607", 0.6, 0.7),
    ("0708", 0.7, 0.8),
    ("0809", 0.8, 0.9),
    ("0911", 0.9, 1.1),
    ("1115", 1.1, 1.5),
    ("1530", 1.5, 3.0)
)                                          # Table 4.13: [low, high) in seconds, compared in whole samples
LONG_RR_SECONDS = 1.3                      # Table 4.14: long pause, RR >= 1.3 s
TYPICAL_RR_SECONDS = (0.8, 1.1)            # Table 4.14: ordinary interval, [0.8, 1.1) s
MINIMUM_BEATS_PER_GROUP = 20               # Table 4.14: at least 20 N beats in each of the two groups
HIGH_ACCURACY = 0.75                       # recall test (4.10): 'high' = accuracy >= 0.75, halfway from chance to 1
RUN_GROUP_OF_NAME = {
    "first": "SVEB, first of a run",
    "second": "SVEB, second of a run",
    "later": "SVEB, third or later",
    "normalAfterSVEB": "N, after an SVEB beat",
    "normalAfterNormal": "N, after a normal beat"
}                                          # the export's run groups (beats_DS2.csv, run_group)
NOT_CALCULABLE = ("III-0002", "III-1023")

# Part III of the questionnaire: identifier | value key | flag | the thesis's current value | key as printed.
# 'rounded': the difference of two values rounded as the thesis prints them. '#k': rank or list position k.
# 'new': a key the thesis doesn't print yet; its value column is only the format to print the number in.
TABLE = """
## Data, splits and feature sizes · Chapter 3
III-0001|dataset.records||48|dataset.records
III-0002|dataset.people||47|dataset.people
III-0003|dataset.mlii.first||45|dataset.mlii.first
III-0004|ds1.records||22|ds1.records
III-0005|ds2.records||22|ds2.records
III-0006|dataset.records.included||44|dataset.records.included
III-0007|drop202.records||21|drop202.records
III-0008|drop232.records||21|drop232.records
III-0009|dataset.escape.atrial||16|dataset.escape.atrial
III-0010|dataset.escape.junctional||229|dataset.escape.junctional
III-0011|dataset.escape.total||245|dataset.escape.total
III-0012|ds1.n.count||45.827|ds1.n.count
III-0013|ds1.sveb.count||943|ds1.sveb.count
III-0014|ds1.veb.count||3.787|ds1.veb.count
III-0015|ds2.n.count||44.216|ds2.n.count
III-0016|ds2.veb.count||3.219|ds2.veb.count
III-0017|ds1.beats||50.557|ds1.beats
III-0018|ds2.beats||49.272|ds2.beats
III-0019|ds2.nonSVEB.count||47.435|ds2.nonSVEB.count
III-0020|ds1.beats.approx||50.000|ds1.beats.approx
III-0021|ds1.sveb.percent||1,9|ds1.sveb.percent
III-0022|ds2.sveb.percent||3,7|ds2.sveb.percent
III-0023|ds1.n.percent||90,6|ds1.n.percent
III-0024|ds2.232.sveb.share||75|ds2.232.sveb.share
III-0025|ds1.weight.sveb.relative||49|ds1.weight.sveb.relative
III-0026|ds1.weight.sveb.relative.tempered||10|ds1.weight.sveb.relative.tempered
III-0027|record.minimum20.ids#1||100|record.minimum20.ids · position 1
III-0028|record.minimum20.ids#2||200|record.minimum20.ids · position 2
III-0029|record.minimum20.ids#3||202|record.minimum20.ids · position 3
III-0030|record.minimum20.ids#4||210|record.minimum20.ids · position 4
III-0031|record.minimum20.ids#5||213|record.minimum20.ids · position 5
III-0032|record.minimum20.ids#6||222|record.minimum20.ids · position 6
III-0033|record.minimum20.ids#7||232|record.minimum20.ids · position 7
III-0034|record.minimum20.ids#8||234|record.minimum20.ids · position 8
III-0035|rr.eligible.ids#1||123|rr.eligible.ids · position 1
III-0036|rr.eligible.ids#2||202|rr.eligible.ids · position 2
III-0037|rr.eligible.ids#3||214|rr.eligible.ids · position 3
III-0038|rr.eligible.ids#4||219|rr.eligible.ids · position 4
III-0039|rr.eligible.ids#5||221|rr.eligible.ids · position 5
III-0040|rr.eligible.ids#6||228|rr.eligible.ids · position 6
III-0041|rr.eligible.ids#7||231|rr.eligible.ids · position 7
III-0042|cv.folds.total||12|cv.folds.total
III-0043|cv.corrected.t.critical||2,201|cv.corrected.t.critical
III-0044|cv.validation.records.min||5|cv.validation.records.min
III-0045|cv.validation.records.max||6|cv.validation.records.max
III-0046|cv.training.records.min||16|cv.training.records.min
III-0047|cv.training.records.max||17|cv.training.records.max
III-0048|cv.validation.beats.min||10.968|cv.validation.beats.min
III-0049|cv.validation.beats.max||15.265|cv.validation.beats.max
III-0050|cv.validation.sveb.min||81|cv.validation.sveb.min
III-0051|cv.validation.sveb.max||600|cv.validation.sveb.max
III-0052|cv.validationTraining.ratio||0,336|cv.validationTraining.ratio
III-0053|simulation.samplePeriod.ms||2,78|simulation.samplePeriod.ms
III-0054|simulation.maass.step.ms||0,0992|simulation.maass.step.ms
III-0055|ecg.segment.samples||577|ecg.segment.samples
III-0056|ecg.latency.steps||641|ecg.latency.steps
III-0057|readout.steps||640|readout.steps
III-0058|readout.segment.tail.steps||63|readout.segment.tail.steps
III-0059|readout.segment.tail.ms||175|readout.segment.tail.ms
III-0060|readout.last.offset||351|readout.last.offset
III-0061|readout.last.seconds||0,975|readout.last.seconds
III-0062|features.ecg||10.976|features.ecg
III-0063|features.maass||4.320|features.maass
III-0064|features.encoder.multilevel||6.400|features.encoder.multilevel
## Choosing and ranking configurations · 4.2
III-0065|selection.common||11|selection.common
III-0066|rank.A1.1||11|selection.A1.top1
III-0067|rank.B1.1||11|selection.B1.top1
III-0068|rank.Q1.1||11|selection.Q1.top1
III-0069|cv.A1.#1.meanrank||3,25|cv.A1.11.meanrank
III-0070|cv.A1.#1.macro||0,564|cv.A1.11.macro
III-0071|cv.A1.#1.sveb||0,184|cv.A1.11.sveb
III-0072|rank.A1.2||12|selection.A1.top2
III-0073|cv.A1.#2.meanrank||4,08|cv.A1.12.meanrank
III-0074|cv.A1.#2.macro||0,561|cv.A1.12.macro
III-0075|cv.A1.#2.sveb||0,180|cv.A1.12.sveb
III-0076|cv.B1.#1.meanrank||3,67|cv.B1.11.meanrank
III-0077|cv.B1.#1.macro||0,6192|cv.B1.11.macro
III-0078|cv.B1.#1.sveb||0,227|cv.B1.11.sveb
III-0079|rank.B1.2||23|selection.B1.top2
III-0080|cv.B1.#2.meanrank||3,83|cv.B1.23.meanrank
III-0081|cv.B1.#2.macro||0,6165|cv.B1.23.macro
III-0082|cv.B1.#2.sveb||0,208|cv.B1.23.sveb
III-0083|rank.B1.3||24|selection.B1.top3
III-0084|cv.B1.#3.meanrank||4,08|cv.B1.24.meanrank
III-0085|cv.B1.#3.macro||0,6156|cv.B1.24.macro
III-0086|cv.B1.#3.sveb||0,206|cv.B1.24.sveb
III-0087|rank.B1.4||12|selection.B1.top4
III-0088|cv.B1.#4.meanrank||4,17|cv.B1.12.meanrank
III-0089|cv.B1.#4.macro||0,6179|cv.B1.12.macro
III-0090|cv.B1.#4.sveb||0,224|cv.B1.12.sveb
III-0091|rank.B1.5||5|selection.B1.top5
III-0092|cv.B1.#5.meanrank||4,75|cv.B1.5.meanrank
III-0093|cv.B1.#5.macro||0,5985|cv.B1.5.macro
III-0094|cv.B1.#5.sveb||0,204|cv.B1.5.sveb
III-0095|rank.B1.6||6|selection.B1.top6
III-0096|cv.B1.#6.meanrank||5,42|cv.B1.6.meanrank
III-0097|cv.B1.#6.macro||0,5994|cv.B1.6.macro
III-0098|cv.B1.#6.sveb||0,204|cv.B1.6.sveb
III-0099|rank.B1.7||18|selection.B1.top7
III-0100|cv.B1.#7.meanrank||7,75|cv.B1.18.meanrank
III-0101|cv.B1.#7.macro||0,5839|cv.B1.18.macro
III-0102|cv.B1.#7.sveb||0,181|cv.B1.18.sveb
III-0103|rank.B1.8||17|selection.B1.top8
III-0104|cv.B1.#8.meanrank||7,75|cv.B1.17.meanrank
III-0105|cv.B1.#8.macro||0,5833|cv.B1.17.macro
III-0106|cv.B1.#8.sveb||0,180|cv.B1.17.sveb
III-0107|cv.Q1.#1.meanrank||3,50|cv.Q1.11.meanrank
III-0108|cv.Q1.#1.macro||0,614|cv.Q1.11.macro
III-0109|cv.Q1.#1.sveb||0,220|cv.Q1.11.sveb
III-0110|rank.Q1.2||23|selection.Q1.top2
III-0111|cv.Q1.#2.meanrank||3,92|cv.Q1.23.meanrank
III-0112|cv.Q1.#2.macro||0,611|cv.Q1.23.macro
III-0113|cv.Q1.#2.sveb||0,206|cv.Q1.23.sveb
III-0114|rank.Q1.3||12|selection.Q1.top3
III-0115|cv.Q1.#3.meanrank||4,17|cv.Q1.12.meanrank
III-0116|cv.Q1.#3.macro||0,612|cv.Q1.12.macro
III-0117|cv.Q1.#3.sveb||0,215|cv.Q1.12.sveb
III-0118|cv.A1.friedman.chi2||212,33|cv.A1.friedman.chi2
III-0119|cv.A1.friedman.p||1,37 × 10^-32|cv.A1.friedman.p
III-0120|cv.A1.imanF||36,68|cv.A1.imanF
III-0121|cv.A1.holm.equivalent||10|cv.A1.holm.equivalent
III-0122|cv.Q1.friedman.chi2||208,80|cv.Q1.friedman.chi2
III-0123|cv.Q1.friedman.p||6,70 × 10^-32|cv.Q1.friedman.p
III-0124|cv.Q1.imanF||34,18|cv.Q1.imanF
III-0125|cv.Q1.holm.equivalent||13|cv.Q1.holm.equivalent
III-0126|cv.P1.friedman.chi2||23,40|cv.P1.friedman.chi2
III-0127|cv.P1.friedman.p||3,33 × 10^-5|cv.P1.friedman.p
III-0128|cv.P1.imanF||20,43|cv.P1.imanF
III-0129|cv.P1.holm.equivalent||2|cv.P1.holm.equivalent
III-0130|cv.M1.friedman.chi2||21,20|cv.M1.friedman.chi2
III-0131|cv.M1.friedman.p||9,57 × 10^-5|cv.M1.friedman.p
III-0132|cv.M1.imanF||15,76|cv.M1.imanF
III-0133|cv.M1.holm.equivalent||2|cv.M1.holm.equivalent
III-0134|cv.B1.holm.equivalent||8|cv.B1.holm.equivalent
III-0135|cv.B1.friedman.chi2||192,50|cv.B1.friedman.chi2
III-0136|cv.B1.friedman.p||1 × 10^-28|cv.B1.friedman.p
III-0137|cv.B1.imanF||25,36|cv.B1.imanF
III-0138|cv.A1.latency.macro||0,440|cv.A1.latency.macro
III-0139|cv.A1.rate.macro||0,393|cv.A1.rate.macro
III-0140|cv.P1.11.order||1|cv.P1.11.order
III-0141|cv.P1.11.meanrank||1,42|cv.P1.11.meanrank
III-0142|cv.P1.11.macro||0,617|cv.P1.11.macro
III-0143|cv.P1.11.sveb||0,223|cv.P1.11.sveb
III-0144|cv.P1.12.order||2|cv.P1.12.order
III-0145|cv.P1.12.meanrank||1,92|cv.P1.12.meanrank
III-0146|cv.P1.12.macro||0,613|cv.P1.12.macro
III-0147|cv.P1.12.sveb||0,216|cv.P1.12.sveb
III-0148|cv.P1.23.order||3|cv.P1.23.order
III-0149|cv.P1.23.meanrank||2,92|cv.P1.23.meanrank
III-0150|cv.P1.23.macro||0,610|cv.P1.23.macro
III-0151|cv.P1.23.sveb||0,205|cv.P1.23.sveb
III-0152|cv.P1.24.order||4|cv.P1.24.order
III-0153|cv.P1.24.meanrank||3,75|cv.P1.24.meanrank
III-0154|cv.P1.24.macro||0,608|cv.P1.24.macro
III-0155|cv.P1.24.sveb||0,201|cv.P1.24.sveb
III-0156|cv.M1.11.order||1|cv.M1.11.order
III-0157|cv.M1.11.meanrank||1,33|cv.M1.11.meanrank
III-0158|cv.M1.11.macro||0,652|cv.M1.11.macro
III-0159|cv.M1.11.sveb||0,264|cv.M1.11.sveb
III-0160|cv.M1.23.order||2|cv.M1.23.order
III-0161|cv.M1.23.meanrank||2,17|cv.M1.23.meanrank
III-0162|cv.M1.23.macro||0,645|cv.M1.23.macro
III-0163|cv.M1.23.sveb||0,256|cv.M1.23.sveb
III-0164|cv.M1.12.order||3|cv.M1.12.order
III-0165|cv.M1.12.meanrank||2,83|cv.M1.12.meanrank
III-0166|cv.M1.12.macro||0,639|cv.M1.12.macro
III-0167|cv.M1.12.sveb||0,248|cv.M1.12.sveb
III-0168|cv.M1.24.order||4|cv.M1.24.order
III-0169|cv.M1.24.meanrank||3,67|cv.M1.24.meanrank
III-0170|cv.M1.24.macro||0,634|cv.M1.24.macro
III-0171|cv.M1.24.sveb||0,241|cv.M1.24.sveb
III-0172|rank.A1.3||23|cv.A1.remainingOrder · position 1
III-0173|rank.A1.4||24|cv.A1.remainingOrder · position 2
III-0174|rank.A1.5||5|cv.A1.remainingOrder · position 3
III-0175|rank.A1.6||17|cv.A1.remainingOrder · position 4
III-0176|rank.A1.7||6|cv.A1.remainingOrder · position 5
III-0177|rank.A1.8||18|cv.A1.remainingOrder · position 6
III-0178|rank.A1.9||9|cv.A1.remainingOrder · position 7
III-0179|rank.A1.10||21|cv.A1.remainingOrder · position 8
III-0180|rank.A1.11||3|cv.A1.remainingOrder · position 9
III-0181|rank.A1.12||15|cv.A1.remainingOrder · position 10
III-0182|rank.A1.13||10|cv.A1.remainingOrder · position 11
III-0183|rank.A1.14||22|cv.A1.remainingOrder · position 12
III-0184|rank.A1.15||4|cv.A1.remainingOrder · position 13
III-0185|rank.A1.16||16|cv.A1.remainingOrder · position 14
III-0186|rank.A1.17||7|cv.A1.remainingOrder · position 15
III-0187|rank.A1.18||19|cv.A1.remainingOrder · position 16
III-0188|rank.A1.19||1|cv.A1.remainingOrder · position 17
III-0189|rank.A1.20||13|cv.A1.remainingOrder · position 18
III-0190|rank.A1.21||8|cv.A1.remainingOrder · position 19
III-0191|rank.A1.22||20|cv.A1.remainingOrder · position 20
III-0192|rank.A1.23||2|cv.A1.remainingOrder · position 21
III-0193|rank.A1.24||14|cv.A1.remainingOrder · position 22
III-0194|rank.Q1.4||24|cv.Q1.remainingOrder · position 1
III-0195|rank.Q1.5||5|cv.Q1.remainingOrder · position 2
III-0196|rank.Q1.6||17|cv.Q1.remainingOrder · position 3
III-0197|rank.Q1.7||6|cv.Q1.remainingOrder · position 4
III-0198|rank.Q1.8||18|cv.Q1.remainingOrder · position 5
III-0199|rank.Q1.9||21|cv.Q1.remainingOrder · position 6
III-0200|rank.Q1.10||9|cv.Q1.remainingOrder · position 7
III-0201|rank.Q1.11||22|cv.Q1.remainingOrder · position 8
III-0202|rank.Q1.12||10|cv.Q1.remainingOrder · position 9
III-0203|rank.Q1.13||15|cv.Q1.remainingOrder · position 10
III-0204|rank.Q1.14||3|cv.Q1.remainingOrder · position 11
III-0205|rank.Q1.15||16|cv.Q1.remainingOrder · position 12
III-0206|rank.Q1.16||4|cv.Q1.remainingOrder · position 13
III-0207|rank.Q1.17||19|cv.Q1.remainingOrder · position 14
III-0208|rank.Q1.18||7|cv.Q1.remainingOrder · position 15
III-0209|rank.Q1.19||20|cv.Q1.remainingOrder · position 16
III-0210|rank.Q1.20||8|cv.Q1.remainingOrder · position 17
III-0211|rank.Q1.21||13|cv.Q1.remainingOrder · position 18
III-0212|rank.Q1.22||1|cv.Q1.remainingOrder · position 19
III-0213|rank.Q1.23||14|cv.Q1.remainingOrder · position 20
III-0214|rank.Q1.24||2|cv.Q1.remainingOrder · position 21
III-0215|rank.B1.9||9|cv.B1.remainingOrder · position 1
III-0216|rank.B1.10||21|cv.B1.remainingOrder · position 2
III-0217|rank.B1.11||10|cv.B1.remainingOrder · position 3
III-0218|rank.B1.12||22|cv.B1.remainingOrder · position 4
III-0219|rank.B1.13||3|cv.B1.remainingOrder · position 5
III-0220|rank.B1.14||15|cv.B1.remainingOrder · position 6
III-0221|rank.B1.15||4|cv.B1.remainingOrder · position 7
III-0222|rank.B1.16||16|cv.B1.remainingOrder · position 8
III-0223|rank.B1.17||7|cv.B1.remainingOrder · position 9
III-0224|rank.B1.18||19|cv.B1.remainingOrder · position 10
III-0225|rank.B1.19||8|cv.B1.remainingOrder · position 11
III-0226|rank.B1.20||20|cv.B1.remainingOrder · position 12
III-0227|rank.B1.21||1|cv.B1.remainingOrder · position 13
III-0228|rank.B1.22||13|cv.B1.remainingOrder · position 14
III-0229|rank.B1.23||2|cv.B1.remainingOrder · position 15
III-0230|rank.B1.24||14|cv.B1.remainingOrder · position 16
## Results and counts on all of DS2 · 4.3
III-0231|ds2.A1.macro||0,609|ds2.A1.macro
III-0232|ds2.A1.sveb.f1||0,107|ds2.A1.sveb.f1
III-0233|ds2.A1.sveb.recall||0,085|ds2.A1.sveb.recall
III-0234|ds2.A1.sveb.ppv||0,146|ds2.A1.sveb.ppv
III-0235|ds2.A1.sveb.auc||0,645|ds2.A1.sveb.auc
III-0236|ds2.A1.veb.f1||0,766|ds2.A1.veb.f1
III-0237|ds2.A1.veb.recall||0,912|ds2.A1.veb.recall
III-0238|ds2.A1.veb.ppv||0,660|ds2.A1.veb.ppv
III-0239|ds2.A1.n.f1||0,954|ds2.A1.n.f1
III-0240|ds2.B1.macro||0,617|ds2.B1.macro
III-0241|ds2.B1.sveb.f1||0,096|ds2.B1.sveb.f1
III-0242|ds2.B1.sveb.recall||0,083|ds2.B1.sveb.recall
III-0243|ds2.B1.sveb.ppv||0,114|ds2.B1.sveb.ppv
III-0244|ds2.B1.sveb.auc||0,695|ds2.B1.sveb.auc
III-0245|ds2.B1.veb.f1||0,802|ds2.B1.veb.f1
III-0246|ds2.B1.veb.recall||0,932|ds2.B1.veb.recall
III-0247|ds2.B1.veb.ppv||0,703|ds2.B1.veb.ppv
III-0248|ds2.B1.n.f1||0,954|ds2.B1.n.f1
III-0249|ds2.B2.macro||0,615|ds2.B2.macro
III-0250|ds2.B2.sveb.f1||0,094|ds2.B2.sveb.f1
III-0251|ds2.B2.sveb.recall||0,082|ds2.B2.sveb.recall
III-0252|ds2.B2.sveb.ppv||0,111|ds2.B2.sveb.ppv
III-0253|ds2.B2.sveb.auc||0,694|ds2.B2.sveb.auc
III-0254|ds2.B2.veb.f1||0,799|ds2.B2.veb.f1
III-0255|ds2.B2.veb.recall||0,930|ds2.B2.veb.recall
III-0256|ds2.B2.veb.ppv||0,701|ds2.B2.veb.ppv
III-0257|ds2.B2.n.f1||0,953|ds2.B2.n.f1
III-0258|ds2.Q1.macro||0,615|ds2.Q1.macro
III-0259|ds2.Q1.sveb.f1||0,092|ds2.Q1.sveb.f1
III-0260|ds2.Q1.sveb.recall||0,080|ds2.Q1.sveb.recall
III-0261|ds2.Q1.sveb.ppv||0,109|ds2.Q1.sveb.ppv
III-0262|ds2.Q1.sveb.auc||0,679|ds2.Q1.sveb.auc
III-0263|ds2.Q1.veb.f1||0,798|ds2.Q1.veb.f1
III-0264|ds2.Q1.veb.recall||0,916|ds2.Q1.veb.recall
III-0265|ds2.Q1.veb.ppv||0,707|ds2.Q1.veb.ppv
III-0266|ds2.Q1.n.f1||0,955|ds2.Q1.n.f1
III-0267|ds2.Q2.macro||0,607|ds2.Q2.macro
III-0268|ds2.Q2.sveb.f1||0,088|ds2.Q2.sveb.f1
III-0269|ds2.Q2.sveb.recall||0,076|ds2.Q2.sveb.recall
III-0270|ds2.Q2.sveb.ppv||0,105|ds2.Q2.sveb.ppv
III-0271|ds2.Q2.sveb.auc||0,679|ds2.Q2.sveb.auc
III-0272|ds2.Q2.veb.f1||0,779|ds2.Q2.veb.f1
III-0273|ds2.Q2.veb.recall||0,912|ds2.Q2.veb.recall
III-0274|ds2.Q2.veb.ppv||0,679|ds2.Q2.veb.ppv
III-0275|ds2.Q2.n.f1||0,953|ds2.Q2.n.f1
III-0276|ds2.P1.macro||0,617|ds2.P1.macro
III-0277|ds2.P1.sveb.f1||0,092|ds2.P1.sveb.f1
III-0278|ds2.P1.sveb.recall||0,081|ds2.P1.sveb.recall
III-0279|ds2.P1.sveb.ppv||0,107|ds2.P1.sveb.ppv
III-0280|ds2.P1.sveb.auc||0,720|ds2.P1.sveb.auc
III-0281|ds2.P1.veb.f1||0,806|ds2.P1.veb.f1
III-0282|ds2.P1.veb.recall||0,939|ds2.P1.veb.recall
III-0283|ds2.P1.veb.ppv||0,706|ds2.P1.veb.ppv
III-0284|ds2.P1.n.f1||0,953|ds2.P1.n.f1
III-0285|ds2.P2.macro||0,615|ds2.P2.macro
III-0286|ds2.P2.sveb.f1||0,090|ds2.P2.sveb.f1
III-0287|ds2.P2.sveb.recall||0,080|ds2.P2.sveb.recall
III-0288|ds2.P2.sveb.ppv||0,104|ds2.P2.sveb.ppv
III-0289|ds2.P2.sveb.auc||0,718|ds2.P2.sveb.auc
III-0290|ds2.P2.veb.f1||0,803|ds2.P2.veb.f1
III-0291|ds2.P2.veb.recall||0,936|ds2.P2.veb.recall
III-0292|ds2.P2.veb.ppv||0,703|ds2.P2.veb.ppv
III-0293|ds2.P2.n.f1||0,953|ds2.P2.n.f1
III-0294|ds2.M1.macro||0,674|ds2.M1.macro
III-0295|ds2.M1.sveb.f1||0,160|ds2.M1.sveb.f1
III-0296|ds2.M1.sveb.recall||0,142|ds2.M1.sveb.recall
III-0297|ds2.M1.sveb.ppv||0,183|ds2.M1.sveb.ppv
III-0298|ds2.M1.sveb.auc||0,497|ds2.M1.sveb.auc
III-0299|ds2.M1.veb.f1||0,897|ds2.M1.veb.f1
III-0300|ds2.M1.veb.recall||0,877|ds2.M1.veb.recall
III-0301|ds2.M1.veb.ppv||0,917|ds2.M1.veb.ppv
III-0302|ds2.M1.n.f1||0,966|ds2.M1.n.f1
III-0303|ds2.M2.macro||0,644|ds2.M2.macro
III-0304|ds2.M2.sveb.f1||0,086|ds2.M2.sveb.f1
III-0305|ds2.M2.sveb.recall||0,085|ds2.M2.sveb.recall
III-0306|ds2.M2.sveb.ppv||0,092|ds2.M2.sveb.ppv
III-0307|ds2.M2.sveb.auc||0,638|ds2.M2.sveb.auc
III-0308|ds2.M2.veb.f1||0,891|ds2.M2.veb.f1
III-0309|ds2.M2.veb.recall||0,880|ds2.M2.veb.recall
III-0310|ds2.M2.veb.ppv||0,901|ds2.M2.veb.ppv
III-0311|ds2.M2.n.f1||0,957|ds2.M2.n.f1
III-0312|ds2.sveb.count||1.837|ds2.sveb.count
III-0313|counts.A1.tp||156|counts.A1.tp
III-0314|counts.A1.fp||910|counts.A1.fp
III-0315|counts.A1.fpN||773|counts.A1.fpN
III-0316|counts.A1.fpVEB||137|counts.A1.fpVEB
III-0317|counts.B1.tp||152|counts.B1.tp
III-0318|counts.B1.fp||1.185|counts.B1.fp
III-0319|counts.B1.fpN||1.093|counts.B1.fpN
III-0320|counts.B1.fpVEB||92|counts.B1.fpVEB
III-0321|counts.B2.tp||151|counts.B2.tp
III-0322|counts.B2.fp||1.209|counts.B2.fp
III-0323|counts.B2.fpN||1.117|counts.B2.fpN
III-0324|counts.B2.fpVEB||92|counts.B2.fpVEB
III-0325|counts.Q1.tp||147|counts.Q1.tp
III-0326|counts.Q1.fp||1.204|counts.Q1.fp
III-0327|counts.Q1.fpN||1.108|counts.Q1.fpN
III-0328|counts.Q1.fpVEB||96|counts.Q1.fpVEB
III-0329|counts.Q2.tp||139|counts.Q2.tp
III-0330|counts.Q2.fp||1.184|counts.Q2.fp
III-0331|counts.Q2.fpN||1.086|counts.Q2.fpN
III-0332|counts.Q2.fpVEB||98|counts.Q2.fpVEB
III-0333|counts.P1.tp||148|counts.P1.tp
III-0334|counts.P1.fp||1.233|counts.P1.fp
III-0335|counts.P1.fpN||1.153|counts.P1.fpN
III-0336|counts.P1.fpVEB||81|counts.P1.fpVEB
III-0337|counts.P2.tp||147|counts.P2.tp
III-0338|counts.P2.fp||1.266|counts.P2.fp
III-0339|counts.P2.fpN||1.183|counts.P2.fpN
III-0340|counts.P2.fpVEB||83|counts.P2.fpVEB
III-0341|counts.M1.tp||260|counts.M1.tp
III-0342|counts.M1.fp||1.164|counts.M1.fp
III-0343|counts.M1.fpN||1.068|counts.M1.fpN
III-0344|counts.M1.fpVEB||96|counts.M1.fpVEB
III-0345|counts.M2.tp||156|counts.M2.tp
III-0346|counts.M2.fp||1.540|counts.M2.fp
III-0347|counts.M2.fpN||1.438|counts.M2.fpN
III-0348|counts.M2.fpVEB||102|counts.M2.fpVEB
## Comparing the per-beat models · 4.4
III-0349|cv.B1-A1.macro.delta||+0,055|cv.B1-A1.macro.delta
III-0350|cv.B1-A1.macro.ci.lower||+0,005|cv.B1-A1.macro.ci · lower
III-0351|cv.B1-A1.macro.ci.upper||+0,105|cv.B1-A1.macro.ci · upper
III-0352|cv.B1-A1.macro.p||0,035|cv.B1-A1.macro.p
III-0353|cv.B1-A1.sveb.delta||+0,043|cv.B1-A1.sveb.delta
III-0354|cv.B1-A1.sveb.ci.lower||-0,095|cv.B1-A1.sveb.ci · lower
III-0355|cv.B1-A1.sveb.ci.upper||+0,182|cv.B1-A1.sveb.ci · upper
III-0356|cv.B1-A1.sveb.p||0,51|cv.B1-A1.sveb.p
III-0357|cv.A1.#1.veb||0,567|cv.A1.11.veb
III-0358|cv.B1.#1.veb||0,676|cv.B1.11.veb
III-0359|cv.B1-A1.veb.delta||+0,109|cv.B1-A1.veb.delta
III-0360|cv.B1-A1.veb.ci.lower||-0,039|cv.B1-A1.veb.ci · lower
III-0361|cv.B1-A1.veb.ci.upper||+0,258|cv.B1-A1.veb.ci · upper
III-0362|cv.B1-A1.veb.p||0,13|cv.B1-A1.veb.p
III-0363|cv.A1.#1.n||0,942|cv.A1.11.n
III-0364|cv.B1.#1.n||0,954|cv.B1.11.n
III-0365|cv.B1-A1.n.delta||+0,012|cv.B1-A1.n.delta
III-0366|cv.B1-A1.n.ci.lower||-0,003|cv.B1-A1.n.ci · lower
III-0367|cv.B1-A1.n.ci.upper||+0,027|cv.B1-A1.n.ci · upper
III-0368|cv.B1-A1.n.p||0,106|cv.B1-A1.n.p
III-0369|ds2.B1-A1.macro||+0,008|ds2.B1-A1.macro
III-0370|ds2.B1-A1.veb||+0,036|ds2.B1-A1.veb
III-0371|ds2.B1-A1.auc||+0,050|ds2.B1-A1.auc
III-0372|ds2.B1-A1.sveb||-0,012|ds2.B1-A1.sveb
III-0373|ds2.B1-A1.sveb.ci.lower||-0,063|ds2.B1-A1.sveb.ci · lower
III-0374|ds2.B1-A1.sveb.ci.upper||+0,009|ds2.B1-A1.sveb.ci · upper
III-0375|ds2.B1-A1.sveb.positive||18|ds2.B1-A1.sveb.positive
III-0376|cv.Q1-A1.macro||+0,050|cv.Q1-A1.macro
III-0377|cv.Q1-A1.veb||+0,102|cv.Q1-A1.veb
III-0378|cv.Q1-A1.sveb||+0,036|cv.Q1-A1.sveb
III-0379|cv.Q1-A1.sveb.ci.lower||-0,100|cv.Q1-A1.sveb.ci · lower
III-0380|cv.Q1-A1.sveb.ci.upper||+0,172|cv.Q1-A1.sveb.ci · upper
III-0381|ds2.Q1-A1.macro||+0,006|ds2.Q1-A1.macro
III-0382|ds2.Q1-A1.veb||+0,032|ds2.Q1-A1.veb
III-0383|ds2.Q1-A1.auc||+0,034|ds2.Q1-A1.auc
III-0384|ds2.Q1-A1.sveb||-0,015|ds2.Q1-A1.sveb
III-0385|ds2.Q1-A1.sveb.positive||16|ds2.Q1-A1.sveb.positive
III-0386|ds2.Q1-A1.sveb.ci.lower||-0,064|ds2.Q1-A1.sveb.ci · lower
III-0387|ds2.Q1-A1.sveb.ci.upper||+0,011|ds2.Q1-A1.sveb.ci · upper
III-0388|cv.Q1-B1.macro||-0,005|cv.Q1-B1.macro
III-0389|cv.Q1-B1.veb||-0,007|cv.Q1-B1.veb
III-0390|cv.Q1-B1.sveb||-0,007|cv.Q1-B1.sveb
III-0391|cv.Q1-B1.sveb.ci.lower||-0,050|cv.Q1-B1.sveb.ci · lower
III-0392|cv.Q1-B1.sveb.ci.upper||+0,036|cv.Q1-B1.sveb.ci · upper
III-0393|ds2.Q1-B1.macro||-0,002|ds2.Q1-B1.macro
III-0394|ds2.Q1-B1.veb||-0,004|ds2.Q1-B1.veb
III-0395|ds2.Q1-B1.auc||-0,016|ds2.Q1-B1.auc
III-0396|ds2.Q1-B1.sveb||-0,004|ds2.Q1-B1.sveb
III-0397|ds2.Q1-B1.sveb.positive||32|ds2.Q1-B1.sveb.positive
III-0398|ds2.Q1-B1.sveb.ci.lower||-0,018|ds2.Q1-B1.sveb.ci · lower
III-0399|ds2.Q1-B1.sveb.ci.upper||+0,012|ds2.Q1-B1.sveb.ci · upper
## Streaming against per beat on all of DS2 · 4.5
III-0400|full.P1-B1.delta||-0,004|full.P1-B1.delta
III-0401|full.P1-B1.ci.lower||-0,017|full.P1-B1.ci · lower
III-0402|full.P1-B1.ci.upper||+0,002|full.P1-B1.ci · upper
III-0403|full.P1-B1.positive||10%|full.P1-B1.positive
III-0404|full.P1-B1.leaveOneOut.value||-0,009|full.P1-B1.leaveOneOut · value
III-0405|full.P1-B1.leaveOneOut.record||232|full.P1-B1.leaveOneOut · record
III-0406|full.M1-Q1.delta||+0,068|full.M1-Q1.delta
III-0407|full.M1-Q1.ci.lower||+0,014|full.M1-Q1.ci · lower
III-0408|full.M1-Q1.ci.upper||+0,113|full.M1-Q1.ci · upper
III-0409|full.M1-Q1.positive||99,2%|full.M1-Q1.positive
III-0410|full.M1-Q1.leaveOneOut.value||+0,050|full.M1-Q1.leaveOneOut · value
III-0411|full.P2-B2.delta|rounded|-0,004|full.P2-B2.delta
III-0412|full.P2-B2.ci.lower||-0,014|full.P2-B2.ci · lower
III-0413|full.P2-B2.ci.upper||+0,006|full.P2-B2.ci · upper
III-0414|full.P2-B2.positive||19%|full.P2-B2.positive
III-0415|full.P2-B2.leaveOneOut.value||-0,009|full.P2-B2.leaveOneOut · value
III-0416|full.M2-Q2.delta||-0,002|full.M2-Q2.delta
III-0417|full.M2-Q2.ci.lower||-0,022|full.M2-Q2.ci · lower
III-0418|full.M2-Q2.ci.upper||+0,018|full.M2-Q2.ci · upper
III-0419|full.M2-Q2.positive||42,1%|full.M2-Q2.positive
III-0420|full.M2-Q2.leaveOneOut.value||-0,012|full.M2-Q2.leaveOneOut · value
III-0421|full.M1-B1.delta||+0,064|full.M1-B1.delta
III-0422|full.M1-B1.ci.lower||+0,019|full.M1-B1.ci · lower
III-0423|full.M1-B1.ci.upper||+0,093|full.M1-B1.ci · upper
III-0424|full.M1-B1.positive||99,5%|full.M1-B1.positive
III-0425|full.M1-B1.leaveOneOut.value||+0,051|full.M1-B1.leaveOneOut · value
III-0426|full.M1-B1.leaveOneOut.record||khóa record.M1-B1.influential|full.M1-B1.leaveOneOut · record
III-0427|full.M1-P1.delta||+0,068|full.M1-P1.delta
III-0428|full.M1-P1.ci.lower||+0,027|full.M1-P1.ci · lower
III-0429|full.M1-P1.ci.upper||+0,099|full.M1-P1.ci · upper
III-0430|full.M1-P1.positive||99,8%|full.M1-P1.positive
III-0431|full.M1-P1.leaveOneOut.value||+0,056|full.M1-P1.leaveOneOut · value
III-0432|full.M1-P1.leaveOneOut.record||222|full.M1-P1.leaveOneOut · record
III-0433|full.M1-A1.delta||+0,052|full.M1-A1.delta
III-0434|full.M1-A1.ci.lower||-0,009|full.M1-A1.ci · lower
III-0435|full.M1-A1.ci.upper||+0,079|full.M1-A1.ci · upper
III-0436|full.M1-A1.positive||94,7%|full.M1-A1.positive
III-0437|full.M1-A1.leaveOneOut.value||+0,022|full.M1-A1.leaveOneOut · value
III-0438|full.M1-A1.leaveOneOut.record||232|full.M1-A1.leaveOneOut · record
III-0439|full.M1-B1.delta.seeds.lower||+0,060|full.M1-B1.delta.seeds · lower
III-0440|full.M1-B1.delta.seeds.upper||+0,066|full.M1-B1.delta.seeds · upper
III-0441|full.interaction||+0,072|full.interaction
III-0442|full.interaction.ci.lower||+0,018|full.interaction.ci · lower
III-0443|full.interaction.ci.upper||+0,119|full.interaction.ci · upper
III-0444|full.interaction.positive||99,3%|full.interaction.positive
## From 30 s on, and the refit readouts · 4.5
III-0445|warm.A1||0,108|warm.A1
III-0446|warm.B1||0,096|warm.B1
III-0447|warm.B2||0,096|warm.B2
III-0448|warm.Q1||0,094|warm.Q1
III-0449|warm.Q2||0,089|warm.Q2
III-0450|warm.P1||0,098|warm.P1
III-0451|warm.P2||0,098|warm.P2
III-0452|warm.M1||0,226|warm.M1
III-0453|warm.M2||0,087|warm.M2
III-0454|warm.P1-B1.delta|rounded|+0,002|warm.P1-B1.delta
III-0455|warm.P1-B1.ci.lower||-0,010|warm.P1-B1.ci · lower
III-0456|warm.P1-B1.ci.upper||+0,015|warm.P1-B1.ci · upper
III-0457|warm.P1-B1.positive||61,2%|warm.P1-B1.positive
III-0458|warm.P1-B1.leaveOneOut.value||-0,004|warm.P1-B1.leaveOneOut · value
III-0459|warm.M1-Q1.delta||+0,132|warm.M1-Q1.delta
III-0460|warm.M1-Q1.ci.lower||+0,022|warm.M1-Q1.ci · lower
III-0461|warm.M1-Q1.ci.upper||+0,188|warm.M1-Q1.ci · upper
III-0462|warm.M1-Q1.positive||99,5%|warm.M1-Q1.positive
III-0463|warm.M1-Q1.leaveOneOut.value||+0,066|warm.M1-Q1.leaveOneOut · value
III-0464|warm.P2-B2.delta|rounded|+0,002|warm.P2-B2.delta
III-0465|warm.P2-B2.ci.lower||-0,011|warm.P2-B2.ci · lower
III-0466|warm.P2-B2.ci.upper||+0,014|warm.P2-B2.ci · upper
III-0467|warm.P2-B2.positive||61,0%|warm.P2-B2.positive
III-0468|warm.P2-B2.leaveOneOut.value||-0,005|warm.P2-B2.leaveOneOut · value
III-0469|warm.M2-Q2.delta||-0,002|warm.M2-Q2.delta
III-0470|warm.M2-Q2.ci.lower||-0,014|warm.M2-Q2.ci · lower
III-0471|warm.M2-Q2.ci.upper||+0,012|warm.M2-Q2.ci · upper
III-0472|warm.M2-Q2.positive||38,2%|warm.M2-Q2.positive
III-0473|warm.M2-Q2.leaveOneOut.value||-0,011|warm.M2-Q2.leaveOneOut · value
III-0474|warm.M1-B1.delta||+0,131|warm.M1-B1.delta
III-0475|warm.M1-B1.ci.lower||+0,020|warm.M1-B1.ci · lower
III-0476|warm.M1-B1.ci.upper||+0,180|warm.M1-B1.ci · upper
III-0477|warm.M1-B1.positive||99,5%|warm.M1-B1.positive
III-0478|warm.M1-B1.leaveOneOut.value||+0,068|warm.M1-B1.leaveOneOut · value
III-0479|warm.M1-B1.leaveOneOut.record||232|warm.M1-B1.leaveOneOut · record
III-0480|warm.M1-P1.delta||+0,128|warm.M1-P1.delta
III-0481|warm.M1-P1.ci.lower||+0,031|warm.M1-P1.ci · lower
III-0482|warm.M1-P1.ci.upper||+0,177|warm.M1-P1.ci · upper
III-0483|warm.M1-P1.positive||99,9%|warm.M1-P1.positive
III-0484|warm.M1-P1.leaveOneOut.value||+0,070|warm.M1-P1.leaveOneOut · value
III-0485|warm.M1-P1.leaveOneOut.record||232|warm.M1-P1.leaveOneOut · record
III-0486|warm.M1-A1.delta||+0,118|warm.M1-A1.delta
III-0487|warm.M1-A1.ci.lower||-0,006|warm.M1-A1.ci · lower
III-0488|warm.M1-A1.ci.upper||+0,180|warm.M1-A1.ci · upper
III-0489|warm.M1-A1.positive||96,3%|warm.M1-A1.positive
III-0490|warm.M1-A1.leaveOneOut.value||+0,031|warm.M1-A1.leaveOneOut · value
III-0491|warm.M1-A1.leaveOneOut.record||232|warm.M1-A1.leaveOneOut · record
III-0492|warm.refit.extraTP||119|warm.refit.extraTP
III-0493|warm.refit.extraTP232||113|warm.refit.extraTP232
III-0494|warm.drop232.oldF1||0,228|warm.drop232.oldF1
III-0495|warm.drop232.refitF1||0,236|warm.drop232.refitF1
III-0495.1|warm.M1.oldF1|new|0,000|warm.M1.oldF1
III-0495.2|warm.refit-old.delta|new|+0,000|warm.refit-old.delta
III-0495.3|warm.refit-old.ci.lower|new|+0,000|warm.refit-old.ci · lower
III-0495.4|warm.refit-old.ci.upper|new|+0,000|warm.refit-old.ci · upper
III-0495.5|warm.refit-old.positive|new|0,0%|warm.refit-old.positive
III-0495.6|warm.refit-old.leaveOneOut.value|new|+0,000|warm.refit-old.leaveOneOut · value
III-0495.7|warm.refit-old.leaveOneOut.record|new|0|warm.refit-old.leaveOneOut · record
III-0496|warm.232.first.count||268|warm.232.first.count
III-0497|warm.232.first.oldPercent||19%|warm.232.first.oldPercent
III-0498|warm.232.first.refitPercent||61%|warm.232.first.refitPercent
III-0499|warm.232.second.count||253|warm.232.second.count
III-0500|warm.232.second.oldPercent||0,1%|warm.232.second.oldPercent
III-0501|warm.232.second.refitPercent||0,1%|warm.232.second.refitPercent
III-0502|warm.232.later.count||843|warm.232.later.count
III-0503|warm.232.later.oldPercent||dưới 0,1%|warm.232.later.oldPercent
III-0504|warm.232.later.refitPercent||dưới 0,1%|warm.232.later.refitPercent
III-0505|warm.232.normalAfterSVEB.count||268|warm.232.normalAfterSVEB.count
III-0506|warm.232.normalAfterSVEB.oldPercent||0,5%|warm.232.normalAfterSVEB.oldPercent
III-0507|warm.232.normalAfterSVEB.refitPercent||0,5%|warm.232.normalAfterSVEB.refitPercent
III-0508|warm.232.normalAfterNormal.count||120|warm.232.normalAfterNormal.count
III-0509|warm.232.normalAfterNormal.oldPercent||0%|warm.232.normalAfterNormal.oldPercent
III-0510|warm.232.normalAfterNormal.refitPercent||0,6%|warm.232.normalAfterNormal.refitPercent
III-0511|warm.232.oldAUC||0,357|warm.232.oldAUC
III-0512|warm.232.refitAUC||0,385|warm.232.refitAUC
III-0513|start.ds1.count||843|start.ds1.count
III-0514|start.ds1.n||764|start.ds1.n
III-0515|start.ds1.sveb||16|start.ds1.sveb
III-0516|start.ds1.veb||63|start.ds1.veb
III-0517|start.ds1.n.pct||90,6|start.ds1.n.pct
III-0518|start.ds1.sveb.pct||1,9|start.ds1.sveb.pct
III-0519|start.ds1.veb.pct||7,5|start.ds1.veb.pct
III-0520|warm.perBeat.approx||0,10|warm.perBeat.approx
III-0521|start.drop232.countN||224|start.drop232.countN
III-0522|start.drop232.percentile||0,462|start.drop232.percentile
III-0523|warm.drop232.percentile||0,491|warm.drop232.percentile
III-0524|warm.drop232.countN||43.108|warm.drop232.countN
III-0525|cv.M1-B1.sveb.delta||+0,037|cv.M1-B1.sveb.delta
III-0526|cv.M1-B1.sveb.ci.lower||-0,102|cv.M1-B1.sveb.ci · lower
III-0527|cv.M1-B1.sveb.ci.upper||+0,176|cv.M1-B1.sveb.ci · upper
III-0528|cv.M1-B1.sveb.p||0,57|cv.M1-B1.sveb.p
III-0529|cv.M1-B1.macro.delta||+0,033|cv.M1-B1.macro.delta
III-0530|cv.M1-B1.macro.ci.lower||-0,017|cv.M1-B1.macro.ci · lower
III-0531|cv.M1-B1.macro.ci.upper||+0,083|cv.M1-B1.macro.ci · upper
III-0532|cv.M1-B1.macro.p||0,17|cv.M1-B1.macro.p
## Controls without loops · 4.6
III-0533|ab.B1-B2.sveb|rounded|+0,002|ab.B1-B2.sveb
III-0534|ab.B1-B2.sveb.ci.lower||-0,005|ab.B1-B2.sveb.ci · lower
III-0535|ab.B1-B2.sveb.ci.upper||+0,011|ab.B1-B2.sveb.ci · upper
III-0536|ab.B1-B2.sveb.positive||71|ab.B1-B2.sveb.positive
III-0537|ab.B1-B2.warm.sveb|rounded|0,000|ab.B1-B2.warm.sveb
III-0538|ab.B1-B2.macro|rounded|+0,002|ab.B1-B2.macro
III-0539|ab.B1-B2.veb|rounded|+0,003|ab.B1-B2.veb
III-0540|ab.Q1-Q2.sveb||+0,004|ab.Q1-Q2.sveb
III-0541|ab.Q1-Q2.sveb.ci.lower||-0,009|ab.Q1-Q2.sveb.ci · lower
III-0542|ab.Q1-Q2.sveb.ci.upper||+0,019|ab.Q1-Q2.sveb.ci · upper
III-0543|ab.Q1-Q2.sveb.positive||73|ab.Q1-Q2.sveb.positive
III-0544|ab.Q1-Q2.warm.sveb||+0,005|ab.Q1-Q2.warm.sveb
III-0545|ab.Q1-Q2.macro||+0,008|ab.Q1-Q2.macro
III-0546|ab.Q1-Q2.veb||+0,019|ab.Q1-Q2.veb
III-0547|ab.P1-P2.sveb||+0,002|ab.P1-P2.sveb
III-0548|ab.P1-P2.sveb.ci.lower||-0,003|ab.P1-P2.sveb.ci · lower
III-0549|ab.P1-P2.sveb.ci.upper||+0,011|ab.P1-P2.sveb.ci · upper
III-0550|ab.P1-P2.warm.sveb||-0,000|ab.P1-P2.warm.sveb
III-0551|ab.P1-P2.macro||+0,002|ab.P1-P2.macro
III-0552|ab.P1-P2.veb||+0,003|ab.P1-P2.veb
III-0553|ab.M1-M2.sveb||+0,074|ab.M1-M2.sveb
III-0554|ab.M1-M2.sveb.ci.lower||+0,016|ab.M1-M2.sveb.ci · lower
III-0555|ab.M1-M2.sveb.ci.upper||+0,122|ab.M1-M2.sveb.ci · upper
III-0556|ab.M1-M2.sveb.positive||99,1|ab.M1-M2.sveb.positive
III-0557|ab.M1-M2.warm.sveb|rounded|+0,139|ab.M1-M2.warm.sveb
III-0558|ab.M1-M2.macro|rounded|+0,030|ab.M1-M2.macro
III-0559|ab.M1-M2.veb|rounded|+0,006|ab.M1-M2.veb
III-0560|ab.P1-P2.sveb.positive||76|ab.P1-P2.sveb.positive
III-0561|ab.P1-P2.warm.sveb.ci.lower||-0,003|ab.P1-P2.warm.sveb.ci · lower
III-0562|ab.P1-P2.warm.sveb.ci.upper||+0,002|ab.P1-P2.warm.sveb.ci · upper
III-0563|firing.P1.ds1||11,41|firing.P1.ds1
III-0564|firing.P2.ds1||11,39|firing.P2.ds1
III-0565|firing.P1-P2.ds1||+0,02|firing.P1-P2.ds1
## Per record · 4.7
III-0566|record.minimum20.count||8|record.minimum20.count
III-0567|record.M1-B1.tp.largestGains#1||232|record.M1-B1.tp.largestGains · position 1
III-0568|record.M1-B1.tp.largestGains#2||222|record.M1-B1.tp.largestGains · position 2
III-0569|record.M1-B1.tp.largestGains#3||213|record.M1-B1.tp.largestGains · position 3
III-0570|record.M1-B1.tp.lossRecords#1||210|record.M1-B1.tp.lossRecords · position 1
III-0571|record.M1-B1.tp.lossRecords#2||200|record.M1-B1.tp.lossRecords · position 2
III-0572|record.M1-B1.tp.lossRecordCount||2|record.M1-B1.tp.lossRecordCount
III-0573|record.M1-B1.influential||222|record.M1-B1.influential
III-0574|record.mostSVEB||232|record.mostSVEB
III-0575|record.100.sveb||33|record.100.sveb
III-0576|record.100.A1.TPFP.TP||14|record.100.A1.TPFP · TP
III-0577|record.100.A1.TPFP.FP||0|record.100.A1.TPFP · FP
III-0578|record.100.B1.TPFP.TP||17|record.100.B1.TPFP · TP
III-0579|record.100.B1.TPFP.FP||0|record.100.B1.TPFP · FP
III-0580|record.100.Q1.TPFP.TP||16|record.100.Q1.TPFP · TP
III-0581|record.100.Q1.TPFP.FP||2|record.100.Q1.TPFP · FP
III-0582|record.100.M1.TPFP.TP||20|record.100.M1.TPFP · TP
III-0583|record.100.M1.TPFP.FP||0|record.100.M1.TPFP · FP
III-0584|record.100.M1-B1.tp||+3|record.100.M1-B1.tp
III-0585|record.100.M1-Q1.tp||+4|record.100.M1-Q1.tp
III-0586|record.200.sveb||30|record.200.sveb
III-0587|record.200.A1.TPFP.TP||9|record.200.A1.TPFP · TP
III-0588|record.200.A1.TPFP.FP||114|record.200.A1.TPFP · FP
III-0589|record.200.B1.TPFP.TP||9|record.200.B1.TPFP · TP
III-0590|record.200.B1.TPFP.FP||49|record.200.B1.TPFP · FP
III-0591|record.200.Q1.TPFP.TP||8|record.200.Q1.TPFP · TP
III-0592|record.200.Q1.TPFP.FP||51|record.200.Q1.TPFP · FP
III-0593|record.200.M1.TPFP.TP||4|record.200.M1.TPFP · TP
III-0594|record.200.M1.TPFP.FP||28|record.200.M1.TPFP · FP
III-0595|record.200.M1-B1.tp||-5|record.200.M1-B1.tp
III-0596|record.200.M1-Q1.tp||-4|record.200.M1-Q1.tp
III-0597|record.202.sveb||55|record.202.sveb
III-0598|record.202.A1.TPFP.TP||38|record.202.A1.TPFP · TP
III-0599|record.202.A1.TPFP.FP||107|record.202.A1.TPFP · FP
III-0600|record.202.B1.TPFP.TP||36|record.202.B1.TPFP · TP
III-0601|record.202.B1.TPFP.FP||105|record.202.B1.TPFP · FP
III-0602|record.202.Q1.TPFP.TP||35|record.202.Q1.TPFP · TP
III-0603|record.202.Q1.TPFP.FP||110|record.202.Q1.TPFP · FP
III-0604|record.202.M1.TPFP.TP||39|record.202.M1.TPFP · TP
III-0605|record.202.M1.TPFP.FP||145|record.202.M1.TPFP · FP
III-0606|record.202.M1-B1.tp||+3|record.202.M1-B1.tp
III-0607|record.202.M1-Q1.tp||+4|record.202.M1-Q1.tp
III-0608|record.210.sveb||22|record.210.sveb
III-0609|record.210.A1.TPFP.TP||16|record.210.A1.TPFP · TP
III-0610|record.210.A1.TPFP.FP||207|record.210.A1.TPFP · FP
III-0611|record.210.B1.TPFP.TP||14|record.210.B1.TPFP · TP
III-0612|record.210.B1.TPFP.FP||176|record.210.B1.TPFP · FP
III-0613|record.210.Q1.TPFP.TP||12|record.210.Q1.TPFP · TP
III-0614|record.210.Q1.TPFP.FP||171|record.210.Q1.TPFP · FP
III-0615|record.210.M1.TPFP.TP||6|record.210.M1.TPFP · TP
III-0616|record.210.M1.TPFP.FP||43|record.210.M1.TPFP · FP
III-0617|record.210.M1-B1.tp||-8|record.210.M1-B1.tp
III-0618|record.210.M1-Q1.tp||-6|record.210.M1-Q1.tp
III-0619|record.213.sveb||28|record.213.sveb
III-0620|record.213.A1.TPFP.TP||0|record.213.A1.TPFP · TP
III-0621|record.213.A1.TPFP.FP||29|record.213.A1.TPFP · FP
III-0622|record.213.B1.TPFP.TP||1|record.213.B1.TPFP · TP
III-0623|record.213.B1.TPFP.FP||39|record.213.B1.TPFP · FP
III-0624|record.213.Q1.TPFP.TP||2|record.213.Q1.TPFP · TP
III-0625|record.213.Q1.TPFP.FP||45|record.213.Q1.TPFP · FP
III-0626|record.213.M1.TPFP.TP||22|record.213.M1.TPFP · TP
III-0627|record.213.M1.TPFP.FP||257|record.213.M1.TPFP · FP
III-0628|record.213.M1-B1.tp||+21|record.213.M1-B1.tp
III-0629|record.213.M1-Q1.tp||+20|record.213.M1-Q1.tp
III-0630|record.222.sveb||209|record.222.sveb
III-0631|record.222.A1.TPFP.TP||69|record.222.A1.TPFP · TP
III-0632|record.222.A1.TPFP.FP||69|record.222.A1.TPFP · FP
III-0633|record.222.B1.TPFP.TP||61|record.222.B1.TPFP · TP
III-0634|record.222.B1.TPFP.FP||116|record.222.B1.TPFP · FP
III-0635|record.222.Q1.TPFP.TP||57|record.222.Q1.TPFP · TP
III-0636|record.222.Q1.TPFP.FP||120|record.222.Q1.TPFP · FP
III-0637|record.222.M1.TPFP.TP||95|record.222.M1.TPFP · TP
III-0638|record.222.M1.TPFP.FP||133|record.222.M1.TPFP · FP
III-0639|record.222.M1-B1.tp||+34|record.222.M1-B1.tp
III-0640|record.222.M1-Q1.tp||+38|record.222.M1-Q1.tp
III-0641|record.232.sveb||1.382|record.232.sveb
III-0642|record.232.A1.TPFP.TP||1|record.232.A1.TPFP · TP
III-0643|record.232.A1.TPFP.FP||0|record.232.A1.TPFP · FP
III-0644|record.232.B1.TPFP.TP||3|record.232.B1.TPFP · TP
III-0645|record.232.B1.TPFP.FP||0|record.232.B1.TPFP · FP
III-0646|record.232.Q1.TPFP.TP||3|record.232.Q1.TPFP · TP
III-0647|record.232.Q1.TPFP.FP||1|record.232.Q1.TPFP · FP
III-0648|record.232.M1.TPFP.TP||55|record.232.M1.TPFP · TP
III-0649|record.232.M1.TPFP.FP||1|record.232.M1.TPFP · FP
III-0650|record.232.M1-B1.tp||+52|record.232.M1-B1.tp
III-0651|record.232.M1-Q1.tp||+52|record.232.M1-Q1.tp
III-0652|record.234.sveb||50|record.234.sveb
III-0653|record.234.A1.TPFP.TP||6|record.234.A1.TPFP · TP
III-0654|record.234.A1.TPFP.FP||0|record.234.A1.TPFP · FP
III-0655|record.234.B1.TPFP.TP||8|record.234.B1.TPFP · TP
III-0656|record.234.B1.TPFP.FP||0|record.234.B1.TPFP · FP
III-0657|record.234.Q1.TPFP.TP||5|record.234.Q1.TPFP · TP
III-0658|record.234.Q1.TPFP.FP||1|record.234.Q1.TPFP · FP
III-0659|record.234.M1.TPFP.TP||14|record.234.M1.TPFP · TP
III-0660|record.234.M1.TPFP.FP||1|record.234.M1.TPFP · FP
III-0661|record.234.M1-B1.tp||+6|record.234.M1-B1.tp
III-0662|record.234.M1-Q1.tp||+9|record.234.M1-Q1.tp
## Without record 202 in the test · 4.7
III-0663|drop202.A1.f1||0,087|drop202.A1.f1
III-0664|drop202232.A1.f1||0,177|drop202232.A1.f1
III-0665|drop202.A1.macro||0,603|drop202.A1.macro
III-0666|drop202.B1.f1||0,078|drop202.B1.f1
III-0667|drop202232.B1.f1||0,142|drop202232.B1.f1
III-0668|drop202.B1.macro||0,611|drop202.B1.macro
III-0669|drop202.B2.f1||0,077|drop202.B2.f1
III-0670|drop202232.B2.f1||0,139|drop202232.B2.f1
III-0671|drop202.B2.macro||0,610|drop202.B2.macro
III-0672|drop202.Q1.f1||0,075|drop202.Q1.f1
III-0673|drop202232.Q1.f1||0,136|drop202232.Q1.f1
III-0674|drop202.Q1.macro||0,608|drop202.Q1.macro
III-0675|drop202.Q2.f1||0,072|drop202.Q2.f1
III-0676|drop202232.Q2.f1||0,132|drop202232.Q2.f1
III-0677|drop202.Q2.macro||0,605|drop202.Q2.macro
III-0678|drop202.P1.f1||0,074|drop202.P1.f1
III-0679|drop202232.P1.f1||0,132|drop202232.P1.f1
III-0680|drop202.P1.macro||0,611|drop202.P1.macro
III-0681|drop202.P2.f1||0,073|drop202.P2.f1
III-0682|drop202232.P2.f1||0,129|drop202232.P2.f1
III-0683|drop202.P2.macro||0,610|drop202.P2.macro
III-0684|drop202.M1.f1||0,147|drop202.M1.f1
III-0685|drop202232.M1.f1||0,212|drop202232.M1.f1
III-0686|drop202.M1.macro||0,671|drop202.M1.macro
III-0687|drop202.M2.f1||0,074|drop202.M2.f1
III-0688|drop202232.M2.f1||0,130|drop202232.M2.f1
III-0689|drop202.M2.macro||0,645|drop202.M2.macro
III-0690|drop202.M1-B1.delta||+0,069|drop202.M1-B1.delta
III-0691|drop202.M1-B1.ci.lower||+0,023|drop202.M1-B1.ci · lower
III-0692|drop202.M1-B1.ci.upper||+0,102|drop202.M1-B1.ci · upper
III-0693|drop202.M1-B1.positive||99,7%|drop202.M1-B1.positive
III-0694|drop202.M1-B1.leaveOneOut.value||+0,055|drop202.M1-B1.leaveOneOut · value
III-0695|drop202.M1-B1.leaveOneOut.record||222|drop202.M1-B1.leaveOneOut · record
III-0696|drop202.M1-P1.delta||+0,073|drop202.M1-P1.delta
III-0697|drop202.M1-P1.ci.lower||+0,035|drop202.M1-P1.ci · lower
III-0698|drop202.M1-P1.ci.upper||+0,111|drop202.M1-P1.ci · upper
III-0699|drop202.M1-P1.positive||99,9%|drop202.M1-P1.positive
III-0700|drop202.M1-P1.leaveOneOut.value||+0,060|drop202.M1-P1.leaveOneOut · value
III-0701|drop202.M1-P1.leaveOneOut.record||222|drop202.M1-P1.leaveOneOut · record
III-0702|drop202.M1-Q1.delta||+0,072|drop202.M1-Q1.delta
III-0703|drop202.M1-Q1.ci.lower||+0,018|drop202.M1-Q1.ci · lower
III-0704|drop202.M1-Q1.ci.upper||+0,119|drop202.M1-Q1.ci · upper
III-0705|drop202.M1-Q1.positive||99,2%|drop202.M1-Q1.positive
III-0706|drop202.M1-Q1.leaveOneOut.value||+0,052|drop202.M1-Q1.leaveOneOut · value
III-0707|drop202.M1-M2.delta||+0,073|drop202.M1-M2.delta
III-0708|drop202.M1-M2.ci.lower||+0,009|drop202.M1-M2.ci · lower
III-0709|drop202.M1-M2.ci.upper||+0,125|drop202.M1-M2.ci · upper
III-0710|drop202.M1-M2.positive||98,7%|drop202.M1-M2.positive
III-0711|drop202.M1-M2.leaveOneOut.value||+0,053|drop202.M1-M2.leaveOneOut · value
III-0712|drop202.M1-M2.leaveOneOut.record||222|drop202.M1-M2.leaveOneOut · record
III-0713|drop202.M1-A1.delta||+0,059|drop202.M1-A1.delta
III-0714|drop202.M1-A1.ci.lower||+0,005|drop202.M1-A1.ci · lower
III-0715|drop202.M1-A1.ci.upper||+0,085|drop202.M1-A1.ci · upper
III-0716|drop202.M1-A1.positive||98,4%|drop202.M1-A1.positive
III-0717|drop202.M1-A1.leaveOneOut.value||+0,034|drop202.M1-A1.leaveOneOut · value
III-0718|drop202.M1-A1.leaveOneOut.record||232|drop202.M1-A1.leaveOneOut · record
## Without record 201 in training · 4.7
III-0719|drop201.A1.f1||0,104|drop201.A1.f1
III-0720|drop201.A1.macro||0,608|drop201.A1.macro
III-0721|drop201.B1.f1||0,094|drop201.B1.f1
III-0722|drop201.B1.macro||0,616|drop201.B1.macro
III-0723|drop201.B2.f1||0,092|drop201.B2.f1
III-0724|drop201.B2.macro||0,614|drop201.B2.macro
III-0725|drop201.Q1.f1||0,089|drop201.Q1.f1
III-0726|drop201.Q1.macro||0,613|drop201.Q1.macro
III-0727|drop201.Q2.f1||0,086|drop201.Q2.f1
III-0728|drop201.Q2.macro||0,606|drop201.Q2.macro
III-0729|drop201.P1.f1||0,092|drop201.P1.f1
III-0730|drop201.P1.macro||0,617|drop201.P1.macro
III-0731|drop201.P2.f1||0,089|drop201.P2.f1
III-0732|drop201.P2.macro||0,614|drop201.P2.macro
III-0733|drop201.M1.f1||0,153|drop201.M1.f1
III-0734|drop201.M1.macro||0,670|drop201.M1.macro
III-0735|drop201.M2.f1||0,088|drop201.M2.f1
III-0736|drop201.M2.macro||0,645|drop201.M2.macro
III-0737|drop201.M1-B1.ci.lower||+0,012|drop201.M1-B1.ci · lower
III-0738|drop201.M1-B1.ci.upper||+0,091|drop201.M1-B1.ci · upper
III-0739|drop201.M1-B1.positive||99,2%|drop201.M1-B1.positive
III-0740|drop201.M1-B1.leaveOneOut.value||+0,044|drop201.M1-B1.leaveOneOut · value
III-0741|drop201.M1-P1.ci.lower||+0,017|drop201.M1-P1.ci · lower
III-0742|drop201.M1-P1.ci.upper||+0,096|drop201.M1-P1.ci · upper
III-0743|drop201.M1-P1.positive||99,6%|drop201.M1-P1.positive
III-0744|drop201.M1-P1.leaveOneOut.value||+0,047|drop201.M1-P1.leaveOneOut · value
III-0745|drop201.M1-Q1.ci.lower||+0,010|drop201.M1-Q1.ci · lower
III-0746|drop201.M1-Q1.ci.upper||+0,109|drop201.M1-Q1.ci · upper
III-0747|drop201.M1-Q1.positive||98,7%|drop201.M1-Q1.positive
III-0748|drop201.M1-Q1.leaveOneOut.value||+0,049|drop201.M1-Q1.leaveOneOut · value
III-0749|drop201.M1-M2.ci.lower||+0,009|drop201.M1-M2.ci · lower
III-0750|drop201.M1-M2.ci.upper||+0,112|drop201.M1-M2.ci · upper
III-0751|drop201.M1-M2.positive||98,2%|drop201.M1-M2.positive
III-0752|drop201.M1-M2.leaveOneOut.value||+0,044|drop201.M1-M2.leaveOneOut · value
III-0753|drop201.M1-A1.ci.lower||-0,010|drop201.M1-A1.ci · lower
III-0754|drop201.M1-A1.ci.upper||+0,080|drop201.M1-A1.ci · upper
III-0755|drop201.M1-A1.positive||94,0%|drop201.M1-A1.positive
III-0756|drop201.M1-A1.leaveOneOut.value||+0,018|drop201.M1-A1.leaveOneOut · value
## Forgetting time · 4.8
III-0757|forget.median||5,4|forget.median
III-0758|forget.seed2026.median||4,8|forget.seed2026.median
III-0759|forget.seed69.median||6,4|forget.seed69.median
III-0760|forget.seed420.median||5,3|forget.seed420.median
III-0761|forget.p90.range.lower||7,0|forget.p90.range · lower
III-0762|forget.p90.range.upper||8,7|forget.p90.range · upper
III-0763|forget.trials||198|forget.trials
III-0764|forget.max||14,5|forget.max
III-0765|forget.sec1.mismatchPct||0,6|forget.sec1.mismatchPct
III-0766|forget.sec2.mismatchPct.lower||0,07|forget.sec2.mismatchPct · lower
III-0767|forget.sec2.mismatchPct.upper||0,14|forget.sec2.mismatchPct · upper
III-0768|forget.sec3.mismatchPct.lower||0,03|forget.sec3.mismatchPct · lower
III-0769|forget.sec3.mismatchPct.upper||0,06|forget.sec3.mismatchPct · upper
## Timing of the beats and SVEB scores · 4.8-4.9
III-0770|rr.drop232.coveredN||43.817|rr.drop232.coveredN
III-0771|rr.drop232.totalN||43.818|rr.drop232.totalN
III-0772|rr.0305.count||758|rr.0305.count
III-0773|rr.0305.A1||0,94|rr.0305.A1
III-0774|rr.0305.B1||0,92|rr.0305.B1
III-0775|rr.0305.P1||0,92|rr.0305.P1
III-0776|rr.0305.Q1||0,93|rr.0305.Q1
III-0777|rr.0305.M1||0,94|rr.0305.M1
III-0778|rr.0506.count||4.736|rr.0506.count
III-0779|rr.0506.A1||0,48|rr.0506.A1
III-0780|rr.0506.B1||0,63|rr.0506.B1
III-0781|rr.0506.P1||0,66|rr.0506.P1
III-0782|rr.0506.Q1||0,63|rr.0506.Q1
III-0783|rr.0506.M1||0,89|rr.0506.M1
III-0784|rr.0607.count||9.888|rr.0607.count
III-0785|rr.0607.A1||0,38|rr.0607.A1
III-0786|rr.0607.B1||0,46|rr.0607.B1
III-0787|rr.0607.P1||0,51|rr.0607.P1
III-0788|rr.0607.Q1||0,47|rr.0607.Q1
III-0789|rr.0607.M1||0,60|rr.0607.M1
III-0790|rr.0708.count||7.619|rr.0708.count
III-0791|rr.0708.A1||0,28|rr.0708.A1
III-0792|rr.0708.B1||0,32|rr.0708.B1
III-0793|rr.0708.P1||0,35|rr.0708.P1
III-0794|rr.0708.Q1||0,34|rr.0708.Q1
III-0795|rr.0708.M1||0,12|rr.0708.M1
III-0796|rr.0809.count||8.755|rr.0809.count
III-0797|rr.0809.A1||0,63|rr.0809.A1
III-0798|rr.0809.B1||0,53|rr.0809.B1
III-0799|rr.0809.P1||0,47|rr.0809.P1
III-0800|rr.0809.Q1||0,52|rr.0809.Q1
III-0801|rr.0809.M1||0,44|rr.0809.M1
III-0802|rr.0911.count||7.101|rr.0911.count
III-0803|rr.0911.A1||0,59|rr.0911.A1
III-0804|rr.0911.B1||0,52|rr.0911.B1
III-0805|rr.0911.P1||0,50|rr.0911.P1
III-0806|rr.0911.Q1||0,50|rr.0911.Q1
III-0807|rr.0911.M1||0,51|rr.0911.M1
III-0808|rr.1115.count||4.429|rr.1115.count
III-0809|rr.1115.A1||0,73|rr.1115.A1
III-0810|rr.1115.B1||0,67|rr.1115.B1
III-0811|rr.1115.P1||0,68|rr.1115.P1
III-0812|rr.1115.Q1||0,66|rr.1115.Q1
III-0813|rr.1115.M1||0,47|rr.1115.M1
III-0814|rr.1530.count||531|rr.1530.count
III-0815|rr.1530.A1||0,68|rr.1530.A1
III-0816|rr.1530.B1||0,67|rr.1530.B1
III-0817|rr.1530.P1||0,63|rr.1530.P1
III-0818|rr.1530.Q1||0,59|rr.1530.Q1
III-0819|rr.1530.M1||0,11|rr.1530.M1
III-0820|rr.otherSVEB.count||455|rr.otherSVEB.count
III-0821|rr.otherSVEB.A1||0,97|rr.otherSVEB.A1
III-0822|rr.otherSVEB.B1||0,95|rr.otherSVEB.B1
III-0823|rr.otherSVEB.P1||0,95|rr.otherSVEB.P1
III-0824|rr.otherSVEB.Q1||0,95|rr.otherSVEB.Q1
III-0825|rr.otherSVEB.M1||0,96|rr.otherSVEB.M1
III-0826|sequence.otherSVEB.rr||0,48|sequence.otherSVEB.rr
III-0827|sequence.otherSVEB.relativeRR||0,67|sequence.otherSVEB.relativeRR
III-0828|rr.record.123.longCount||264|rr.record.123.longCount
III-0829|rr.record.123.typicalCount||314|rr.record.123.typicalCount
III-0830|rr.record.123.A1||+0,15|rr.record.123.A1
III-0831|rr.record.123.B1||+0,15|rr.record.123.B1
III-0832|rr.record.123.P1||+0,14|rr.record.123.P1
III-0833|rr.record.123.Q1||+0,09|rr.record.123.Q1
III-0834|rr.record.123.M1||-0,15|rr.record.123.M1
III-0835|rr.record.202.longCount||24|rr.record.202.longCount
III-0836|rr.record.202.typicalCount||565|rr.record.202.typicalCount
III-0837|rr.record.202.A1||+0,02|rr.record.202.A1
III-0838|rr.record.202.B1||-0,13|rr.record.202.B1
III-0839|rr.record.202.P1||-0,09|rr.record.202.P1
III-0840|rr.record.202.Q1||-0,04|rr.record.202.Q1
III-0841|rr.record.202.M1||-0,27|rr.record.202.M1
III-0842|rr.record.214.longCount||38|rr.record.214.longCount
III-0843|rr.record.214.typicalCount||904|rr.record.214.typicalCount
III-0844|rr.record.214.A1||+0,00|rr.record.214.A1
III-0845|rr.record.214.B1||-0,03|rr.record.214.B1
III-0846|rr.record.214.P1||-0,03|rr.record.214.P1
III-0847|rr.record.214.Q1||+0,04|rr.record.214.Q1
III-0848|rr.record.214.M1||+0,13|rr.record.214.M1
III-0849|rr.record.219.longCount||139|rr.record.219.longCount
III-0850|rr.record.219.typicalCount||934|rr.record.219.typicalCount
III-0851|rr.record.219.A1||+0,09|rr.record.219.A1
III-0852|rr.record.219.B1||+0,14|rr.record.219.B1
III-0853|rr.record.219.P1||+0,10|rr.record.219.P1
III-0854|rr.record.219.Q1||+0,08|rr.record.219.Q1
III-0855|rr.record.219.M1||-0,21|rr.record.219.M1
III-0856|rr.record.221.longCount||41|rr.record.221.longCount
III-0857|rr.record.221.typicalCount||632|rr.record.221.typicalCount
III-0858|rr.record.221.A1||+0,18|rr.record.221.A1
III-0859|rr.record.221.B1||+0,06|rr.record.221.B1
III-0860|rr.record.221.P1||+0,04|rr.record.221.P1
III-0861|rr.record.221.Q1||+0,02|rr.record.221.Q1
III-0862|rr.record.221.M1||-0,16|rr.record.221.M1
III-0863|rr.record.228.longCount||33|rr.record.228.longCount
III-0864|rr.record.228.typicalCount||1.259|rr.record.228.typicalCount
III-0865|rr.record.228.A1||-0,46|rr.record.228.A1
III-0866|rr.record.228.B1||-0,51|rr.record.228.B1
III-0867|rr.record.228.P1||-0,49|rr.record.228.P1
III-0868|rr.record.228.Q1||-0,28|rr.record.228.Q1
III-0869|rr.record.228.M1||-0,19|rr.record.228.M1
III-0870|rr.record.231.longCount||427|rr.record.231.longCount
III-0871|rr.record.231.typicalCount||1.136|rr.record.231.typicalCount
III-0872|rr.record.231.A1||+0,36|rr.record.231.A1
III-0873|rr.record.231.B1||+0,39|rr.record.231.B1
III-0874|rr.record.231.P1||+0,38|rr.record.231.P1
III-0875|rr.record.231.Q1||+0,31|rr.record.231.Q1
III-0876|rr.record.231.M1||-0,16|rr.record.231.M1
III-0877|rr.record.mean.A1||+0,05|rr.record.mean.A1
III-0878|rr.record.mean.B1||+0,01|rr.record.mean.B1
III-0879|rr.record.mean.P1||+0,01|rr.record.mean.P1
III-0880|rr.record.mean.Q1||+0,03|rr.record.mean.Q1
III-0881|rr.record.mean.M1||-0,15|rr.record.mean.M1
III-0882|rr.record.ci.A1.lower||-0,14|rr.record.ci.A1 · lower
III-0883|rr.record.ci.A1.upper||+0,20|rr.record.ci.A1 · upper
III-0884|rr.record.ci.B1.lower||-0,20|rr.record.ci.B1 · lower
III-0885|rr.record.ci.B1.upper||+0,19|rr.record.ci.B1 · upper
III-0886|rr.record.ci.P1.lower||-0,19|rr.record.ci.P1 · lower
III-0887|rr.record.ci.P1.upper||+0,17|rr.record.ci.P1 · upper
III-0888|rr.record.ci.Q1.lower||-0,10|rr.record.ci.Q1 · lower
III-0889|rr.record.ci.Q1.upper||+0,16|rr.record.ci.Q1 · upper
III-0890|rr.record.ci.M1.lower||-0,21|rr.record.ci.M1 · lower
III-0891|rr.record.ci.M1.upper||-0,04|rr.record.ci.M1 · upper
III-0892|rr.eligible.count||7|rr.eligible.count
III-0893|rr.negative.countWords||6|rr.negative.countWords
III-0894|rr.positive.record||214|rr.positive.record
## Firing rates · 4.8
III-0895|firing.M1.ds1||2,6|firing.M1.ds1
III-0896|firing.M1.excitatory.range.lower||2,8|firing.M1.excitatory.range · lower
III-0897|firing.M1.excitatory.range.upper||3,1|firing.M1.excitatory.range · upper
III-0898|firing.M1.inhibitory.range.lower||0,9|firing.M1.inhibitory.range · lower
III-0899|firing.M1.inhibitory.range.upper||1,8|firing.M1.inhibitory.range · upper
III-0900|firing.M1.silent.pct.lower||35|firing.M1.silent.pct · lower
III-0901|firing.M1.silent.pct.upper||37|firing.M1.silent.pct · upper
III-0902|firing.M1.active.range.lower||85|firing.M1.active.range · lower
III-0903|firing.M1.active.range.upper||88|firing.M1.active.range · upper
III-0904|firing.P1.seed2026||11,5|firing.P1.seed2026
## Record 232's effect on F1 and AUC · 4.9
III-0905|auc.A1.232||0,586|auc.A1.232
III-0906|auc.A1.other||0,825|auc.A1.other
III-0907|drop232.A1.f1||0,204|drop232.A1.f1
III-0908|auc.B1.232||0,651|auc.B1.232
III-0909|auc.B1.other||0,831|auc.B1.other
III-0910|drop232.B1.f1||0,167|drop232.B1.f1
III-0911|auc.B2.232||0,650|auc.B2.232
III-0912|auc.B2.other||0,828|auc.B2.other
III-0913|drop232.B2.f1||0,162|drop232.B2.f1
III-0914|auc.Q1.232||0,626|auc.Q1.232
III-0915|auc.Q1.other||0,840|auc.Q1.other
III-0916|drop232.Q1.f1||0,160|drop232.Q1.f1
III-0917|auc.Q2.232||0,632|auc.Q2.232
III-0918|auc.Q2.other||0,820|auc.Q2.other
III-0919|drop232.Q2.f1||0,154|drop232.Q2.f1
III-0920|auc.P1.232||0,680|auc.P1.232
III-0921|auc.P1.other||0,840|auc.P1.other
III-0922|drop232.P1.f1||0,158|drop232.P1.f1
III-0923|auc.P2.232||0,678|auc.P2.232
III-0924|auc.P2.other||0,839|auc.P2.other
III-0925|drop232.P2.f1||0,153|drop232.P2.f1
III-0926|auc.M1.232||0,360|auc.M1.232
III-0927|auc.M1.other||0,914|auc.M1.other
III-0928|drop232.M1.f1||0,226|drop232.M1.f1
III-0929|auc.M2.232||0,574|auc.M2.232
III-0930|auc.M2.other||0,832|auc.M2.other
III-0931|drop232.M2.f1||0,142|drop232.M2.f1
III-0932|drop232.M1.auc||0,913|drop232.M1.auc
III-0933|drop232.B1.auc||0,830|drop232.B1.auc
## Position in the SVEB runs · 4.9
III-0934|sequence.first.count||276|sequence.first.count
III-0935|sequence.length.median||4|sequence.length.median
III-0936|sequence.length.max||36|sequence.length.max
III-0937|sequence.singleton.count||18|sequence.singleton.count
III-0938|sequence.later.count||1.106|sequence.later.count
III-0939|sequence.later.pct||80%|sequence.later.pct
III-0940|sequence.232.totalN||398|sequence.232.totalN
III-0941|sequence.232.groupedN||397|sequence.232.groupedN
III-0942|sequence.first.rr||0,69|sequence.first.rr
III-0943|sequence.first.relativeRR||0,66|sequence.first.relativeRR
III-0944|sequence.first.B1||0,75|sequence.first.B1
III-0945|sequence.first.Q1||0,74|sequence.first.Q1
III-0946|sequence.first.M1||0,71|sequence.first.M1
III-0947|sequence.second.count||258|sequence.second.count
III-0948|sequence.second.rr||0,74|sequence.second.rr
III-0949|sequence.second.relativeRR||0,73|sequence.second.relativeRR
III-0950|sequence.second.B1||0,71|sequence.second.B1
III-0951|sequence.second.Q1||0,68|sequence.second.Q1
III-0952|sequence.second.M1||0,27|sequence.second.M1
III-0953|sequence.thirdToNinth.count||728|sequence.thirdToNinth.count
III-0954|sequence.thirdToNinth.rr||0,73|sequence.thirdToNinth.rr
III-0955|sequence.thirdToNinth.relativeRR||0,75|sequence.thirdToNinth.relativeRR
III-0956|sequence.thirdToNinth.B1||0,62|sequence.thirdToNinth.B1
III-0957|sequence.thirdToNinth.Q1||0,65|sequence.thirdToNinth.Q1
III-0958|sequence.thirdToNinth.M1||0,25|sequence.thirdToNinth.M1
III-0959|sequence.tenthOrLater.count||120|sequence.tenthOrLater.count
III-0960|sequence.tenthOrLater.rr||0,74|sequence.tenthOrLater.rr
III-0961|sequence.tenthOrLater.relativeRR||1,01|sequence.tenthOrLater.relativeRR
III-0962|sequence.tenthOrLater.B1||0,65|sequence.tenthOrLater.B1
III-0963|sequence.tenthOrLater.Q1||0,62|sequence.tenthOrLater.Q1
III-0964|sequence.tenthOrLater.M1||0,28|sequence.tenthOrLater.M1
III-0965|sequence.normalAfterSVEB.count||275|sequence.normalAfterSVEB.count
III-0966|sequence.normalAfterSVEB.rr||1,90|sequence.normalAfterSVEB.rr
III-0967|sequence.normalAfterSVEB.relativeRR||1,85|sequence.normalAfterSVEB.relativeRR
III-0968|sequence.normalAfterSVEB.B1||0,59|sequence.normalAfterSVEB.B1
III-0969|sequence.normalAfterSVEB.Q1||0,51|sequence.normalAfterSVEB.Q1
III-0970|sequence.normalAfterSVEB.M1||0,13|sequence.normalAfterSVEB.M1
III-0971|sequence.normalAfterNormal.count||122|sequence.normalAfterNormal.count
III-0972|sequence.normalAfterNormal.rr||1,40|sequence.normalAfterNormal.rr
III-0973|sequence.normalAfterNormal.relativeRR||1,24|sequence.normalAfterNormal.relativeRR
III-0974|sequence.normalAfterNormal.B1||0,59|sequence.normalAfterNormal.B1
III-0975|sequence.normalAfterNormal.Q1||0,54|sequence.normalAfterNormal.Q1
III-0976|sequence.normalAfterNormal.M1||0,26|sequence.normalAfterNormal.M1
III-0977|sequence.otherN.rr||0,79|sequence.otherN.rr
III-0978|sequence.otherN.relativeRR||1,00|sequence.otherN.relativeRR
III-0979|sequence.otherN.B1||0,52|sequence.otherN.B1
III-0980|sequence.otherN.Q1||0,50|sequence.otherN.Q1
III-0981|sequence.otherN.M1||0,49|sequence.otherN.M1
## Calibration, recall and the simulator · 4.10
III-0982|calibration.ecg.beforeHz||115|calibration.ecg.beforeHz
III-0983|calibration.ecg.afterHz||8,19|calibration.ecg.afterHz
III-0984|calibration.poisson.referenceHz||8,14|calibration.poisson.referenceHz
III-0985|calibration.maxRank.g||3|calibration.maxRank.g
III-0986|calibration.chosen.relative||một nửa|calibration.chosen.relative
III-0987|recall.full.earlySegments||3|recall.full.earlySegments
III-0988|recall.last.original.full.lower||0,90|recall.last.original.full · lower
III-0989|recall.last.original.full.upper||0,94|recall.last.original.full · upper
III-0990|recall.last.original.ablated.lower||0,84|recall.last.original.ablated · lower
III-0991|recall.last.original.ablated.upper||0,90|recall.last.original.ablated · upper
III-0992|recall.last.ecg.full.lower||0,88|recall.last.ecg.full · lower
III-0993|recall.last.ecg.full.upper||0,93|recall.last.ecg.full · upper
III-0994|recall.last.ecg.ablated.lower||0,82|recall.last.ecg.ablated · lower
III-0995|recall.last.ecg.ablated.upper||0,88|recall.last.ecg.ablated · upper
III-0996|recall.ablated.exceptionSegments||1|recall.ablated.exceptionSegments
III-0997|recall.ablated.exceptionSeeds||1|recall.ablated.exceptionSeeds
III-0998|recall.full.accuracy.lower||0,79|recall.full.accuracy · lower
III-0999|recall.full.accuracy.upper||0,88|recall.full.accuracy · upper
III-1000|recall.ablated.accuracy.lower||0,49|recall.ablated.accuracy · lower
III-1001|recall.ablated.accuracy.upper||0,62|recall.ablated.accuracy · upper
III-1001.1|recall.ecg.full.seed2026.position1|new|0,000|recall.ecg.full.seed2026.position1
III-1001.2|recall.ecg.full.seed2026.position2|new|0,000|recall.ecg.full.seed2026.position2
III-1001.3|recall.ecg.full.seed2026.position3|new|0,000|recall.ecg.full.seed2026.position3
III-1001.4|recall.ecg.full.seed69.position1|new|0,000|recall.ecg.full.seed69.position1
III-1001.5|recall.ecg.full.seed69.position2|new|0,000|recall.ecg.full.seed69.position2
III-1001.6|recall.ecg.full.seed69.position3|new|0,000|recall.ecg.full.seed69.position3
III-1001.7|recall.ecg.full.seed420.position1|new|0,000|recall.ecg.full.seed420.position1
III-1001.8|recall.ecg.full.seed420.position2|new|0,000|recall.ecg.full.seed420.position2
III-1001.9|recall.ecg.full.seed420.position3|new|0,000|recall.ecg.full.seed420.position3
III-1001.10|recall.ecg.ablated.seed2026.position1|new|0,000|recall.ecg.ablated.seed2026.position1
III-1001.11|recall.ecg.ablated.seed2026.position2|new|0,000|recall.ecg.ablated.seed2026.position2
III-1001.12|recall.ecg.ablated.seed2026.position3|new|0,000|recall.ecg.ablated.seed2026.position3
III-1001.13|recall.ecg.ablated.seed69.position1|new|0,000|recall.ecg.ablated.seed69.position1
III-1001.14|recall.ecg.ablated.seed69.position2|new|0,000|recall.ecg.ablated.seed69.position2
III-1001.15|recall.ecg.ablated.seed69.position3|new|0,000|recall.ecg.ablated.seed69.position3
III-1001.16|recall.ecg.ablated.seed420.position1|new|0,000|recall.ecg.ablated.seed420.position1
III-1001.17|recall.ecg.ablated.seed420.position2|new|0,000|recall.ecg.ablated.seed420.position2
III-1001.18|recall.ecg.ablated.seed420.position3|new|0,000|recall.ecg.ablated.seed420.position3
III-1001.19|recall.ecg.difference.seed2026.position1|new|+0,000|recall.ecg.difference.seed2026.position1
III-1001.20|recall.ecg.difference.seed2026.position2|new|+0,000|recall.ecg.difference.seed2026.position2
III-1001.21|recall.ecg.difference.seed2026.position3|new|+0,000|recall.ecg.difference.seed2026.position3
III-1001.22|recall.ecg.difference.seed69.position1|new|+0,000|recall.ecg.difference.seed69.position1
III-1001.23|recall.ecg.difference.seed69.position2|new|+0,000|recall.ecg.difference.seed69.position2
III-1001.24|recall.ecg.difference.seed69.position3|new|+0,000|recall.ecg.difference.seed69.position3
III-1001.25|recall.ecg.difference.seed420.position1|new|+0,000|recall.ecg.difference.seed420.position1
III-1001.26|recall.ecg.difference.seed420.position2|new|+0,000|recall.ecg.difference.seed420.position2
III-1001.27|recall.ecg.difference.seed420.position3|new|+0,000|recall.ecg.difference.seed420.position3
III-1001.28|recall.ecg.full.earlySegments|new|0|recall.ecg.full.earlySegments
III-1001.29|recall.ecg.full.accuracy.lower|new|0,00|recall.ecg.full.accuracy · lower
III-1001.30|recall.ecg.full.accuracy.upper|new|0,00|recall.ecg.full.accuracy · upper
III-1001.31|recall.ecg.ablated.exceptionSegments|new|0|recall.ecg.ablated.exceptionSegments
III-1001.32|recall.ecg.ablated.exceptionSeeds|new|0|recall.ecg.ablated.exceptionSeeds
III-1001.33|recall.ecg.ablated.accuracy.lower|new|0,00|recall.ecg.ablated.accuracy · lower
III-1001.34|recall.ecg.ablated.accuracy.upper|new|0,00|recall.ecg.ablated.accuracy · upper
III-1001.35|recall.ecg.ablated.all.lower|new|0,00|recall.ecg.ablated.all · lower
III-1001.36|recall.ecg.ablated.all.upper|new|0,00|recall.ecg.ablated.all · upper
III-1002|sim.batch.ecg.diff||0|sim.batch.ecg.diff
III-1003|sim.batch.ecg.n||42.945|sim.batch.ecg.n
III-1004|sim.batch.maass.diff||0|sim.batch.maass.diff
III-1005|sim.batch.maass.n||5.726|sim.batch.maass.n
III-1006|sim.segment.maass.n||5.726|sim.segment.maass.n
III-1007|sim.segment.ecg.diff||15|sim.segment.ecg.diff
III-1008|sim.segment.ecg.n||2.863|sim.segment.ecg.n
III-1009|sim.segment.maass.diff||0|sim.segment.maass.diff
III-1010|calibration.chosen.g||2,143|calibration.chosen.g
III-1011|calibration.chosen.input||0,0056|calibration.chosen.input
III-1012|sim.maass.open64.exceedances||0|sim.maass.open64.exceedances
III-1013|sim.ecg.maxError||10^-6|sim.ecg.maxError
III-1014|sim.maass.maxVoltageError||2 × 10^-5|sim.maass.maxVoltageError
III-1015|sim.maass.maxResourceError||2 × 10^-4|sim.maass.maxResourceError
III-1016|sim.maass.recoveryFactor||0,9999|sim.maass.recoveryFactor
III-1017|sim.stepsPerBeat||18.200|sim.stepsPerBeat
III-1018|sim.threshold.millionPerBeat||2,5|sim.threshold.millionPerBeat
III-1019|sim.threshold.diffPerBeat.lower||1|sim.threshold.diffPerBeat · lower
III-1020|sim.threshold.diffPerBeat.upper||2|sim.threshold.diffPerBeat · upper
III-1021|sim.input.morph.diff||0|sim.input.morph.diff
III-1022|sim.input.morph.n||3.000|sim.input.morph.n
III-1023|sim.tail.silentSteps||700|sim.tail.silentSteps
## Configuration numbers LaTeX takes from the ranks · 4.2
III-1024|rank.P1.1||11|selection.P1.top1
III-1025|rank.P1.2||12|selection.P1.top2
III-1026|rank.P1.3||23|selection.P1.top3
III-1027|rank.P1.4||24|selection.P1.top4
III-1028|rank.M1.1||11|selection.M1.top1
III-1029|rank.M1.2||23|selection.M1.top2
III-1030|rank.M1.3||12|selection.M1.top3
III-1031|rank.M1.4||24|selection.M1.top4
## Values computed when building tables or writing results
III-1032|difference:drop201.A1.f1:ds2.A1.sveb.f1|rounded|-0,003|hieuDiemF: drop201.A1.f1 - ds2.A1.sveb.f1
III-1033|difference:drop201.A1.macro:ds2.A1.macro|rounded|-0,001|hieuDiemF: drop201.A1.macro - ds2.A1.macro
III-1034|difference:drop201.B1.f1:ds2.B1.sveb.f1|rounded|-0,002|hieuDiemF: drop201.B1.f1 - ds2.B1.sveb.f1
III-1035|difference:drop201.B1.macro:ds2.B1.macro|rounded|-0,001|hieuDiemF: drop201.B1.macro - ds2.B1.macro
III-1036|difference:drop201.B2.f1:ds2.B2.sveb.f1|rounded|-0,002|hieuDiemF: drop201.B2.f1 - ds2.B2.sveb.f1
III-1037|difference:drop201.B2.macro:ds2.B2.macro|rounded|-0,001|hieuDiemF: drop201.B2.macro - ds2.B2.macro
III-1038|difference:drop201.Q1.f1:ds2.Q1.sveb.f1|rounded|-0,003|hieuDiemF: drop201.Q1.f1 - ds2.Q1.sveb.f1
III-1039|difference:drop201.Q1.macro:ds2.Q1.macro|rounded|-0,002|hieuDiemF: drop201.Q1.macro - ds2.Q1.macro
III-1040|difference:drop201.Q2.f1:ds2.Q2.sveb.f1|rounded|-0,002|hieuDiemF: drop201.Q2.f1 - ds2.Q2.sveb.f1
III-1041|difference:drop201.Q2.macro:ds2.Q2.macro|rounded|-0,001|hieuDiemF: drop201.Q2.macro - ds2.Q2.macro
III-1042|difference:drop201.P1.f1:ds2.P1.sveb.f1|rounded|0,000|hieuDiemF: drop201.P1.f1 - ds2.P1.sveb.f1
III-1043|difference:drop201.P1.macro:ds2.P1.macro|rounded|0,000|hieuDiemF: drop201.P1.macro - ds2.P1.macro
III-1044|difference:drop201.P2.f1:ds2.P2.sveb.f1|rounded|-0,001|hieuDiemF: drop201.P2.f1 - ds2.P2.sveb.f1
III-1045|difference:drop201.P2.macro:ds2.P2.macro|rounded|-0,001|hieuDiemF: drop201.P2.macro - ds2.P2.macro
III-1046|difference:drop201.M1.f1:ds2.M1.sveb.f1|rounded|-0,007|hieuDiemF: drop201.M1.f1 - ds2.M1.sveb.f1
III-1047|difference:drop201.M1.macro:ds2.M1.macro|rounded|-0,004|hieuDiemF: drop201.M1.macro - ds2.M1.macro
III-1048|difference:drop201.M2.f1:ds2.M2.sveb.f1|rounded|+0,002|hieuDiemF: drop201.M2.f1 - ds2.M2.sveb.f1
III-1049|difference:drop201.M2.macro:ds2.M2.macro|rounded|+0,001|hieuDiemF: drop201.M2.macro - ds2.M2.macro
III-1050|difference:drop201.M1.f1:drop201.B1.f1|rounded|+0,059|hieuDiemF: drop201.M1.f1 - drop201.B1.f1
III-1051|difference:drop201.M1.f1:drop201.P1.f1|rounded|+0,061|hieuDiemF: drop201.M1.f1 - drop201.P1.f1
III-1052|difference:drop201.M1.f1:drop201.Q1.f1|rounded|+0,064|hieuDiemF: drop201.M1.f1 - drop201.Q1.f1
III-1053|difference:drop201.M1.f1:drop201.M2.f1|rounded|+0,065|hieuDiemF: drop201.M1.f1 - drop201.M2.f1
III-1054|difference:drop201.M1.f1:drop201.A1.f1|rounded|+0,049|hieuDiemF: drop201.M1.f1 - drop201.A1.f1
III-1055|minimum:rr.otherSVEB:A1,B1,P1,M1||0,95|soMinMaxRR (smallest)
III-1056|maximum:rr.otherSVEB:A1,B1,P1,M1||0,97|soMinMaxRR (largest)
"""


# ================================================================ reading the output
class Output:
    """The files of a FULL output folder, read once."""

    def __init__(self, folder):
        self.folder = os.path.abspath(folder)
        exportPath = lambda name: os.path.join(self.folder, "export", name)
        if not os.path.exists(exportPath("results.csv")):
            raise SystemExit(f"{self.folder}: no export/results.csv; give the output folder of the FULL run")
        self.beats = {}
        for setName in ("DS1", "DS2"):
            table = pandas.read_csv(exportPath(f"beats_{setName}.csv"), dtype = {"record": str})
            if not (table["row"].to_numpy() == numpy.arange(len(table))).all():
                raise SystemExit(f"beats_{setName}.csv: the rows are not 0 .. n - 1 in order")
            self.beats[setName] = table
        if os.path.getsize(exportPath("results.csv")) < 10:
            raise SystemExit(f"{self.folder}: export/results.csv is empty (no fit yet); give the output folder of the FULL run")
        self.results = pandas.read_csv(exportPath("results.csv"))
        self.results["seed"] = pandas.Series(
            [None if pandas.isna(seed) else int(seed) for seed in self.results["seed"]],
            index = self.results.index,
            dtype = object
        )
        self.picks = self.readJSON(exportPath("picks.json"))
        self.liquids = pandas.read_csv(exportPath("liquids.csv")) if os.path.exists(exportPath("liquids.csv")) else None
        self.calibration = self.readJSON(exportPath("maass_calibration.json"))
        self.memory = self.readJSON(exportPath("memory_test.json"))
        self.forgetting = self.readJSON(exportPath("forgetting_time.json"))
        self.checks = self.readJSON(exportPath("checks.json"))
        self.benchmark = self.readJSON(exportPath("benchmark.json"))
        self.predictionCache = {}

    @staticmethod
    def readJSON(path):
        if not os.path.exists(path):
            return {}
        with open(path, encoding = "utf-8") as file:
            return json.load(file)

    def fitPath(self, fitName, extension):
        return os.path.join(self.folder, "fits", f"{fitName}.{extension}")

    def lines(self, row, configuration, training, test):
        """The results.csv lines of one model and test set, one per seed."""
        results = self.results
        chosen = results[
            (results["row"] == row) & (results["config"] == configuration) & (results["train"] == training)
            & (results["test"] == test)
        ]
        if not len(chosen):
            raise LookupError(f"results.csv has no {row} configuration {configuration} trained on {training}, tested on {test}")
        return chosen

    def predictions(self, fitName):
        """A fit's saved predictions: (eval_index, y_true, y_pred, scores)."""
        if fitName not in self.predictionCache:
            path = self.fitPath(fitName, "npz")
            if not os.path.exists(path):
                raise FileNotFoundError(f"fits/{fitName}.npz is missing (the per-beat predictions)")
            content = numpy.load(path)
            self.predictionCache[fitName] = (
                content["eval_index"].astype(numpy.int64),
                content["y_true"].astype(numpy.int64),
                content["y_pred"].astype(numpy.int64),
                content["scores"].astype(numpy.float64)
            )
        return self.predictionCache[fitName]

    def checkNamed(self, name):
        """A check of 3.9 from checks.json: of all the sessions that ran it, the latest."""
        found = [
            result[name] for key, result in self.checks.items()
            if key.startswith("check_") and isinstance(result, dict) and isinstance(result.get(name), dict)
        ]
        if not found:
            raise LookupError(f"checks.json has no check '{name}'")
        return sorted(found, key = lambda result: str(result.get("session", "")))[-1]

    def benchmarkChecks(self):
        found = [
            result for key, result in self.benchmark.items()
            if key.startswith("benchmark_") and isinstance(result, dict) and "checks" in result
        ]
        if not found:
            raise LookupError("benchmark.json has no benchmark (it comes from the BENCHMARK run)")
        return found[-1]["checks"]

    def settings(self):
        """The run's settings, from checks/env_*.json (the latest)."""
        if hasattr(self, "settingsCache"):
            return self.settingsCache
        self.settingsCache = self.readSettings()
        return self.settingsCache

    def readSettings(self):
        paths = sorted(glob.glob(os.path.join(self.folder, "checks", "env_*.json")))
        environments = [self.readJSON(path) for path in paths]
        environments = [environment for environment in environments if environment.get("settings")]
        if not environments:
            return {}
        return sorted(environments, key = lambda environment: str(environment.get("session", "")))[-1]["settings"]


def loadConstants(folder, codePath):
    """config/config.py of the code (only Python's re is imported by it), found from --code or near the output."""
    candidates = [os.path.expanduser(codePath)] if codePath else []
    parent = os.path.abspath(folder)
    for _ in range(4):
        candidates.append(parent)
        parent = os.path.dirname(parent)
    for candidate in candidates:
        paths = [os.path.join(candidate, "lsm_ecg", "config", "config.py"), os.path.join(candidate, "src", "lsm_ecg", "config", "config.py")]
        path = next((path for path in paths if os.path.exists(path)), None)
        if path:
            specification = importlib.util.spec_from_file_location("lsm_ecg_config_for_thesis_numbers", path)
            module = importlib.util.module_from_spec(specification)
            specification.loader.exec_module(module)
            return module, path
    return None, None


# ================================================================ small helpers
def f1FromCounts(truePositives, falsePositives, falseNegatives):
    """2 TP / (2 TP + FP + FN), 0 when there is nothing to score (the code's convention)."""
    truePositives, falsePositives, falseNegatives = (
        numpy.asarray(value, numpy.float64) for value in (truePositives, falsePositives, falseNegatives)
    )
    denominator = 2 * truePositives + falsePositives + falseNegatives
    return numpy.divide(
        2 * truePositives,
        denominator,
        out = numpy.zeros(numpy.broadcast(truePositives, denominator).shape),
        where = denominator > 0
    )


def medianOf(values):
    """The median, or None for no values."""
    values = numpy.asarray(values, float)
    return float(numpy.median(values)) if values.size else None


def quantileWithInfinity(values, percent):
    """numpy.percentile (linear) where values may be +inf (a run that never merged): inf when the quantile needs it."""
    values = numpy.asarray(values, float)
    result = float(numpy.percentile(numpy.where(numpy.isfinite(values), values, 1e300), percent))
    return math.inf if result > 1e299 else result


def seedSortKey(seed, seedOrder):
    """No seed (A1) first, then the run's seed order (2026, 69, 420), then any other seed."""
    if seed is None:
        return (-1, 0)
    return (seedOrder.index(seed), 0) if seed in seedOrder else (len(seedOrder), seed)


def recordSortKey(record):
    return (0, int(record)) if str(record).isdigit() else (1, str(record))


def splitSortKey(split):
    match = re.fullmatch(r"cv-r(\d+)f(\d+)", split)
    return (int(match.group(1)), int(match.group(2))) if match else (10 ** 9, 0)


def percentileRanks(scores, referenceMask):
    """Each beat's score as the share of reference scores below it, ties counting half (Exporter.scorePercentile)."""
    reference = numpy.sort(scores[referenceMask])
    return (numpy.searchsorted(reference, scores, "left") + numpy.searchsorted(reference, scores, "right")) / (
        2.0 * len(reference)
    )


def wilcoxonPValue(first, second):
    """Two-sided Wilcoxon signed-rank test of paired values: zero differences dropped (Wilcoxon's rule); the exact
    distribution when no two |differences| are tied, the normal approximation (no continuity correction) otherwise.
    p = 1 when every difference is 0."""
    differences = numpy.asarray(first, float) - numpy.asarray(second, float)
    differences = differences[differences != 0]
    if not len(differences):
        return 1.0
    absolute = numpy.round(numpy.abs(differences), 12)
    method = "exact" if len(numpy.unique(absolute)) == len(absolute) else "approx"
    return float(scipy.stats.wilcoxon(differences, method = method).pvalue)


class Value:
    """One computed number: its full-precision value, a note, and for differences the two operands."""

    def __init__(self, raw, note = "", operands = None):
        self.raw, self.note, self.operands = raw, note, operands


# ================================================================ the models and their predictions
class Model:
    """One row at one configuration and training set: its seeds' fits and, on demand, their predictions on DS2."""

    def __init__(self, output, row, configuration, training, expectedSeeds):
        """expectedSeeds: the seeds the run fits this row with ([None] for A1); a model missing one is refused."""
        self.output, self.row, self.configuration, self.training = output, row, int(configuration), training
        results = output.results
        chosen = results[
            (results["row"] == row) & (results["config"] == self.configuration) & (results["train"] == training)
        ]
        if not len(chosen):
            raise LookupError(f"results.csv has no fit of {row} at configuration {configuration} trained on {training}")
        fitOfSeed = {}
        for seed, fitName in zip(chosen["seed"], chosen["fit"]):
            fitOfSeed[seed] = fitName
        if set(fitOfSeed) != set(expectedSeeds):
            raise ValueError(
                f"{row} c{self.configuration} {training}: fits for seeds {sorted(fitOfSeed, key = str)}, "
                f"the run has {sorted(expectedSeeds, key = str)}"
            )
        seedOrder = list(output.settings().get("LIQUID_RANDOM_SEEDS") or [])
        self.seeds = sorted(fitOfSeed, key = lambda seed: seedSortKey(seed, seedOrder))
        self.fitNames = [fitOfSeed[seed] for seed in self.seeds]
        self.label = f"{row} c{self.configuration} {training}"

    def onDS2(self):
        """Per seed: predicted class and SVEB score of every DS2 beat (row order of beats_DS2.csv)."""
        beatCount = len(self.output.beats["DS2"])
        predictedClasses, svebScores = [], []
        for fitName in self.fitNames:
            evaluationRows, trueClasses, predictions, scores = self.output.predictions(fitName)
            if len(evaluationRows) != beatCount or len(numpy.unique(evaluationRows)) != beatCount:
                raise ValueError(f"fits/{fitName}.npz does not score every DS2 beat")
            if not (trueClasses == self.output.beats["DS2"]["label"].to_numpy()[evaluationRows]).all():
                raise ValueError(f"fits/{fitName}.npz: its labels differ from beats_DS2.csv")
            predicted, score = numpy.empty(beatCount, numpy.int64), numpy.empty(beatCount)
            predicted[evaluationRows], score[evaluationRows] = predictions, scores[:, 1]
            predictedClasses.append(predicted)
            svebScores.append(score)
        return numpy.array(predictedClasses), numpy.array(svebScores)

    def linesOn(self, test):
        """The results.csv lines on a test set, one per seed of the model, in its seed order."""
        lines = self.output.lines(self.row, self.configuration, self.training, test)
        if sorted(lines["seed"], key = str) != sorted(self.seeds, key = str):
            raise ValueError(f"{self.label} on {test}: lines for seeds {list(lines['seed'])}, the model has {self.seeds}")
        order = [self.seeds.index(seed) for seed in lines["seed"]]
        return lines.iloc[numpy.argsort(order, kind = "stable")]

    def measure(self, test, column):
        """A results.csv measure on a test set, averaged over the seeds."""
        return float(self.linesOn(test)[column].mean())

    def confusionMatrices(self, test):
        lines = self.linesOn(test)
        return numpy.array([json.loads(text) for text in lines["confusion_matrix"]], numpy.float64)


class ScoredSet:
    """A set of DS2 beats scored by every model of a comparison, with its records for the bootstrap."""

    def __init__(self, name, test, beatMask, records, samples):
        self.name, self.test, self.beatMask = name, test, numpy.asarray(beatMask, bool)
        self.records = sorted(records, key = recordSortKey)
        generator = numpy.random.default_rng(BOOTSTRAP_SEED)
        draws = generator.integers(0, len(self.records), (samples, len(self.records)))
        self.multiplicity = numpy.zeros((samples, len(self.records)))
        for i in range(len(self.records)):
            self.multiplicity[:, i] = (draws == i).sum(1)


class Analysis:
    """Every Part III value, computed from the output."""

    def __init__(self, output, constants, inputFolder, pick, samples):
        self.output, self.constants, self.inputFolder, self.samples = output, constants, inputFolder, samples
        self.pickKey = "pick_a_friedman" if pick == "a" else "pick_b_sveb"
        self.values, self.problems, self.rankings = {}, [], {}
        self.modelCache, self.countsCache, self.percentileCache, self.setCache = {}, {}, {}, {}
        beatsDS2 = output.beats["DS2"]
        self.recordDS2 = beatsDS2["record"].to_numpy()
        self.labelDS2 = beatsDS2["label"].to_numpy()
        self.rSampleDS2 = beatsDS2["r_sample"].to_numpy()
        self.samplingRate = self.samplingRateOfData()

    # ------------------------------------------------------------ bookkeeping
    def put(self, key, raw, note = "", operands = None):
        self.values[key] = Value(raw, note, operands)

    def attempt(self, sectionName, function):
        try:
            function()
        except Exception as error:     # noqa: BLE001 (one missing file must not stop the rest)
            self.problems.append(f"{sectionName}: {type(error).__name__}: {error}")

    def constant(self, name):
        if self.constants is None:
            raise LookupError(f"needs the code's constant {name}: give --code (the repository's src folder)")
        return getattr(self.constants, name)

    def samplingRateOfData(self):
        """360 Hz, from the beat tables: consecutive beats' sample difference / RR (both from the annotations)."""
        rates = []
        for setName in ("DS1", "DS2"):
            beats = self.output.beats[setName].sort_values(["record", "r_sample"])
            sameRecord = beats["record"].to_numpy()[1:] == beats["record"].to_numpy()[:-1]
            differences = numpy.diff(beats["r_sample"].to_numpy())[sameRecord]
            intervals = beats["rr_before_s"].to_numpy()[1:][sameRecord]
            rates += list(numpy.round(differences / intervals))
        values, counts = numpy.unique(rates, return_counts = True)
        return int(values[numpy.argmax(counts)])

    # ------------------------------------------------------------ picks and models
    def pickOf(self, row):
        parent = PARENT_OF_ROW.get(row, row)
        if parent not in self.output.picks:
            raise LookupError(f"picks.json has no {parent}")
        return int(self.output.picks[parent][self.pickKey])

    def model(self, row, training = "DS1"):
        key = (row, training)
        if key not in self.modelCache:
            self.modelCache[key] = Model(self.output, row, self.pickOf(row), training, self.expectedSeeds(row))
        return self.modelCache[key]

    # ------------------------------------------------------------ what the run's plan runs (3.7, 3.8)
    def expectedSeeds(self, row):
        """The seeds every fit of the row has: none for A1, the run's liquid seeds otherwise."""
        if row == "A1":
            return [None]
        seeds = self.output.settings().get("LIQUID_RANDOM_SEEDS") or self.constant("LIQUID_SEEDS")
        return [int(seed) for seed in seeds]

    def requireSeeds(self, seeds, row, what):
        """A per-seed result must cover the run's seeds, each once: a mean or a range over fewer would quietly leave
        one out."""
        found = [None if seed is None else int(float(seed)) for seed in seeds]
        expected = self.expectedSeeds(row)
        if sorted(found, key = str) != sorted(expected, key = str):
            raise ValueError(f"{what}: seeds {found}, the run has {expected}")

    def expectedSplits(self):
        """The cross-validation runs of the plan: cv-r<repeat>f<fold>, 3 repeats of CROSS_VALIDATION_FOLDS folds."""
        repeats, folds = len(self.constant("CROSS_VALIDATION_SEEDS")), int(self.constant("CROSS_VALIDATION_FOLDS"))
        return [f"cv-r{repeat}f{fold}" for repeat in range(1, repeats + 1) for fold in range(1, folds + 1)]

    def expectedConfigurations(self, row):
        """The configurations a self-picking row runs on the cross-validation runs: P1 and M1 the streaming ones, the
        others all 24."""
        if row in ("P1", "M1"):
            configurations = self.output.settings().get("STREAM_CONFIGURATIONS") or self.constant("STREAM_CONFIGURATIONS")
        else:
            configurations = self.constant("CONFIGURATIONS")
        return sorted(int(configuration) for configuration in configurations)

    def warmModel(self, row):
        return self.model(row, f"DS1-from{WARM_SECONDS}s" if row in STREAMING_ROWS else "DS1")

    def scoredSet(self, name):
        if name not in self.setCache:
            if name == "DS2":
                mask, test = numpy.ones(len(self.recordDS2), bool), "DS2"
            elif name == "DS2-no202":
                mask, test = self.recordDS2 != RECORD_202, "DS2-no202"
            elif name == "DS2-warm":
                mask, test = self.rSampleDS2 >= WARM_SECONDS * self.samplingRate, f"DS2-from{WARM_SECONDS}s"
            else:
                raise ValueError(name)
            self.setCache[name] = ScoredSet(name, test, mask, set(self.recordDS2[mask].tolist()), self.samples)
        return self.setCache[name]

    def recordCounts(self, model, scoredSet):
        """seeds x records x (TP, FP, FN) of SVEB on the scored set."""
        key = (model.label, scoredSet.name)
        if key not in self.countsCache:
            predictedClasses, _ = model.onDS2()
            isSVEB, mask = self.labelDS2 == 1, scoredSet.beatMask
            counts = numpy.zeros((len(model.seeds), len(scoredSet.records), 3))
            for j, record in enumerate(scoredSet.records):
                inRecord = mask & (self.recordDS2 == record)
                for i in range(len(model.seeds)):
                    calledSVEB = predictedClasses[i] == 1
                    counts[i, j] = (
                        (inRecord & calledSVEB & isSVEB).sum(),
                        (inRecord & calledSVEB & ~isSVEB).sum(),
                        (inRecord & ~calledSVEB & isSVEB).sum()
                    )
            self.countsCache[key] = counts
        return self.countsCache[key]

    def svebF1(self, model, scoredSet):
        """SVEB F1 on the whole scored set, per seed then averaged."""
        totals = self.recordCounts(model, scoredSet).sum(1)
        return float(f1FromCounts(totals[:, 0], totals[:, 1], totals[:, 2]).mean())

    def bootstrapF1(self, model, scoredSet):
        """The seed-mean SVEB F1 of every bootstrap sample of records."""
        counts = self.recordCounts(model, scoredSet)                                      # seeds x records x 3
        sums = numpy.einsum("br,srk->sbk", scoredSet.multiplicity, counts)               # seeds x samples x 3
        return f1FromCounts(sums[..., 0], sums[..., 1], sums[..., 2]).mean(0)

    def leaveOneOutF1(self, model, scoredSet):
        """The seed-mean SVEB F1 without each record in turn (records x 1)."""
        counts = self.recordCounts(model, scoredSet)
        withoutRecord = counts.sum(1, keepdims = True) - counts                           # seeds x records x 3
        return f1FromCounts(withoutRecord[..., 0], withoutRecord[..., 1], withoutRecord[..., 2]).mean(0)

    def compare(self, prefix, first, second, scoredSet, components = ("delta", "ci", "positive", "leaveOneOut")):
        """first - second in SVEB F1 on a scored set: the difference, the bootstrap's 95% interval and share above 0,
        and the smallest difference with one record left out (and that record)."""
        firstValue, secondValue = first.measure(scoredSet.test, "f1_SVEB"), second.measure(scoredSet.test, "f1_SVEB")
        if "delta" in components:
            self.put(f"{prefix}.delta", firstValue - secondValue, operands = (firstValue, secondValue))
        if "ci" in components or "positive" in components:
            self.putBootstrap(
                prefix,
                self.bootstrapF1(first, scoredSet) - self.bootstrapF1(second, scoredSet),
                scoredSet,
                components
            )
            for model, value in ((first, firstValue), (second, secondValue)):
                fromPredictions = self.svebF1(model, scoredSet)
                if abs(fromPredictions - value) > 1e-9:
                    self.problems.append(
                        f"{prefix}: {model.label} SVEB F1 on {scoredSet.name} is {value:.6f} in results.csv but "
                        f"{fromPredictions:.6f} from fits/*.npz"
                    )
        if "leaveOneOut" in components:
            differences = self.leaveOneOutF1(first, scoredSet) - self.leaveOneOutF1(second, scoredSet)
            smallest = int(numpy.argmin(differences))
            self.put(f"{prefix}.leaveOneOut.value", float(differences[smallest]), f"without record {scoredSet.records[smallest]}")
            self.put(f"{prefix}.leaveOneOut.record", scoredSet.records[smallest])
        return firstValue - secondValue

    def putBootstrap(self, prefix, differences, scoredSet, components = ("ci", "positive")):
        note = f"{len(differences):,} record-level resamples of the {len(scoredSet.records)} records ({scoredSet.name})"
        if "ci" in components:
            lower, upper = numpy.percentile(differences, [2.5, 97.5])
            self.put(f"{prefix}.ci.lower", float(lower), note)
            self.put(f"{prefix}.ci.upper", float(upper), note)
        if "positive" in components:
            self.put(f"{prefix}.positive", 100.0 * float((differences > 0).mean()), note + "; share with difference > 0")

    def percentiles(self, row):
        """Each DS2 beat's SVEB score percentile (reference: N and VEB of the records other than 232), averaged over
        the seeds (4.1.2)."""
        if row not in self.percentileCache:
            _, svebScores = self.model(row).onDS2()
            referenceMask = (self.labelDS2 != 1) & (self.recordDS2 != RECORD_232)
            self.percentileCache[row] = numpy.mean([percentileRanks(scores, referenceMask) for scores in svebScores], 0)
        return self.percentileCache[row]

    def componentAUC(self, model, positiveMask, negativeMask):
        """AUC of SVEB scores, positives against negatives, ties counting half; per seed, then averaged."""
        _, svebScores = model.onDS2()
        labels = numpy.r_[numpy.ones(positiveMask.sum()), numpy.zeros(negativeMask.sum())]
        return float(
            numpy.mean(
                [
                    sklearn.metrics.roc_auc_score(labels, numpy.r_[scores[positiveMask], scores[negativeMask]])
                    for scores in svebScores
                ]
            )
        )

    # ------------------------------------------------------------ cross-validation on DS1
    def cvScores(self, row):
        """Per CV run (rows, in order) and configuration (columns): the seed means of macro F1 and the class F1s.
        Every (run, configuration, seed) of the plan must be there exactly once: a missing run, configuration or seed
        would change the ranking and the picks without notice (the run's own pick waits for all of them)."""
        results = self.output.results
        lines = results[(results["row"] == row) & (results["test"] == "val") & results["train"].str.startswith("cv-")]
        if not len(lines):
            raise LookupError(f"results.csv has no cross-validation lines of {row}")
        splits, configurations, seeds = self.expectedSplits(), self.expectedConfigurations(row), self.expectedSeeds(row)
        present = {}
        for split, configuration, seed in zip(lines["train"], lines["config"], lines["seed"]):
            key = (split, int(configuration), seed)
            present[key] = present.get(key, 0) + 1
        expected = {(split, configuration, seed) for split in splits for configuration in configurations for seed in seeds}
        missing = sorted(expected - set(present), key = str)
        unplanned = sorted(set(present) - expected, key = str)
        repeated = sorted((key for key, count in present.items() if count > 1), key = str)
        if missing or unplanned or repeated:
            describe = lambda keys: ", ".join(f"{split} c{configuration} s{seed}" for split, configuration, seed in keys[:3])
            raise ValueError(
                f"{row}: cross-validation incomplete or inconsistent ({len(splits)} runs x {len(configurations)} "
                f"configurations x {len(seeds)} seed(s) planned): {len(missing)} missing"
                + (f" (e.g. {describe(missing)})" if missing else "")
                + f", {len(unplanned)} not in the plan" + (f" (e.g. {describe(unplanned)})" if unplanned else "")
                + f", {len(repeated)} repeated" + (f" (e.g. {describe(repeated)})" if repeated else "")
            )
        means = lines.groupby(["train", "config"])[["macro_f1", "f1_N", "f1_SVEB", "f1_VEB"]].mean()
        tables = {
            column: means[column].unstack("config").reindex(index = splits, columns = configurations)
            for column in means.columns
        }
        for column, table in tables.items():
            if table.isna().any().any():
                raise ValueError(f"{row}: some (run, configuration) has no {column}")
        return splits, configurations, tables

    def ranking(self, row):
        """The configurations of a row by mean macro-F1 rank over the CV runs (plan.pickFromTable's order: mean rank,
        then the higher mean macro F1, then the lower number), with their mean rank and mean scores."""
        splits, configurations, tables = self.cvScores(row)
        macro = tables["macro_f1"].to_numpy()
        ranks = numpy.vstack([scipy.stats.rankdata(-runScores, method = "average") for runScores in macro])
        meanRanks = ranks.mean(0)
        rounded = lambda value: round(float(value), 10)
        meanMacro = macro.mean(0)
        order = sorted(
            range(len(configurations)),
            key = lambda i: (rounded(meanRanks[i]), -rounded(meanMacro[i]), configurations[i])
        )
        entries = [
            {
                "config": int(configurations[i]),
                "meanrank": float(meanRanks[i]),
                "macro": float(meanMacro[i]),
                "sveb": float(tables["f1_SVEB"].to_numpy()[:, i].mean()),
                "veb": float(tables["f1_VEB"].to_numpy()[:, i].mean()),
                "n": float(tables["f1_N"].to_numpy()[:, i].mean())
            } for i in order
        ]
        return entries, macro, ranks, configurations, splits

    def validationRatio(self):
        """Mean over the CV runs of n_validation / n_training (beats), from the fits' JSON files (3.8, 4.1.3)."""
        results = self.output.results
        lines = results[(results["test"] == "val") & results["train"].str.startswith("cv-")]
        ratios, counts = [], {}
        splits = self.expectedSplits()
        absent = [split for split in splits if not (lines["train"] == split).any()]
        if absent:
            raise ValueError(f"no fit of the cross-validation run(s) {', '.join(absent)} in results.csv")
        for split in splits:
            fitName = lines[lines["train"] == split]["fit"].iloc[0]
            fit = self.output.readJSON(self.output.fitPath(fitName, "json"))
            if not fit:
                raise FileNotFoundError(f"fits/{fitName}.json is missing")
            ratios.append(fit["n_eval"] / fit["n_train"])
            counts[split] = (fit["n_eval"], fit["n_train"])
        return float(numpy.mean(ratios)), counts

    def compareCV(self, firstRow, secondRow, measure, deltaKey = None, intervalKey = None, pKey = None):
        """firstRow - secondRow in cross-validation, each at its own pick, paired by run: the mean difference, the
        Nadeau-Bengio 95% interval and the two-sided p (4.1.3)."""
        column = {"macro": "macro_f1", "sveb": "f1_SVEB", "veb": "f1_VEB", "n": "f1_N"}[measure]
        firstSplits, _, firstTables = self.cvScores(firstRow)
        secondSplits, _, secondTables = self.cvScores(secondRow)
        if firstSplits != secondSplits:
            raise ValueError(f"{firstRow} and {secondRow} have different CV runs")
        differences = (
            firstTables[column][self.pickOf(firstRow)].to_numpy() - secondTables[column][self.pickOf(secondRow)].to_numpy()
        )
        runCount = len(differences)
        ratio, _ = self.validationRatio()
        mean = float(differences.mean())
        standardError = float(differences.std(ddof = 1)) * math.sqrt(1 / runCount + ratio)
        critical = float(scipy.stats.t.ppf(0.975, runCount - 1))
        note = (
            f"{firstRow} c{self.pickOf(firstRow)} - {secondRow} c{self.pickOf(secondRow)}, {runCount} runs; "
            f"SE = s_d x sqrt(1/{runCount} + {ratio:.4f}); t({runCount - 1}) = {critical:.3f}"
        )
        if deltaKey:
            self.put(deltaKey, mean, note)
        if intervalKey:
            self.put(f"{intervalKey}.lower", mean - critical * standardError, note)
            self.put(f"{intervalKey}.upper", mean + critical * standardError, note)
        if pKey:
            tValue = mean / standardError if standardError > 0 else float("nan")
            self.put(pKey, 2 * float(scipy.stats.t.sf(abs(tValue), runCount - 1)), note + f"; t = {tValue:.3f}")

    def frontEndOf(self, row):
        results = self.output.results
        lines = results[(results["row"] == row) & (results["config"] == self.pickOf(row))]
        if not len(lines):
            raise LookupError(f"results.csv has no line of {row} at configuration {self.pickOf(row)}")
        return str(lines["front_end"].iloc[0])

    def liquidLines(self, row):
        if self.output.liquids is None:
            raise FileNotFoundError("export/liquids.csv is missing")
        liquids = self.output.liquids
        lines = liquids[(liquids["row"] == row) & (liquids["front_end"] == self.frontEndOf(row))]
        if "split" in lines:
            lines = lines[lines["split"] == "final"]
        if not len(lines):
            raise LookupError(f"liquids.csv has no {row} at {self.frontEndOf(row)}")
        self.requireSeeds(lines["seed"], row, f"liquids.csv, {row} at {self.frontEndOf(row)}")
        return lines.sort_values("seed")

    # ============================================================ Chapter 3: data, splits, sizes
    def sectionData(self):
        beats = self.output.beats
        first, second = beats["DS1"], beats["DS2"]
        put = self.put
        put("ds1.records", int(first["record"].nunique()))
        put("ds2.records", int(second["record"].nunique()))
        put("dataset.records.included", int(first["record"].nunique() + second["record"].nunique()))
        put("drop202.records", int(second.loc[second["record"] != RECORD_202, "record"].nunique()))
        put("drop232.records", int(second.loc[second["record"] != RECORD_232, "record"].nunique()))
        symbols = pandas.concat([first["symbol"], second["symbol"]]).astype(str)
        put("dataset.escape.atrial", int((symbols == "e").sum()), "symbol e among the kept beats of DS1 and DS2")
        put("dataset.escape.junctional", int((symbols == "j").sum()), "symbol j among the kept beats of DS1 and DS2")
        put("dataset.escape.total", int(symbols.isin(["e", "j"]).sum()))
        counts = {setName: numpy.bincount(beats[setName]["label"], minlength = 3) for setName in ("DS1", "DS2")}
        put("ds1.n.count", int(counts["DS1"][0]))
        put("ds1.sveb.count", int(counts["DS1"][1]))
        put("ds1.veb.count", int(counts["DS1"][2]))
        put("ds2.n.count", int(counts["DS2"][0]))
        put("ds2.veb.count", int(counts["DS2"][2]))
        put("ds2.sveb.count", int(counts["DS2"][1]))
        put("ds1.beats", int(counts["DS1"].sum()))
        put("ds2.beats", int(counts["DS2"].sum()))
        put("ds2.nonSVEB.count", int(counts["DS2"][0] + counts["DS2"][2]))
        put("ds1.beats.approx", int(round(counts["DS1"].sum(), -4)), "rounded to ten thousands")
        put("ds1.sveb.percent", 100.0 * counts["DS1"][1] / counts["DS1"].sum())
        put("ds2.sveb.percent", 100.0 * counts["DS2"][1] / counts["DS2"].sum())
        put("ds1.n.percent", 100.0 * counts["DS1"][0] / counts["DS1"].sum())
        sveb232 = int(((second["record"] == RECORD_232) & (second["label"] == 1)).sum())
        put("ds2.232.sveb.share", 100.0 * sveb232 / counts["DS2"][1], f"{sveb232} of {counts['DS2'][1]}")
        ratio = counts["DS1"][0] / counts["DS1"][1]
        put("ds1.weight.sveb.relative", float(ratio), "N / SVEB on DS1: the SVEB/N weight ratio of fully balanced weights")
        svebOfRecord = second[second["label"] == 1].groupby("record").size()
        rich = sorted([record for record, count in svebOfRecord.items() if count >= MINIMUM_SVEB], key = recordSortKey)
        for i, record in enumerate(rich, 1):
            put(f"record.minimum20.ids#{i}", record)
        put("record.minimum20.count", len(rich), "DS2 records with at least 20 SVEB: " + ", ".join(rich))
        put("record.mostSVEB", str(svebOfRecord.idxmax()), f"{int(svebOfRecord.max())} SVEB")
        for record in rich:
            put(f"record.{record}.sveb", int(svebOfRecord[record]))
        for i in range(len(rich) + 1, 25):
            put(f"record.minimum20.ids#{i}", None, f"the list has {len(rich)} records")
        power = self.constant("READOUT")["classWeightPower"]
        put("ds1.weight.sveb.relative.tempered", float(ratio ** power), f"(N / SVEB) ^ {power} (config.READOUT)")

    def sectionDataset(self):
        """III-0001 and III-0003: from the MIT-BIH folder the run read."""
        folder = self.inputFolder
        if not folder or not os.path.isdir(folder):
            raise FileNotFoundError(f"MIT-BIH folder not found ({folder}); give --input")
        headers = sorted(path for path in glob.glob(os.path.join(folder, "*.hea")) if os.path.basename(path)[:-4].isdigit())
        records = [os.path.basename(path)[:-4] for path in headers]
        note = f"{len(records)} .hea files in {folder}"
        recordsFile = os.path.join(folder, "RECORDS")
        if os.path.exists(recordsFile):
            with open(recordsFile, encoding = "utf-8") as file:
                listed = [line.strip() for line in file if line.strip()]
            note += f"; RECORDS lists {len(listed)}" + ("" if sorted(listed) == records else " (a different set)")
        self.put("dataset.records", len(records), note)
        firstLead, others = 0, []
        for path in headers:
            with open(path, encoding = "utf-8", errors = "replace") as file:
                lines = [line for line in file if line.strip() and not line.startswith("#")]
            fields = lines[1].split()
            lead = " ".join(fields[8:]) if len(fields) > 8 else ""
            if lead == "MLII":
                firstLead += 1
            else:
                others.append(f"{os.path.basename(path)[:-4]} ({lead})")
        self.put("dataset.mlii.first", firstLead, "first signal not MLII: " + ", ".join(others))

    def sectionFolds(self):
        results = self.output.results
        lines = results[(results["test"] == "val") & results["train"].str.startswith("cv-")]
        splits = self.expectedSplits()
        absent = [split for split in splits if not (lines["train"] == split).any()]
        if absent:
            raise ValueError(f"no fit of the cross-validation run(s) {', '.join(absent)} in results.csv")
        put = self.put
        put("cv.folds.total", len(splits), ", ".join(splits))
        put("cv.corrected.t.critical", float(scipy.stats.t.ppf(0.975, len(splits) - 1)), f"t quantile 0.975, {len(splits) - 1} df")
        ratio, beatCounts = self.validationRatio()
        put("cv.validationTraining.ratio", ratio, "mean over the runs of n_validation / n_training, in beats")
        validationBeats = [beatCounts[split][0] for split in splits]
        put("cv.validation.beats.min", int(min(validationBeats)))
        put("cv.validation.beats.max", int(max(validationBeats)))
        svebCounts = [int(lines[lines["train"] == split]["support_SVEB"].iloc[0]) for split in splits]
        put("cv.validation.sveb.min", min(svebCounts))
        put("cv.validation.sveb.max", max(svebCounts))
        recordsDS1 = self.output.beats["DS1"]["record"].to_numpy()
        allRecords = set(recordsDS1.tolist())
        validationRecords, trainingRecords = [], []
        for split in splits:
            fitName = lines[lines["train"] == split]["fit"].iloc[0]
            evaluationRows = self.output.predictions(fitName)[0]
            held = set(recordsDS1[evaluationRows].tolist())
            validationRecords.append(len(held))
            trainingRecords.append(len(allRecords - held))
        put("cv.validation.records.min", min(validationRecords))
        put("cv.validation.records.max", max(validationRecords))
        put("cv.training.records.min", min(trainingRecords))
        put("cv.training.records.max", max(trainingRecords))

    def sectionConstants(self):
        put, constant = self.put, self.constant
        rate = constant("SAMPLING_RATE")
        if rate != self.samplingRate:
            self.problems.append(f"constants: SAMPLING_RATE {rate} but the beat tables give {self.samplingRate}")
        subSteps = constant("SUB_STEPS")
        for frontEnd, calibration in self.output.calibration.items():
            if isinstance(calibration, dict) and calibration.get("n_sub") not in (None, subSteps):
                self.problems.append(f"constants: SUB_STEPS {subSteps} but {frontEnd}'s calibration ran with n_sub {calibration['n_sub']}")
        put("simulation.samplePeriod.ms", 1000.0 / rate, f"1000 / {rate}")
        put("simulation.maass.step.ms", 1000.0 / (rate * subSteps), f"1000 / ({rate} x {subSteps})")
        segment, half, span = constant("SEGMENT_LENGTH"), constant("HALF_SEGMENT"), constant("WINDOW_SPAN")
        put("ecg.segment.samples", segment, f"2 x {half} + 1")
        put("ecg.latency.steps", segment + constant("LATENCY_MAXIMUM_DELAY"), f"{segment} + {constant('LATENCY_MAXIMUM_DELAY')}")
        put("readout.steps", span, f"{constant('WINDOW_COUNT')} windows x {constant('WINDOW_STEPS')} steps")
        put("readout.segment.tail.steps", span - segment, f"{span} - {segment}")
        put("readout.segment.tail.ms", (span - segment) * 1000.0 / rate)
        put("readout.last.offset", span - half - 1, f"{span} - {half} - 1")
        put("readout.last.seconds", (span - half - 1) / rate)
        windows = constant("WINDOW_COUNT")
        paperNeurons = int(numpy.prod(constant("PAPER_LIQUID")["dimensions"]))
        maassNeurons = int(numpy.prod(constant("MAASS_LIQUID")["dimensions"]))
        if self.output.liquids is not None:
            for row, expected in (("B1", paperNeurons), ("M1", maassNeurons)):
                found = set(self.output.liquids.loc[self.output.liquids["row"] == row, "neurons"].tolist())
                if found and found != {expected}:
                    self.problems.append(f"constants: {row} has {found} neurons in liquids.csv, the code says {expected}")
        put("features.ecg", paperNeurons * windows, f"{paperNeurons} neurons x {windows} windows")
        put("features.maass", maassNeurons * windows, f"{maassNeurons} neurons x {windows} windows")
        channels = constant("MULTITHRESHOLD_LEVELS")
        put("features.encoder.multilevel", channels * windows, f"{channels} channels x {windows} windows")
        steps = constant("PER_BEAT_STEPS") * subSteps
        put("sim.stepsPerBeat", steps, f"{constant('PER_BEAT_STEPS')} steps x {subSteps} sub-steps")
        put("sim.threshold.millionPerBeat", maassNeurons * steps / 1e6, f"{maassNeurons} neurons x {steps} sub-steps / 10^6")
        depression = constant("MAASS_LIQUID")["depressionSeconds"]
        subStepSeconds = 1.0 / (rate * subSteps)
        factors = {synapseType: math.exp(-subStepSeconds / seconds) for synapseType, seconds in depression.items()}
        put(
            "sim.maass.recoveryFactor",
            factors["EE"],
            "exp(-h / D) at the E->E mean D = " + f"{depression['EE']} s; other types: "
            + ", ".join(f"{synapseType} {factor:.5f}" for synapseType, factor in factors.items() if synapseType != "EE")
        )

    # ============================================================ 4.2: choosing configurations
    def sectionSelection(self):
        """Each self-picking row on its own (one row still running must not hide the others), then the common pick."""
        pickNote = []
        for row in SELF_PICKING_ROWS:
            try:
                self.selectionOfRow(row, pickNote)
            except Exception as error:     # noqa: BLE001
                self.problems.append(f"4.2 configurations, {row}: {type(error).__name__}: {error}")
        picksOfRows = [(self.output.picks.get(row) or {}) for row in SELF_PICKING_ROWS]
        allPicks = {picks.get(key) for picks in picksOfRows for key in ("pick_a_friedman", "pick_b_sveb")}
        if None in allPicks:
            raise LookupError("picks.json does not have both picks of every row of " + ", ".join(SELF_PICKING_ROWS))
        self.put(
            "selection.common",
            str(allPicks.pop()) if len(allPicks) == 1 else "none",
            "both picks of A1, B1, P1, M1, Q1: " + "; ".join(pickNote)
        )

    def selectionOfRow(self, row, pickNote):
        put = self.put
        entries, macro, ranks, configurations, splits = self.ranking(row)
        for position, entry in enumerate(entries, 1):
            put(f"rank.{row}.{position}", entry["config"])
            for statistic in ("meanrank", "macro", "sveb", "veb", "n"):
                put(f"cv.{row}.#{position}.{statistic}", entry[statistic], f"configuration {entry['config']}")
                put(f"cv.{row}.{entry['config']}.{statistic}", entry[statistic])
            put(f"cv.{row}.{entry['config']}.order", position)
        pickA = entries[0]["config"]
        pickB = sorted(entries, key = lambda entry: (-round(entry["sveb"], 10), entry["config"]))[0]["config"]
        saved = self.output.picks.get(row, {})
        if saved and (saved.get("pick_a_friedman"), saved.get("pick_b_sveb")) != (pickA, pickB):
            self.problems.append(
                f"{row}: picks recomputed from results.csv ({pickA}, {pickB}) differ from picks.json "
                f"({saved.get('pick_a_friedman')}, {saved.get('pick_b_sveb')})"
            )
        pickNote.append(f"{row} (a) {pickA}, (b) {pickB}")
        self.rankings[row] = self.rankingTable(row, entries, pickA, pickB)
        runCount, configurationCount = macro.shape
        if configurationCount < 2 or runCount < 2:
            self.problems.append(f"{row}: {configurationCount} configuration(s) x {runCount} run(s), no Friedman test")
            return
        chiSquare = 12.0 * runCount / (configurationCount * (configurationCount + 1)) * float(
            ((ranks.mean(0) - (configurationCount + 1) / 2.0) ** 2).sum()
        )
        friedmanP = float(scipy.stats.chi2.sf(chiSquare, configurationCount - 1))
        denominator = runCount * (configurationCount - 1) - chiSquare
        imanF = (runCount - 1) * chiSquare / denominator if denominator > 0 else float("inf")
        note = f"{configurationCount} configurations x {runCount} runs, ranks within runs (ties: mean rank), no tie correction"
        put(f"cv.{row}.friedman.chi2", chiSquare, note)
        put(f"cv.{row}.friedman.p", friedmanP, note + f"; chi2 with {configurationCount - 1} df")
        put(f"cv.{row}.imanF", imanF, note + f"; F({configurationCount - 1}, {(configurationCount - 1) * (runCount - 1)})")
        best = configurations.index(pickA)
        if friedmanP >= ALPHA:
            put(f"cv.{row}.holm.equivalent", configurationCount, f"Friedman p >= {ALPHA}: no post-hoc test, none differs")
            for entry in self.rankings[row][1:]:
                entry["against"] = f"not different (Friedman p >= {ALPHA})"
        else:
            pValues = sorted(
                (wilcoxonPValue(macro[:, best], macro[:, i]), configurations[i])
                for i in range(configurationCount) if i != best
            )
            rejected = 0
            for i, (pValue, _) in enumerate(pValues):
                if pValue <= ALPHA / (len(pValues) - i):
                    rejected += 1
                else:
                    break
            kept = [pickA] + [configuration for _, configuration in pValues[rejected:]]
            put(
                f"cv.{row}.holm.equivalent",
                configurationCount - rejected,
                f"Wilcoxon signed-rank (paired by run) of {pickA} against each, Holm at {ALPHA}; not different: "
                + ", ".join(str(configuration) for configuration in sorted(kept))
            )
            worse = {configuration for _, configuration in pValues[:rejected]}
            pValueOf = {configuration: pValue for pValue, configuration in pValues}
            for entry in self.rankings[row][1:]:
                verdict = "significantly worse" if entry["config"] in worse else "not significantly worse"
                entry["against"] = f"{verdict} (p = {pValueOf[entry['config']]:.3g})"

    def rankingTable(self, row, entries, pickA, pickB):
        """The row's configurations in the run's order (mean rank, then the higher mean macro F1, then the lower
        number), each with its shared rank: configurations with the same mean rank tie and share the best rank."""
        lines = self.output.results
        lines = lines[(lines["row"] == row) & lines["train"].str.startswith("cv-")]
        settingOf = {int(config): f"{frontEnd}, {readout}" for config, frontEnd, readout in zip(lines["config"], lines["front_end"], lines["readout"])}
        meanRank = lambda entry: round(entry["meanrank"], 10)
        table = []
        for order, entry in enumerate(entries, 1):
            tied = [other for other in entries if meanRank(other) == meanRank(entry)]
            picks = [name for name, pick in (("(a)", pickA), ("(b)", pickB)) if pick == entry["config"]]
            table.append(dict(
                entry,
                order = order,
                rank = entries.index(tied[0]) + 1,
                tiedWith = [other["config"] for other in tied if other is not entry],
                setting = settingOf.get(entry["config"], ""),
                picks = " ".join(picks),
                against = "the first" if order == 1 else "no test"
            ))
        return table

    def sectionEncodings(self):
        """A1's mean CV macro F1 with latency and rate coding, at its pick's filter, normalisation and readout."""
        put = self.put
        results = self.output.results
        lines = results[(results["row"] == "A1") & results["train"].str.startswith("cv-")]
        frontEndOfConfig = dict(zip(lines["config"], lines["front_end"]))
        readoutOfConfig = dict(zip(lines["config"], lines["readout"]))
        pickA1 = self.pickOf("A1")
        filterName, normalisation, _ = frontEndOfConfig[pickA1].split("-")
        entries = {entry["config"]: entry for entry in self.ranking("A1")[0]}
        for encoding, key in (("latency", "cv.A1.latency.macro"), ("rate", "cv.A1.rate.macro")):
            matches = [
                configuration for configuration, frontEnd in frontEndOfConfig.items()
                if frontEnd == f"{filterName}-{normalisation}-{encoding}" and readoutOfConfig[configuration] == readoutOfConfig[pickA1]
            ]
            if len(matches) != 1:
                raise LookupError(f"A1: no single configuration {filterName}-{normalisation}-{encoding} {readoutOfConfig[pickA1]}")
            put(key, entries[matches[0]]["macro"], f"configuration {matches[0]}")

    # ============================================================ 4.3: DS2
    def sectionDS2(self):
        put = self.put
        columns = {
            "macro": "macro_f1",
            "sveb.f1": "f1_SVEB",
            "sveb.recall": "recall_SVEB",
            "sveb.ppv": "precision_SVEB",
            "sveb.auc": "auc_SVEB",
            "veb.f1": "f1_VEB",
            "veb.recall": "recall_VEB",
            "veb.ppv": "precision_VEB",
            "n.f1": "f1_N"
        }
        for row in ALL_ROWS:
            model = self.model(row)
            note = f"configuration {model.configuration}, mean of {len(model.seeds)} seed(s)"
            for suffix, column in columns.items():
                put(f"ds2.{row}.{suffix}", model.measure("DS2", column), note)
            matrices = self.model(row).confusionMatrices("DS2")
            perSeed = {
                "tp": matrices[:, 1, 1],
                "fp": matrices[:, 0, 1] + matrices[:, 2, 1],
                "fpN": matrices[:, 0, 1],
                "fpVEB": matrices[:, 2, 1]
            }
            for name, values in perSeed.items():
                put(f"counts.{row}.{name}", float(values.mean()), "per seed: " + ", ".join(str(int(value)) for value in values))

    def ds2Difference(self, key, firstRow, secondRow, column, test = "DS2", warm = False):
        modelOf = self.warmModel if warm else self.model
        first, second = modelOf(firstRow).measure(test, column), modelOf(secondRow).measure(test, column)
        self.put(key, first - second, f"{first:.4f} - {second:.4f}", operands = (first, second))

    # ============================================================ 4.4: does a liquid help, per beat
    def sectionPerBeatCV(self):
        for measure in ("macro", "sveb", "veb", "n"):
            self.compareCV("B1", "A1", measure, f"cv.B1-A1.{measure}.delta", f"cv.B1-A1.{measure}.ci", f"cv.B1-A1.{measure}.p")
        for first, second in (("Q1", "A1"), ("Q1", "B1")):
            prefix = f"cv.{first}-{second}"
            self.compareCV(first, second, "macro", f"{prefix}.macro")
            self.compareCV(first, second, "veb", f"{prefix}.veb")
            self.compareCV(first, second, "sveb", f"{prefix}.sveb", f"{prefix}.sveb.ci")

    PER_BEAT_PAIRS = (("B1", "A1"), ("Q1", "A1"), ("Q1", "B1"))

    def sectionPerBeatDS2(self):
        for first, second in self.PER_BEAT_PAIRS:
            prefix = f"ds2.{first}-{second}"
            self.ds2Difference(f"{prefix}.macro", first, second, "macro_f1")
            self.ds2Difference(f"{prefix}.veb", first, second, "f1_VEB")
            self.ds2Difference(f"{prefix}.auc", first, second, "auc_SVEB")
            self.ds2Difference(f"{prefix}.sveb", first, second, "f1_SVEB")

    def sectionPerBeatBootstrap(self):
        fullSet = self.scoredSet("DS2")
        for first, second in self.PER_BEAT_PAIRS:
            self.putBootstrap(
                f"ds2.{first}-{second}.sveb",
                self.bootstrapF1(self.model(first), fullSet) - self.bootstrapF1(self.model(second), fullSet),
                fullSet
            )

    # ============================================================ 4.5: streaming
    STREAMING_PAIRS = (("P1", "B1"), ("M1", "Q1"), ("P2", "B2"), ("M2", "Q2"), ("M1", "B1"), ("M1", "P1"), ("M1", "A1"))

    def sectionStreaming(self):
        model = self.model
        first, second = model("M1"), model("B1")
        if first.seeds != second.seeds:
            raise ValueError("M1 and B1 have different seeds")
        perSeedFirst = first.linesOn("DS2").set_index("seed")["f1_SVEB"]
        perSeedSecond = second.linesOn("DS2").set_index("seed")["f1_SVEB"]
        perSeed = numpy.array([perSeedFirst[seed] - perSeedSecond[seed] for seed in first.seeds])
        note = "per seed: " + ", ".join(f"{seed} {value:+.4f}" for seed, value in zip(first.seeds, perSeed))
        self.put("full.M1-B1.delta.seeds.lower", float(perSeed.min()), note)
        self.put("full.M1-B1.delta.seeds.upper", float(perSeed.max()), note)
        f1 = {row: model(row).measure("DS2", "f1_SVEB") for row in ("A1", "B1", "B2", "P1", "P2", "M1", "M2", "Q1", "Q2")}
        self.put("full.interaction", (f1["M1"] - f1["Q1"]) - (f1["P1"] - f1["B1"]), "(M1 - Q1) - (P1 - B1), seed means")
        for first, second in self.STREAMING_PAIRS:
            self.put(f"full.{first}-{second}.delta", f1[first] - f1[second], operands = (f1[first], f1[second]))

    def sectionStreamingBootstrap(self):
        fullSet = self.scoredSet("DS2")
        model = self.model
        for first, second in self.STREAMING_PAIRS:
            self.compare(f"full.{first}-{second}", model(first), model(second), fullSet)
        rows = {row: model(row) for row in ("M1", "Q1", "P1", "B1")}
        samples = {row: self.bootstrapF1(rows[row], fullSet) for row in rows}
        self.putBootstrap("full.interaction", (samples["M1"] - samples["Q1"]) - (samples["P1"] - samples["B1"]), fullSet)

    # ============================================================ 4.5: from 30 s on, and the refit
    def sectionWarmScores(self):
        warmTest = f"DS2-from{WARM_SECONDS}s"
        for row in ALL_ROWS:
            model = self.warmModel(row)
            self.put(f"warm.{row}", model.measure(warmTest, "f1_SVEB"), f"{model.training}, scored on beats from {WARM_SECONDS} s")

    def sectionWarmComparisons(self):
        warmSet = self.scoredSet("DS2-warm")
        for first, second in self.STREAMING_PAIRS:
            self.compare(f"warm.{first}-{second}", self.warmModel(first), self.warmModel(second), warmSet, ("delta",))
        for first, second in self.STREAMING_PAIRS:
            self.compare(f"warm.{first}-{second}", self.warmModel(first), self.warmModel(second), warmSet)

    def sectionRefit(self):
        """M1's two readouts on the same DS2 beats from 30 s: TP, record 232's runs and its AUC."""
        put = self.put
        warmTest, warmSet = f"DS2-from{WARM_SECONDS}s", self.scoredSet("DS2-warm")
        old, refit = self.model("M1"), self.warmModel("M1")
        if old.training == refit.training:
            raise LookupError("M1 has no drop-30 s refit")
        oldTP = old.confusionMatrices(warmTest)[:, 1, 1]
        refitTP = refit.confusionMatrices(warmTest)[:, 1, 1]
        put("warm.refit.extraTP", float(refitTP.mean() - oldTP.mean()), f"TP {oldTP.mean():.1f} -> {refitTP.mean():.1f} (seed means)")
        oldCounts, refitCounts = self.recordCounts(old, warmSet), self.recordCounts(refit, warmSet)
        index232 = warmSet.records.index(RECORD_232)
        put(
            "warm.refit.extraTP232",
            float(refitCounts[:, index232, 0].mean() - oldCounts[:, index232, 0].mean()),
            f"record 232: TP {oldCounts[:, index232, 0].mean():.1f} -> {refitCounts[:, index232, 0].mean():.1f}"
        )
        others = [i for i in range(len(warmSet.records)) if i != index232]
        for key, counts in (("warm.drop232.oldF1", oldCounts), ("warm.drop232.refitF1", refitCounts)):
            totals = counts[:, others].sum(1)
            put(key, float(f1FromCounts(*totals.T).mean()), f"beats from {WARM_SECONDS} s of the records other than 232")
        runGroups = self.output.beats["DS2"]["run_group"].astype(str).to_numpy()
        warmMask = warmSet.beatMask
        in232 = warmMask & (self.recordDS2 == RECORD_232)
        oldClasses, _ = old.onDS2()
        refitClasses, _ = refit.onDS2()
        for name, groupName in RUN_GROUP_OF_NAME.items():
            mask = in232 & (runGroups == groupName)
            put(f"warm.232.{name}.count", int(mask.sum()), f"record 232 from {WARM_SECONDS} s: {groupName}")
            for key, classes in (("oldPercent", oldClasses), ("refitPercent", refitClasses)):
                if mask.any():
                    shares = [(predicted[mask] == 1).mean() for predicted in classes]
                    put(f"warm.232.{name}.{key}", 100.0 * float(numpy.mean(shares)), "called SVEB, mean over seeds")
                else:
                    put(f"warm.232.{name}.{key}", None, "no such beat")
        positives = in232 & (self.labelDS2 == 1)
        negatives = warmMask & (self.labelDS2 != 1)
        note = f"SVEB of 232 from {WARM_SECONDS} s against the N and VEB beats of DS2 from {WARM_SECONDS} s"
        put("warm.232.oldAUC", self.componentAUC(old, positives, negatives), note)
        put("warm.232.refitAUC", self.componentAUC(refit, positives, negatives), note)

    def sectionRefitGain(self):
        """M1's first readout (trained on all of DS1) on DS2's beats from 30 s, all records with 232, and the refit's
        gain over it on those same beats: the refit's SVEB F1 minus the first readout's, with the record bootstrap."""
        warmTest, warmSet = f"DS2-from{WARM_SECONDS}s", self.scoredSet("DS2-warm")
        old, refit = self.model("M1"), self.warmModel("M1")
        if old.training == refit.training:
            raise LookupError("M1 has no drop-30 s refit")
        lines = old.linesOn(warmTest)
        self.put(
            "warm.M1.oldF1",
            old.measure(warmTest, "f1_SVEB"),
            f"{old.training}, scored on beats from {WARM_SECONDS} s of all {len(warmSet.records)} records; per seed "
            + ", ".join(f"{seed} {value:.3f}" for seed, value in zip(lines["seed"], lines["f1_SVEB"]))
        )
        self.compare("warm.refit-old", refit, old, warmSet)

    def sectionStartDS1(self):
        put = self.put
        beatsDS1 = self.output.beats["DS1"]
        early = beatsDS1["r_sample"].to_numpy() < WARM_SECONDS * self.samplingRate
        counts = numpy.bincount(beatsDS1["label"].to_numpy()[early], minlength = 3)
        put("start.ds1.count", int(counts.sum()), f"DS1 beats before {WARM_SECONDS} s of each record")
        for i, name in enumerate(("n", "sveb", "veb")):
            put(f"start.ds1.{name}", int(counts[i]))
            put(f"start.ds1.{name}.pct", 100.0 * counts[i] / counts.sum() if counts.sum() else None)

    def sectionPerBeatCutoffs(self):
        perBeat, cutoffs = [], sorted(
            int(re.fullmatch(r"DS2-from(\d+)s", test).group(1))
            for test in self.output.results["test"].unique() if re.fullmatch(r"DS2-from(\d+)s", str(test))
        )
        if not cutoffs:
            raise LookupError("results.csv has no test set DS2-from<k>s")
        for row in ("A1", "B1", "B2", "Q1", "Q2"):
            for cutoff in cutoffs:
                perBeat.append((row, cutoff, self.model(row).measure(f"DS2-from{cutoff}s", "f1_SVEB")))
        self.put(
            "warm.perBeat.approx",
            float(numpy.mean([value for _, _, value in perBeat])),
            f"mean of the per-beat rows' ordinary fits on DS2 from {', '.join(map(str, cutoffs))} s; range "
            f"{min(value for _, _, value in perBeat):.3f}-{max(value for _, _, value in perBeat):.3f}; "
            + "; ".join(f"{row} {cutoff} s {value:.3f}" for row, cutoff, value in perBeat)
        )

    def sectionStartPercentiles(self):
        put = self.put
        normalOthers = (self.labelDS2 == 0) & (self.recordDS2 != RECORD_232)
        startMask = normalOthers & (self.rSampleDS2 < START_SECONDS * self.samplingRate)
        warmNormal = normalOthers & (self.rSampleDS2 >= WARM_SECONDS * self.samplingRate)
        put("start.drop232.countN", int(startMask.sum()), f"N beats in the first {START_SECONDS} s, records other than 232")
        put("warm.drop232.countN", int(warmNormal.sum()), f"N beats from {WARM_SECONDS} s, records other than 232")
        percentile = self.percentiles("M1")
        put("start.drop232.percentile", medianOf(percentile[startMask]), "M1, median of the seed-mean percentiles")
        put("warm.drop232.percentile", medianOf(percentile[warmNormal]), "M1, median of the seed-mean percentiles")

    def sectionCrossValidationM1(self):
        self.compareCV("M1", "B1", "sveb", "cv.M1-B1.sveb.delta", "cv.M1-B1.sveb.ci", "cv.M1-B1.sveb.p")
        self.compareCV("M1", "B1", "macro", "cv.M1-B1.macro.delta", "cv.M1-B1.macro.ci", "cv.M1-B1.macro.p")

    # ============================================================ 4.6: controls without loops
    CONTROL_PAIRS = (("B1", "B2"), ("Q1", "Q2"), ("P1", "P2"), ("M1", "M2"))

    def sectionControls(self):
        fullSet = self.scoredSet("DS2")
        for first, second in self.CONTROL_PAIRS:
            prefix = f"ab.{first}-{second}"
            self.ds2Difference(f"{prefix}.sveb", first, second, "f1_SVEB")
            self.ds2Difference(f"{prefix}.macro", first, second, "macro_f1")
            self.ds2Difference(f"{prefix}.veb", first, second, "f1_VEB")
        for first, second in self.CONTROL_PAIRS:
            prefix = f"ab.{first}-{second}"
            self.putBootstrap(
                f"{prefix}.sveb",
                self.bootstrapF1(self.model(first), fullSet) - self.bootstrapF1(self.model(second), fullSet),
                fullSet
            )

    def sectionControlsWarm(self):
        warmSet, warmTest = self.scoredSet("DS2-warm"), f"DS2-from{WARM_SECONDS}s"
        for first, second in self.CONTROL_PAIRS:
            self.ds2Difference(f"ab.{first}-{second}.warm.sveb", first, second, "f1_SVEB", warmTest, warm = True)
        for first, second in self.CONTROL_PAIRS:
            prefix = f"ab.{first}-{second}"
            self.putBootstrap(
                f"{prefix}.warm.sveb",
                self.bootstrapF1(self.warmModel(first), warmSet) - self.bootstrapF1(self.warmModel(second), warmSet),
                warmSet
            )

    def sectionFiringStreaming(self):
        rates = {}
        for row in ("P1", "P2"):
            lines = self.liquidLines(row)
            rates[row] = float(lines["rate_hz"].mean())
            self.put(
                f"firing.{row}.ds1",
                rates[row],
                f"{self.frontEndOf(row)}, mean over seeds: "
                + ", ".join(f"{int(seed)} {rate:.3f}" for seed, rate in zip(lines["seed"], lines["rate_hz"]))
            )
        self.put("firing.P1-P2.ds1", rates["P1"] - rates["P2"], operands = (rates["P1"], rates["P2"]))
        lines = self.liquidLines("P1")
        if (lines["seed"] == 2026).any():
            self.put("firing.P1.seed2026", float(lines.loc[lines["seed"] == 2026, "rate_hz"].iloc[0]), self.frontEndOf("P1"))

    # ============================================================ 4.7: per record, without 202, without 201
    def sectionRecords(self):
        fullSet = self.scoredSet("DS2")
        put = self.put
        rich = [self.values[key].raw for key in self.values if key.startswith("record.minimum20.ids#") and self.values[key].raw is not None]
        rich = sorted(rich, key = recordSortKey)
        counts = {row: self.recordCounts(self.model(row), fullSet) for row in ("A1", "B1", "Q1", "M1")}
        gains = {}
        for record in rich:
            j = fullSet.records.index(record)
            for row in ("A1", "B1", "Q1", "M1"):
                truePositives, falsePositives = counts[row][:, j, 0], counts[row][:, j, 1]
                for name, values in (("TP", truePositives), ("FP", falsePositives)):
                    put(
                        f"record.{record}.{row}.TPFP.{name}",
                        float(values.mean()),
                        "per seed: " + ", ".join(str(int(value)) for value in values)
                    )
            for other in ("B1", "Q1"):
                gain = float(counts["M1"][:, j, 0].mean() - counts[other][:, j, 0].mean())
                put(f"record.{record}.M1-{other}.tp", gain, "difference of the seed means")
                if other == "B1":
                    gains[record] = gain
        largest = sorted(rich, key = lambda record: (-gains[record], recordSortKey(record)))
        for i, record in enumerate(largest, 1):
            put(f"record.M1-B1.tp.largestGains#{i}", record, f"{gains[record]:+.2f}")
        losses = sorted([record for record in rich if gains[record] < 0], key = lambda record: (gains[record], recordSortKey(record)))
        for i, record in enumerate(losses, 1):
            put(f"record.M1-B1.tp.lossRecords#{i}", record, f"{gains[record]:+.2f}")
        for i in range(len(losses) + 1, 25):
            put(f"record.M1-B1.tp.lossRecords#{i}", None, f"{len(losses)} record(s) with fewer TP for M1 than B1")
        put("record.M1-B1.tp.lossRecordCount", len(losses), ", ".join(losses))
        if "full.M1-B1.leaveOneOut.record" in self.values:
            put(
                "record.M1-B1.influential",
                self.values["full.M1-B1.leaveOneOut.record"].raw,
                "the record whose removal gives the smallest M1 - B1 DS2 SVEB F1"
            )

    def sectionDrop202(self):
        put = self.put
        fullSet, no202Set = self.scoredSet("DS2"), self.scoredSet("DS2-no202")
        for row in ALL_ROWS:
            put(f"drop202.{row}.f1", self.model(row).measure("DS2-no202", "f1_SVEB"))
            put(f"drop202.{row}.macro", self.model(row).measure("DS2-no202", "macro_f1"))
        for second in ("B1", "P1", "Q1", "M2", "A1"):
            self.compare(f"drop202.M1-{second}", self.model("M1"), self.model(second), no202Set, ("delta",))
        for row in ALL_ROWS:
            model = self.model(row)
            counts = self.recordCounts(model, fullSet)
            keep = [i for i, record in enumerate(fullSet.records) if record not in (RECORD_202, RECORD_232)]
            put(f"drop202232.{row}.f1", float(f1FromCounts(*counts[:, keep].sum(1).T).mean()), "DS2 without 202 and 232")
        for second in ("B1", "P1", "Q1", "M2", "A1"):
            self.compare(f"drop202.M1-{second}", self.model("M1"), self.model(second), no202Set)

    def sectionDrop201(self):
        put = self.put
        fullSet = self.scoredSet("DS2")
        for row in ALL_ROWS:
            model = self.model(row, "DS1-no201")
            put(f"drop201.{row}.f1", model.measure("DS2", "f1_SVEB"), "readout refit without record 201")
            put(f"drop201.{row}.macro", model.measure("DS2", "macro_f1"), "readout refit without record 201")
        for second in ("B1", "P1", "Q1", "M2", "A1"):
            self.compare(f"drop201.M1-{second}", self.model("M1", "DS1-no201"), self.model(second, "DS1-no201"), fullSet)

    # ============================================================ 4.8: forgetting time, RR, activity
    def sectionForgetting(self):
        put = self.put
        frontEnd = self.frontEndOf("M1")
        result = self.output.forgetting.get(frontEnd)
        if not result:
            raise LookupError(f"forgetting_time.json has no {frontEnd} (M1's pick)")
        self.requireSeeds(result["seeds"].keys(), "M1", f"forgetting_time.json, {frontEnd}")
        allTimes, perSeed = [], {}
        for seed, seedResult in result["seeds"].items():
            times = numpy.array([numpy.inf if value is None else value for value in seedResult["times_s"]], float)
            perSeed[seed] = times
            allTimes += list(times)
        allTimes = numpy.array(allTimes)
        merged = numpy.isfinite(allTimes)
        note = f"{frontEnd}; {int((~merged).sum())} run(s) not merged within the window" if (~merged).any() else frontEnd
        put("forget.median", quantileWithInfinity(allTimes, 50), note + "; all runs of all seeds")
        for seed, times in perSeed.items():
            put(f"forget.seed{seed}.median", quantileWithInfinity(times, 50), f"{len(times)} runs, {int((~numpy.isfinite(times)).sum())} not merged")
        percentiles90 = {seed: quantileWithInfinity(times, 90) for seed, times in perSeed.items()}
        put("forget.p90.range.lower", min(percentiles90.values()), ", ".join(f"{seed} {value:.2f}" for seed, value in percentiles90.items()))
        put("forget.p90.range.upper", max(percentiles90.values()), ", ".join(f"{seed} {value:.2f}" for seed, value in percentiles90.items()))
        put("forget.trials", int(merged.sum()), f"of {len(allTimes)} runs ({result.get('runs_per_seed')} per seed)")
        put("forget.max", float(allTimes.max()))
        shares = numpy.array([seedResult["share_differing_by_second"] for seedResult in result["seeds"].values()], float)
        put(
            "forget.sec1.mismatchPct",
            100.0 * float(shares[:, 0].mean()),
            "mean of the seeds: " + ", ".join(f"{100 * value:.3f}" for value in shares[:, 0])
        )
        for second, name in ((1, "sec2"), (2, "sec3")):
            note = "per seed: " + ", ".join(f"{100 * value:.3f}" for value in shares[:, second])
            put(f"forget.{name}.mismatchPct.lower", 100.0 * float(shares[:, second].min()), note)
            put(f"forget.{name}.mismatchPct.upper", 100.0 * float(shares[:, second].max()), note)

    def rrSamples(self):
        """Each DS2 beat's RR before it, in whole samples (RR is a whole number of samples)."""
        return numpy.round(self.output.beats["DS2"]["rr_before_s"].to_numpy(float) * self.samplingRate).astype(numpy.int64)

    def sectionRR(self):
        """Table 4.13 (RR groups, the records other than 232) and Table 4.14 (long pauses within a record)."""
        put = self.put
        beats = self.output.beats["DS2"]
        rr = self.rrSamples()
        rrSeconds = beats["rr_before_s"].to_numpy(float)
        relative = rrSeconds / beats["local_mean_rr_s"].to_numpy(float)
        normalOthers = (self.labelDS2 == 0) & (self.recordDS2 != RECORD_232)
        svebOthers = (self.labelDS2 == 1) & (self.recordDS2 != RECORD_232)
        groupMasks, covered = {}, 0
        for name, low, high in RR_GROUPS:
            mask = normalOthers & (rr >= round(low * self.samplingRate)) & (rr < round(high * self.samplingRate))
            groupMasks[name] = mask
            covered += int(mask.sum())
            put(f"rr.{name}.count", int(mask.sum()), f"N beats of the records other than 232, RR in [{low}, {high}) s, in whole samples")
        put("rr.drop232.coveredN", covered)
        put("rr.drop232.totalN", int(normalOthers.sum()))
        put("rr.otherSVEB.count", int(svebOthers.sum()))
        put("sequence.otherSVEB.rr", medianOf(rrSeconds[svebOthers]))
        put("sequence.otherSVEB.relativeRR", medianOf(relative[svebOthers]))
        long = (self.labelDS2 == 0) & (rr >= round(LONG_RR_SECONDS * self.samplingRate))
        typical = (
            (self.labelDS2 == 0) & (rr >= round(TYPICAL_RR_SECONDS[0] * self.samplingRate))
            & (rr < round(TYPICAL_RR_SECONDS[1] * self.samplingRate))
        )
        eligible, qualifiedLeftOut = [], []
        for record in sorted(set(self.recordDS2.tolist()), key = recordSortKey):
            inRecord = self.recordDS2 == record
            if (long & inRecord).sum() >= MINIMUM_BEATS_PER_GROUP and (typical & inRecord).sum() >= MINIMUM_BEATS_PER_GROUP:
                (qualifiedLeftOut if record == RECORD_232 else eligible).append(record)
        note = (
            f"records other than 232 with >= {MINIMUM_BEATS_PER_GROUP} N beats after RR >= {LONG_RR_SECONDS} s and >= "
            f"{MINIMUM_BEATS_PER_GROUP} after RR in [{TYPICAL_RR_SECONDS[0]}, {TYPICAL_RR_SECONDS[1]}) s, in whole samples"
        )
        note += "; 232 would qualify" if qualifiedLeftOut else "; 232 would not qualify"
        for i, record in enumerate(eligible, 1):
            put(f"rr.eligible.ids#{i}", record, note if i == 1 else "")
        for i in range(len(eligible) + 1, 25):
            put(f"rr.eligible.ids#{i}", None, f"the list has {len(eligible)} records")
        put("rr.eligible.count", len(eligible), note)
        for record in eligible:
            inRecord = self.recordDS2 == record
            put(f"rr.record.{record}.longCount", int((long & inRecord).sum()))
            put(f"rr.record.{record}.typicalCount", int((typical & inRecord).sum()))
        models = ("A1", "B1", "P1", "Q1", "M1")
        percentile = {row: self.percentiles(row) for row in models}
        for name, mask in groupMasks.items():
            for row in models:
                put(f"rr.{name}.{row}", medianOf(percentile[row][mask]), "median of the seed-mean percentiles")
        for row in models:
            put(f"rr.otherSVEB.{row}", medianOf(percentile[row][svebOthers]))
        if not eligible:
            raise LookupError("no record qualifies for the long-pause comparison")
        differences = {row: [] for row in models}
        for record in eligible:
            inRecord = self.recordDS2 == record
            for row in models:
                difference = float(numpy.median(percentile[row][long & inRecord]) - numpy.median(percentile[row][typical & inRecord]))
                differences[row].append(difference)
                put(f"rr.record.{record}.{row}", difference, "median percentile after a long RR - after a typical RR")
        generator = numpy.random.default_rng(BOOTSTRAP_SEED)
        draws = generator.integers(0, len(eligible), (self.samples, len(eligible)))
        for row in models:
            values = numpy.array(differences[row])
            put(f"rr.record.mean.{row}", float(values.mean()), f"{len(values)} records, equal weight")
            lower, upper = numpy.percentile(values[draws].mean(1), [2.5, 97.5])
            note = f"{self.samples:,} resamples of the {len(values)} records, seed {BOOTSTRAP_SEED}"
            put(f"rr.record.ci.{row}.lower", float(lower), note)
            put(f"rr.record.ci.{row}.upper", float(upper), note)
        valuesM1 = dict(zip(eligible, differences["M1"]))
        put("rr.negative.countWords", sum(value < 0 for value in valuesM1.values()), "records with M1's difference < 0")
        positive = [record for record, value in valuesM1.items() if value > 0]
        put("rr.positive.record", ", ".join(positive) if positive else "none", f"{len(positive)} record(s) with M1's difference > 0")

    def sectionFiring(self):
        put = self.put
        lines = self.liquidLines("M1")
        seeds = ", ".join(str(int(seed)) for seed in lines["seed"])
        put("firing.M1.ds1", float(lines["rate_hz"].mean()), f"{self.frontEndOf('M1')}, mean over seeds {seeds}")
        for key, column, scale in (
            ("firing.M1.excitatory.range", "rate_E_hz", 1.0),
            ("firing.M1.inhibitory.range", "rate_I_hz", 1.0),
            ("firing.M1.silent.pct", "silent_share", 100.0)
        ):
            values = lines[column].to_numpy(float) * scale
            note = "per seed: " + ", ".join(f"{value:.3f}" for value in values)
            put(f"{key}.lower", float(values.min()), note)
            put(f"{key}.upper", float(values.max()), note)
        active = numpy.round(lines["neurons"].to_numpy(float) * (1 - lines["silent_share"].to_numpy(float))).astype(int)
        put("firing.M1.active.range.lower", int(active.min()), "per seed: " + ", ".join(map(str, active)))
        put("firing.M1.active.range.upper", int(active.max()), "per seed: " + ", ".join(map(str, active)))

    # ============================================================ 4.9: record 232
    def sectionRecord232(self):
        put = self.put
        negatives = self.labelDS2 != 1
        in232 = self.recordDS2 == RECORD_232
        for row in ALL_ROWS:
            put(f"drop232.{row}.f1", self.model(row).measure("DS2-no232", "f1_SVEB"))
        put("drop232.M1.auc", self.model("M1").measure("DS2-no232", "auc_SVEB"))
        put("drop232.B1.auc", self.model("B1").measure("DS2-no232", "auc_SVEB"))
        for row in ALL_ROWS:
            model = self.model(row)
            for key, positives, note in (
                (f"auc.{row}.232", (self.labelDS2 == 1) & in232, "SVEB of 232 against all N and VEB of DS2"),
                (f"auc.{row}.other", (self.labelDS2 == 1) & ~in232, "SVEB of the other records against all N and VEB of DS2")
            ):
                put(key, self.componentAUC(model, positives, negatives), note)

    def sectionSequence(self):
        put = self.put
        beats = self.output.beats["DS2"]
        in232 = (self.recordDS2 == RECORD_232)
        order = numpy.flatnonzero(in232)[numpy.argsort(self.rSampleDS2[in232], kind = "stable")]
        positions = beats["run_position"].to_numpy()[order]
        runLengths, length = [], 0
        for position in positions:
            if position == 1:
                if length:
                    runLengths.append(length)
                length = 1
            elif position > 1:
                length = position
            else:
                if length:
                    runLengths.append(length)
                length = 0
        if length:
            runLengths.append(length)
        runLengths = numpy.array(runLengths)
        svebCount = int(((self.labelDS2 == 1) & in232).sum())
        if runLengths.sum() != svebCount:
            raise ValueError("the runs of 232 do not add up to its SVEB beats")
        put("sequence.first.count", int(len(runLengths)), "one first beat per run (single beats included)")
        put("sequence.length.median", float(numpy.median(runLengths)))
        put("sequence.length.max", int(runLengths.max()))
        put("sequence.singleton.count", int((runLengths == 1).sum()))
        later = int((positions >= 2).sum())
        put("sequence.later.count", later)
        put("sequence.later.pct", 100.0 * later / svebCount, f"{later} of {svebCount}")
        put("sequence.232.totalN", int(((self.labelDS2 == 0) & in232).sum()))
        runGroups = beats["run_group"].astype(str).to_numpy()
        runPosition = beats["run_position"].to_numpy()
        groups = {
            "first": in232 & (runPosition == 1),
            "second": in232 & (runPosition == 2),
            "thirdToNinth": in232 & (runPosition >= 3) & (runPosition <= 9),
            "tenthOrLater": in232 & (runPosition >= 10),
            "normalAfterSVEB": in232 & (runGroups == RUN_GROUP_OF_NAME["normalAfterSVEB"]),
            "normalAfterNormal": in232 & (runGroups == RUN_GROUP_OF_NAME["normalAfterNormal"]),
            "otherN": (self.labelDS2 == 0) & ~in232
        }
        put("sequence.232.groupedN", int(groups["normalAfterSVEB"].sum() + groups["normalAfterNormal"].sum()))
        rrSeconds = beats["rr_before_s"].to_numpy(float)
        relative = rrSeconds / beats["local_mean_rr_s"].to_numpy(float)
        for name, mask in groups.items():
            if name != "otherN":
                put(f"sequence.{name}.count", int(mask.sum()))
            put(f"sequence.{name}.rr", medianOf(rrSeconds[mask]))
            put(f"sequence.{name}.relativeRR", medianOf(relative[mask]), "median of RR / local mean RR (10 intervals, its own included)")
        percentile = {row: self.percentiles(row) for row in ("B1", "Q1", "M1")}
        for name, mask in groups.items():
            for row in ("B1", "Q1", "M1"):
                put(f"sequence.{name}.{row}", medianOf(percentile[row][mask]), "median of the seed-mean percentiles")

    # ============================================================ 4.10: calibration, recall, simulator
    def sectionCalibration(self):
        put = self.put
        frontEnd = self.frontEndOf("M1")
        calibration = self.output.calibration.get(frontEnd)
        if not calibration:
            raise LookupError(f"maass_calibration.json has no {frontEnd} (M1's pick)")
        put(
            "calibration.ecg.beforeHz",
            float(calibration["input_neuron_rate_at_maass_size_hz"]),
            f"{frontEnd}, input size {calibration['input_scale_maass']}"
        )
        put("calibration.ecg.afterHz", float(calibration["input_neuron_rate_hz"]), f"{frontEnd}, input size {calibration['input_scale']:.6f}")
        put("calibration.poisson.referenceHz", float(calibration["input_neuron_rate_maass_hz"]), "Maass's own Poisson input")
        put("calibration.maxRank.g", float(calibration["best_g"]), "largest mean gap")
        gains = sorted({float(value) for value in calibration["g"].values()})
        put("calibration.chosen.g", gains[0] if len(gains) == 1 else ", ".join(map(str, gains)), "smallest tied g (one-standard-error rule)")
        put("calibration.chosen.input", float(calibration["input_scale"]))
        self.requireSeeds(calibration["g"].keys(), "M1", f"maass_calibration.json, {frontEnd}, g")
        self.requireSeeds(calibration["g_maass"].keys(), "M1", f"maass_calibration.json, {frontEnd}, g_maass")
        ratios = {seed: float(calibration["g"][seed]) / float(value) for seed, value in calibration["g_maass"].items()}
        put(
            "calibration.chosen.relative",
            float(numpy.mean(list(ratios.values()))),
            "g / Maass's own g (g_maass), mean over seeds: " + ", ".join(f"{seed} {value:.3f}" for seed, value in ratios.items())
        )
        memory = self.output.memory.get(frontEnd)
        if not memory:
            raise LookupError(f"memory_test.json has no {frontEnd}")
        for scale in ("maass_scale", "seeds"):
            self.requireSeeds(memory[scale].keys(), "M1", f"memory_test.json, {frontEnd}, {scale}")
        accuracy = lambda scale, version: numpy.array(
            [memory[scale][seed][version]["accuracy_per_segment_oldest_first"] for seed in sorted(memory[scale])],
            float
        )                                                   # seeds x segments, oldest first
        scales = (("original", "maass_scale"), ("ecg", "seeds"))
        for name, scale in scales:
            for version, versionName in (("on", "full"), ("off", "ablated")):
                last = accuracy(scale, version)[:, -1]
                note = "last segment, per seed: " + ", ".join(f"{value:.3f}" for value in last)
                put(f"recall.last.{name}.{versionName}.lower", float(last.min()), note)
                put(f"recall.last.{name}.{versionName}.upper", float(last.max()), note)
        full, ablated = accuracy("maass_scale", "on")[:, :-1], accuracy("maass_scale", "off")[:, :-1]
        fullECG, ablatedECG = accuracy("seeds", "on")[:, :-1], accuracy("seeds", "off")[:, :-1]
        highNote = f"at Maass's scale; high = accuracy >= {HIGH_ACCURACY}"
        put(
            "recall.full.earlySegments",
            int((full >= HIGH_ACCURACY).all(0).sum()),
            highNote + f", in every seed; of the {full.shape[1]} earlier segments"
        )
        note = f"earlier segments, every seed, at Maass's scale; at M1's settings {fullECG.min():.3f}-{fullECG.max():.3f}"
        put("recall.full.accuracy.lower", float(full.min()), note)
        put("recall.full.accuracy.upper", float(full.max()), note)
        exceptions, exceptionsECG = ablated >= HIGH_ACCURACY, ablatedECG >= HIGH_ACCURACY
        put("recall.ablated.exceptionSegments", int(exceptions.sum()), highNote + "; (seed, earlier segment) cases without loops")
        put("recall.ablated.exceptionSeeds", int(exceptions.any(1).sum()), highNote)
        rest, restECG = ablated[~exceptions], ablatedECG[~exceptionsECG]
        note = (
            "earlier segments without loops, the high cases left out; at M1's settings "
            + (f"{restECG.min():.3f}-{restECG.max():.3f}" if restECG.size else "none")
            + f", {int(exceptionsECG.sum())} high case(s)"
        )
        put("recall.ablated.accuracy.lower", float(rest.min()) if rest.size else None, note)
        put("recall.ablated.accuracy.upper", float(rest.max()) if rest.size else None, note)

    def sectionRecallECG(self):
        """The memory test's earlier segments (positions 1 to 3) at M1's settings (200 channels): each seed and
        position with and without the liquid's loops, their difference, and the row Table 4.20 has at Maass's
        scale, made the same way. Each accuracy is the share of the test inputs that position's readout gets right,
        every readout reading the state at the end of the last segment."""
        put = self.put
        frontEnd = self.frontEndOf("M1")
        memory = self.output.memory.get(frontEnd)
        if not memory:
            raise LookupError(f"memory_test.json has no {frontEnd}")
        seedResults = memory["seeds"]
        self.requireSeeds(seedResults.keys(), "M1", f"memory_test.json, {frontEnd}, seeds")
        seeds, testCount = sorted(seedResults), int(memory["test"])
        accuracy = {
            version: numpy.array(
                [seedResults[seed][version]["accuracy_per_segment_oldest_first"][:-1] for seed in seeds],
                float
            )                                               # seeds x earlier segments, oldest first
            for version in ("on", "off")
        }
        full, ablated = accuracy["on"], accuracy["off"]
        for i, seed in enumerate(seeds):
            for j in range(full.shape[1]):
                position = j + 1
                for name, values in (("full", full), ("ablated", ablated)):
                    put(
                        f"recall.ecg.{name}.seed{seed}.position{position}",
                        float(values[i, j]),
                        f"M1's settings: {round(values[i, j] * testCount)} of {testCount} test inputs right"
                    )
                put(
                    f"recall.ecg.difference.seed{seed}.position{position}",
                    float(full[i, j] - ablated[i, j]),
                    "with minus without the loops, same seed and position"
                )
        highNote = f"at M1's settings; high = accuracy >= {HIGH_ACCURACY}"
        put(
            "recall.ecg.full.earlySegments",
            int((full >= HIGH_ACCURACY).all(0).sum()),
            highNote + f", in every seed; of the {full.shape[1]} earlier segments"
        )
        note = "earlier segments, every seed, at M1's settings"
        put("recall.ecg.full.accuracy.lower", float(full.min()), note)
        put("recall.ecg.full.accuracy.upper", float(full.max()), note)
        exceptions = ablated >= HIGH_ACCURACY
        put("recall.ecg.ablated.exceptionSegments", int(exceptions.sum()), highNote + "; (seed, earlier segment) cases without loops")
        put("recall.ecg.ablated.exceptionSeeds", int(exceptions.any(1).sum()), highNote)
        rest = ablated[~exceptions]
        note = "earlier segments without loops, the high cases left out (the rule at Maass's scale)"
        put("recall.ecg.ablated.accuracy.lower", float(rest.min()) if rest.size else None, note)
        put("recall.ecg.ablated.accuracy.upper", float(rest.max()) if rest.size else None, note)
        note = "earlier segments without loops, every case"
        put("recall.ecg.ablated.all.lower", float(ablated.min()), note)
        put("recall.ecg.ablated.all.upper", float(ablated.max()), note)

    def sectionSimulator(self):
        put, check = self.put, self.output.checkNamed
        benchmark = self.output.benchmarkChecks()
        seeds = len(self.output.picks.get("M1", {}).get("seeds") or []) or 3
        for liquid, name in (("paper", "ecg"), ("maass", "maass")):
            result = benchmark[liquid]
            note = f"(seed, beat) pairs: {result['beats'] // seeds:,} beats x {seeds} seeds" if result["beats"] % seeds == 0 else "(seed, beat) pairs"
            put(f"sim.batch.{name}.diff", int(result["stacked_differ"]), "stacked against plain")
            put(f"sim.batch.{name}.n", int(result["beats"]), note)
            put(f"sim.segment.{name}.diff", int(result["chunked_differ"]), "chunked against " + ("plain" if liquid == "paper" else "stacked"))
            put(f"sim.segment.{name}.n", int(result["beats"]), note)
        brian2Maass = check("brian2_maass_liquid")
        worst = float(brian2Maass["worst_open_loop_diff"])
        put("sim.maass.open64.exceedances", 0 if worst <= 1e-9 else "at least 1", f"largest difference {worst:.2e}, tolerance 1e-9")
        bits = check("bits_32_vs_64")
        paperStates = {key: float(value) for key, value in bits.items() if key.startswith("paper_") and key != "paper_spike_flips"}
        put(
            "sim.ecg.maxError",
            max(paperStates.values()),
            "largest of " + ", ".join(f"{key} {value:.2e}" for key, value in paperStates.items())
        )
        put("sim.maass.maxVoltageError", float(bits["maass_u"]), "voltage, in thresholds")
        put("sim.maass.maxResourceError", float(bits["maass_R"]), f"resources R (q: {float(bits['maass_q']):.2e})")
        flips, beatCount = int(bits["maass_spike_flips"]), int(brian2Maass["beats"])
        note = f"{flips} flip(s) in total over the check's {beatCount} beats (one DS2 beat per class)"
        if flips <= 1:
            put("sim.threshold.diffPerBeat.lower", 0 if flips < beatCount else flips // beatCount, note + "; deduced per beat")
            put("sim.threshold.diffPerBeat.upper", flips, note + "; deduced per beat")
        else:
            put("sim.threshold.diffPerBeat.lower", f"0-{flips // beatCount}", note + "; the split per beat is not stored")
            put("sim.threshold.diffPerBeat.upper", f"{-(-flips // beatCount)}-{flips}", note + "; the split per beat is not stored")
        alignment = check("encoding_alignment_morph")
        parsed = {
            key: re.fullmatch(r"(\d+) of (\d+) beats differ", str(value)) for key, value in alignment.items() if key not in ("ok", "session")
        }
        if not parsed or not all(parsed.values()):
            raise ValueError(f"encoding_alignment_morph: unexpected fields {alignment}")
        put("sim.input.morph.diff", sum(int(match.group(1)) for match in parsed.values()), ", ".join(f"{key}: {alignment[key]}" for key in parsed))
        sizes = sorted({int(match.group(2)) for match in parsed.values()})
        put("sim.input.morph.n", sizes[0] if len(sizes) == 1 else ", ".join(map(str, sizes)), "beats in each of " + ", ".join(parsed))

    # ============================================================ everything
    def run(self):
        sections = (
            ("data", self.sectionData),
            ("MIT-BIH folder", self.sectionDataset),
            ("CV runs", self.sectionFolds),
            ("constants of the code", self.sectionConstants),
            ("4.2 configurations", self.sectionSelection),
            ("4.2 encodings of A1", self.sectionEncodings),
            ("4.3 DS2", self.sectionDS2),
            ("4.4 cross-validation", self.sectionPerBeatCV),
            ("4.4 DS2", self.sectionPerBeatDS2),
            ("4.4 DS2 bootstrap", self.sectionPerBeatBootstrap),
            ("4.5 streaming", self.sectionStreaming),
            ("4.5 streaming: bootstrap", self.sectionStreamingBootstrap),
            ("4.5 from 30 s: scores", self.sectionWarmScores),
            ("4.5 from 30 s: comparisons", self.sectionWarmComparisons),
            ("4.5 from 30 s: M1's refit", self.sectionRefit),
            ("4.5 from 30 s: M1's refit against its first readout", self.sectionRefitGain),
            ("4.5 DS1's first 30 s", self.sectionStartDS1),
            ("4.5 other cut-offs", self.sectionPerBeatCutoffs),
            ("4.5 percentiles of the early beats", self.sectionStartPercentiles),
            ("4.5 cross-validation M1 - B1", self.sectionCrossValidationM1),
            ("4.6 controls", self.sectionControls),
            ("4.6 controls from 30 s", self.sectionControlsWarm),
            ("4.6 firing rates", self.sectionFiringStreaming),
            ("4.7 records", self.sectionRecords),
            ("4.7 without 202", self.sectionDrop202),
            ("4.7 without 201", self.sectionDrop201),
            ("4.8 forgetting", self.sectionForgetting),
            ("4.8 RR", self.sectionRR),
            ("4.8 firing", self.sectionFiring),
            ("4.9 record 232", self.sectionRecord232),
            ("4.9 runs", self.sectionSequence),
            ("4.10 calibration and recall", self.sectionCalibration),
            ("4.10 recall at M1's settings: earlier segments", self.sectionRecallECG),
            ("4.10 simulator", self.sectionSimulator)
        )
        for name, function in sections:
            self.attempt(name, function)


# ================================================================ the list
def tableRows():
    """(section, identifier, value key, flag, thesis value, key as printed) from TABLE."""
    rows, section = [], ""
    for line in TABLE.strip().splitlines():
        if line.startswith("## "):
            section = line[3:]
            continue
        identifier, valueKey, flag, thesisValue, printedKey = line.split("|")
        rows.append((section, identifier, valueKey, flag, thesisValue, printedKey))
    return rows


def roundHalfUp(value, decimals):
    return decimal.Decimal(repr(float(value))).quantize(decimal.Decimal(1).scaleb(-decimals), rounding = decimal.ROUND_HALF_UP)


def vietnamese(number, decimals):
    """A non-negative number as the thesis prints it: decimal comma, thousands separated by dots."""
    text = format(roundHalfUp(number, decimals), f",.{decimals}f")
    return text.replace(",", " ").replace(".", ",").replace(" ", ".")


def decimalsOf(text):
    return len(text.split(",")[1]) if "," in text else 0


def formatLike(raw, thesisValue, flag = "", operands = None):
    """raw in the format of the thesis's value: its decimals, sign, percent sign or power of ten."""
    if isinstance(raw, str):
        return raw
    if raw is None or math.isnan(raw):
        return "—"
    if math.isinf(raw):
        return "∞" if raw > 0 else "-∞"
    text = thesisValue.strip()
    if flag == "rounded" and operands is not None:
        decimals = decimalsOf(text.lstrip("+-"))
        difference = roundHalfUp(operands[0], decimals) - roundHalfUp(operands[1], decimals)
        sign = "+" if difference > 0 else ("-" if difference < 0 else "")
        return sign + vietnamese(abs(float(difference)), decimals)
    if text.startswith("dưới "):
        if raw == 0:
            return "0%"
        return "dưới 0,1%" if raw < 0.1 else vietnamese(raw, 1) + "%"
    if text == "một nửa":
        return vietnamese(raw, 2)
    if text.startswith("khóa "):
        return str(raw)
    scientific = re.fullmatch(r"(?:([\d,]+) × )?10\^(-?\d+)", text)
    if scientific:
        if raw == 0:
            return "0"
        decimals = decimalsOf(scientific.group(1) or "1")
        exponent = math.floor(math.log10(abs(raw)))
        mantissa = float(roundHalfUp(abs(raw) / 10 ** exponent, decimals))
        if mantissa >= 10:
            exponent += 1
            mantissa = float(roundHalfUp(abs(raw) / 10 ** exponent, decimals))
        sign = "-" if raw < 0 else ""
        if scientific.group(1) is None and mantissa == 1:
            return f"{sign}10^{exponent}"
        return f"{sign}{vietnamese(mantissa, decimals)} × 10^{exponent}"
    percent = text.endswith("%")
    core = text[:-1] if percent else text
    signed = core[:1] in "+-"
    decimals = decimalsOf(core.lstrip("+-"))
    body = vietnamese(abs(raw), decimals)
    if signed:
        prefix = "+" if raw > 0 else ("-" if raw < 0 else "")
    else:
        prefix = "-" if raw < 0 and float(roundHalfUp(abs(raw), decimals)) != 0 else ""
    return prefix + body + ("%" if percent else "")


def fullPrecision(raw):
    if raw is None:
        return ""
    if isinstance(raw, str):
        return raw
    if isinstance(raw, (int, numpy.integer)):
        return str(int(raw))
    return repr(float(raw))


def buildList(analysis):
    """Every row of TABLE that can be calculated: (section, identifier, key, thesis value, new value, full
    precision, changed, note)."""
    values, lines = analysis.values, []
    for section, identifier, valueKey, flag, thesisValue, printedKey in tableRows():
        if identifier in NOT_CALCULABLE:
            continue
        template = thesisValue
        if flag == "new":              # a key the thesis doesn't print yet: the value column is only the format
            thesisValue = ""
        note, operands = "", None
        if valueKey.startswith("difference:"):
            _, firstKey, secondKey = valueKey.split(":")
            if firstKey in values and secondKey in values and values[firstKey].raw is not None and values[secondKey].raw is not None:
                operands = (values[firstKey].raw, values[secondKey].raw)
                value = Value(operands[0] - operands[1], f"{firstKey} - {secondKey}, each rounded first", operands)
            else:
                value = None
        elif valueKey.startswith(("minimum:", "maximum:")):
            kind, prefix, rows = valueKey.split(":")
            found = [values[f"{prefix}.{row}"].raw for row in rows.split(",") if f"{prefix}.{row}" in values]
            value = Value((min if kind == "minimum" else max)(found), f"{kind} over {rows}") if len(found) == len(rows.split(",")) else None
        else:
            value = values.get(valueKey)
        if value is None:
            lines.append((section, identifier, printedKey, thesisValue, "—", "", "", "not computed: see the problems at the end"))
            continue
        note = value.note
        match = re.fullmatch(r"cv\.(A1|B1|Q1)\.#(\d+)\.(\w+)", valueKey)
        if match:                      # a rank position: the key names the configuration now at that rank
            row, position, statistic = match.groups()
            if f"rank.{row}.{position}" not in values:
                lines.append((section, identifier, printedKey, thesisValue, "—", "", "", f"rank {position} of {row} unknown"))
                continue
            configuration = values[f"rank.{row}.{position}"].raw
            thesisConfiguration = printedKey.split(".")[2]
            ranked = analysis.rankings[row][int(position) - 1]
            note = f"rank {ranked['rank']}{'=' if ranked['tiedWith'] else ''}: configuration {configuration}"
            if ranked["tiedWith"]:
                note += f", tied on mean rank with {', '.join(map(str, ranked['tiedWith']))} (order {position} by the run's rule)"
            if str(configuration) != thesisConfiguration:
                note += f"; the thesis has configuration {thesisConfiguration} here"
                printedKey = f"cv.{row}.{configuration}.{statistic}"
        new = formatLike(value.raw, template, flag, value.operands)
        if flag == "rounded" and value.operands is not None:
            note = (note + "; " if note else "") + "difference of the two values rounded as printed"
        changed = "" if new == thesisValue or flag == "new" else "changed"
        if flag == "new":
            note = "new: not in the thesis yet" + ("; " + note if note else "")
        if thesisValue.startswith("khóa "):
            changed = ""
            note = (note + "; " if note else "") + f"the thesis prints the key {thesisValue[5:]} here"
        lines.append((section, identifier, printedKey, thesisValue, new, fullPrecision(value.raw), changed, note))
    return lines


RANKING_COLUMNS = ["model", "rank", "order", "configuration", "setting", "mean_rank", "macro_f1", "sveb_f1", "veb_f1", "n_f1", "against_the_first", "pick"]


def rankingLines(analysis):
    """Each self-picking model's top configurations by the real cross-validation ranking: at least the top 5, every
    one not significantly worse than the first, and every one tied on mean rank with the last of those."""
    lines = []
    for row in SELF_PICKING_ROWS:
        table = analysis.rankings.get(row, [])
        keep = max([5] + [entry["order"] for entry in table if not entry["against"].startswith("significantly worse")])
        while keep < len(table) and round(table[keep]["meanrank"], 10) == round(table[keep - 1]["meanrank"], 10):
            keep += 1
        for entry in table[:keep]:
            lines.append([
                row,
                f"{entry['rank']}{'=' if entry['tiedWith'] else ''}",
                entry["order"],
                entry["config"],
                entry["setting"],
                entry["meanrank"],
                entry["macro"],
                entry["sveb"],
                entry["veb"],
                entry["n"],
                entry["against"],
                entry["picks"]
            ])
    return lines


def rankingText(lines):
    """The rankings as markdown, for thesis_numbers.md and the screen."""
    text = [
        "Cross-validation on DS1, means over the 12 runs. 'Rank' is shared by configurations with the same mean rank",
        "(marked '='); 'Order' is the run's own order (mean rank, then the higher macro F1, then the lower number), and",
        "pick (a) is order 1. 'Against the first': Wilcoxon signed-rank test with Holm's correction (4.1.3).",
        "",
        "| Model | Rank | Order | Configuration | Setting | Mean rank | Macro F1 | SVEB F1 | VEB F1 | N F1 | Against the first | Pick |",
        "|---|---|---|---|---|---|---|---|---|---|---|---|"
    ]
    for line in lines:
        model, rank, order, configuration, setting, meanRank, macro, sveb, veb, n, against, pick = line
        text.append(
            f"| {model} | {rank} | {order} | {configuration} | {setting} | {meanRank:.2f} | {macro:.4f} | {sveb:.4f} | "
            f"{veb:.4f} | {n:.4f} | {against} | {pick} |"
        )
    return text


def writeList(lines, analysis, header, folder):
    columns = ["section", "identifier", "key", "thesis_now", "new", "value", "changed", "note"]
    pandas.DataFrame(lines, columns = columns).to_csv(os.path.join(folder, "thesis_numbers.csv"), index = False)
    rankings = rankingLines(analysis)
    pandas.DataFrame(rankings, columns = RANKING_COLUMNS).to_csv(os.path.join(folder, "thesis_numbers_rankings.csv"), index = False)
    markdown = ["# Part III numbers from the output", ""] + [f"- {line}" for line in header] + [""]
    markdown += ["", "## Rankings of the configurations · 4.2", ""] + rankingText(rankings) + [""]
    section = None
    for line in lines:
        if line[0] != section:
            section = line[0]
            markdown += [
                "",
                f"## {section}",
                "",
                "| Identifier | Key | Thesis now | New | Full precision | | Note |",
                "|---|---|---|---|---|---|---|"
            ]
        cells = [cell.replace("|", "/") for cell in map(str, line[1:])]
        markdown.append("| " + " | ".join(cells) + " |")
    markdown += ["", "## Problems", ""] + ([f"- {problem}" for problem in analysis.problems] or ["- none"])
    with open(os.path.join(folder, "thesis_numbers.md"), "w", encoding = "utf-8") as file:
        file.write("\n".join(markdown) + "\n")


def main():
    parser = argparse.ArgumentParser(description = __doc__.split("\n")[0])
    parser.add_argument("folder", nargs = "?", default = None, help = "the FULL output folder (default: where this file is)")
    parser.add_argument("--code", default = None, help = "the repository's src folder")
    parser.add_argument("--input", default = None, help = "the MIT-BIH folder")
    parser.add_argument("--pick", choices = ("a", "b"), default = "a")
    parser.add_argument("--samples", type = int, default = BOOTSTRAP_SAMPLES)
    arguments = parser.parse_args()
    folder = arguments.folder
    if folder is None:
        here = os.path.dirname(os.path.abspath(__file__))
        folder = here if os.path.exists(os.path.join(here, "export", "results.csv")) else os.getcwd()
    output = Output(folder)
    constants, constantsPath = loadConstants(folder, arguments.code)
    inputFolder = arguments.input or output.settings().get("INPUT_DIRECTORY")
    inputFolder = os.path.expanduser(inputFolder) if inputFolder else None
    analysis = Analysis(output, constants, inputFolder, arguments.pick, arguments.samples)
    analysis.run()
    lines = buildList(analysis)
    picks = "; ".join(
        f"{row} (a) {output.picks[row].get('pick_a_friedman')}, (b) {output.picks[row].get('pick_b_sveb')}"
        for row in SELF_PICKING_ROWS if row in output.picks
    )
    header = [
        f"Output: {output.folder}",
        f"Constants: {constantsPath or 'not found (give --code)'}",
        f"MIT-BIH folder: {inputFolder or 'not given'}",
        f"Picks: {picks}. DS2 numbers at pick ({arguments.pick}); controls and Q2 at their parent's.",
        f"Bootstrap: {arguments.samples:,} record-level resamples, seed {BOOTSTRAP_SEED}, one draw per scored set.",
        f"Not calculable (Why_No.md): {', '.join(NOT_CALCULABLE)}.",
        f"{len(lines)} numbers, {sum(1 for line in lines if line[6])} differ from the thesis, "
        f"{sum(1 for line in lines if line[4] == '—')} not computed."
    ]
    writeList(lines, analysis, header, output.folder)
    print("\n".join(header))
    print("\n== Rankings of the configurations · 4.2")
    print("\n".join(rankingText(rankingLines(analysis))))
    section = None
    for line in lines:
        if line[0] != section:
            section = line[0]
            print(f"\n== {section}")
        print(f"{line[1]}  {line[2]:<48} {line[3]:>16} -> {line[4]:<16} {'*' if line[6] else ' '} {line[7]}")
    print("\nProblems:" if analysis.problems else "\nProblems: none")
    for problem in analysis.problems:
        print(f"  {problem}")
    print(f"\nWritten: {os.path.join(output.folder, 'thesis_numbers.md')}, thesis_numbers.csv and thesis_numbers_rankings.csv ('*' = differs from the thesis)")


if __name__ == "__main__":
    main()
