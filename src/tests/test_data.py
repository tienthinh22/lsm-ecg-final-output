"""Data, normalisation, encoders, readout: each test names the thesis section it checks."""
import contextlib
import io

import numpy
import pytest
import sklearn.linear_model
import torch
from sklearn.model_selection import StratifiedGroupKFold

from lsm_ecg.config import config
from lsm_ecg.data import data
from lsm_ecg.encode import encode, normalisation
from lsm_ecg.encode.stream_encoder import StreamEncoder
from lsm_ecg.readout import readout
from lsm_ecg.readout.prepared_features import PreparedFeatures

CPU = torch.device("cpu")


# ---------------------------------------------------------------- 3.2 data
def testSetsAndClasses(heartbeatData, mockDirectory):
    """Table 3.1: every beat of the three classes is in its record's set with its class; other symbols are not
    beats."""
    _, truthOfRecord = mockDirectory
    for setName, records in (("DS1", config.DS1), ("DS2", config.DS2)):
        beats = heartbeatData.beatsOfSet[setName]
        assert set(beats["record"]) == set(records)
        for record in records:
            signal, rPeaks, symbols = truthOfRecord[record]
            sampleCount = len(signal)
            expected = sorted(
                (int(rPeak), symbol) for rPeak,
                symbol in zip(rPeaks, symbols)
                if symbol in config.CLASS_OF_SYMBOL and rPeak - 288 >= 0 and rPeak + 289 <= sampleCount
            )
            isRecord = beats["record"] == record
            found = sorted(
                (int(rPeak), symbol) for rPeak,
                symbol in zip(beats["rPeak"][isRecord], beats["symbol"][isRecord])
            )
            assert found == expected, record
        assert all(
            config.CLASSES[label] == {0: "N", 1: "SVEB", 2: "VEB"}[config.CLASS_OF_SYMBOL[symbol]] for label,
            symbol in zip(beats["label"], beats["symbol"])
        )
    symbolSetOfClass = {"N": set("NLRej"), "SVEB": set("AaJS"), "VEB": set("VE")}
    for className, symbolSet in symbolSetOfClass.items():
        assert {
            symbol for symbol,
            label in config.CLASS_OF_SYMBOL.items() if config.CLASSES[label] == className
        } == symbolSet


def testEdgeBeatsDropped(heartbeatData, mockDirectory):
    """3.3: a beat needs a full segment: R - 288 >= 0 and R + 288 inside the record."""
    _, truthOfRecord = mockDirectory
    sampleCount = len(truthOfRecord["100"][0])
    beats = heartbeatData.beatsOfSet["DS2"]
    rPeakSet = set(beats["rPeak"][beats["record"] == "100"].tolist())
    assert 288 in rPeakSet and sampleCount - 289 in rPeakSet
    assert 100 not in rPeakSet and 287 not in rPeakSet and sampleCount - 288 not in rPeakSet


def testMLIIByName(heartbeatData, mockDirectory):
    """3.2: record 114 has its leads swapped: MLII is read by name."""
    signal, _, _ = data.readMLII(mockDirectory[0] + "/114")
    numpy.testing.assert_allclose(signal, mockDirectory[1]["114"][0])
    beats = heartbeatData.beatsOfSet["DS1"]
    firstRow = numpy.flatnonzero(beats["record"] == "114")[0]
    raw = mockDirectory[1]["114"][0]
    filtered = heartbeatData.filteredSignals["median"]["114"]
    numpy.testing.assert_array_equal(
        filtered,
        numpy.asarray(
            heartbeatData.authorsCode.signals.median_filters(
                raw,
                fs = 360,
                kernel_size_ms1 = 200,
                kernel_size_ms2 = 600,
                mode = "reflect"
            )[0]
        )
    )
    assert beats["segments"]["median"][firstRow].shape == (577,)


def testSegments577FromRMinus288(heartbeatData):
    """3.3"""
    for setName in ("DS1", "DS2"):
        beats = heartbeatData.beatsOfSet[setName]
        for filterName in config.FILTERS:
            segments = beats["segments"][filterName]
            assert segments.shape == (len(beats["label"]), 577)
            for i in (0, len(beats["label"]) // 2, len(beats["label"]) - 1):
                signal = heartbeatData.filteredSignals[filterName][beats["record"][i]]
                numpy.testing.assert_array_equal(segments[i], signal[beats["rPeak"][i] - 288:beats["rPeak"][i] + 289])


def testAuthorsOrder(heartbeatData, authorsCode):
    """3.8: the beats are in the authors' order (their Shuffle_data and Make_Data_Stratified on the record-order
    beats)."""
    beats = heartbeatData.beatsOfSet["DS1"]
    recordOrder = numpy.lexsort((beats["rPeak"], [config.DS1.index(record) for record in beats["record"]]))
    segments, symbols, records = (
        beats["segments"]["morph"][recordOrder],
        beats["symbol"][recordOrder],
        beats["record"][recordOrder]
    )
    script = authorsCode.crossValidationScript
    shuffledSegments, shuffledLabels, shuffledRecords = script.Shuffle_data(
        segments,
        script.Numerical_Labels(list(symbols)),
        records,
        seed = 42
    )
    with contextlib.redirect_stdout(io.StringIO()):
        orderedSegments, orderedLabels, orderedRecords = authorsCode.stratification.Make_Data_Stratified(
            shuffledSegments,
            shuffledLabels,
            shuffledRecords,
            num_data = 50000,
            Type_Class = "SuperC"
        )
    numpy.testing.assert_array_equal(orderedSegments, beats["segments"]["morph"])
    numpy.testing.assert_array_equal(orderedLabels, beats["label"])
    numpy.testing.assert_array_equal(orderedRecords.astype(str), beats["record"])


def testFoldsGroupedStratified(heartbeatData):
    """3.8: 3 repeats x 4 folds; each a partition of DS1; no record in both parts; StratifiedGroupKFold with 11, 23,
    37."""
    beats = heartbeatData.beatsOfSet["DS1"]
    beatCount = len(beats["label"])
    assert sorted(heartbeatData.folds) == [(repeat, fold) for repeat in (1, 2, 3) for fold in (1, 2, 3, 4)]
    for repeat, seed in zip((1, 2, 3), (11, 23, 37)):
        reference = list(
            StratifiedGroupKFold(4, shuffle = True, random_state = seed).split(
                numpy.zeros(beatCount),
                beats["label"],
                beats["record"]
            )
        )
        validationParts = []
        for fold in (1, 2, 3, 4):
            trainingRows, validationRows = heartbeatData.folds[(repeat, fold)]
            numpy.testing.assert_array_equal(validationRows, numpy.sort(reference[fold - 1][1]))
            assert len(numpy.intersect1d(trainingRows, validationRows)) == 0
            assert len(trainingRows) + len(validationRows) == beatCount
            assert not set(beats["record"][trainingRows]) & set(beats["record"][validationRows])
            validationParts.append(validationRows)
        numpy.testing.assert_array_equal(numpy.sort(numpy.concatenate(validationParts)), numpy.arange(beatCount))


def testRRIntervals():
    beatSamples = numpy.array([0, 300, 600, 1000, 1360])
    intervals = data.rrIntervals(beatSamples, numpy.array([0, 600, 1360]))
    median = numpy.median(numpy.diff(beatSamples) / 360)
    numpy.testing.assert_allclose(intervals[0], [median, median, median], rtol = 1e-6)
    numpy.testing.assert_allclose(intervals[1], [300 / 360, 300 / 360, median], rtol = 1e-6)
    numpy.testing.assert_allclose(intervals[2], [360 / 360, (300 + 300 + 400 + 360) / 4 / 360, median], rtol = 1e-6)


def testTrainingRows(heartbeatData):
    """3.8"""
    beats = heartbeatData.beatsOfSet["DS1"]
    numpy.testing.assert_array_equal(heartbeatData.trainingRows("DS1"), numpy.arange(len(beats["label"])))
    rows = heartbeatData.trainingRows("DS1-from30s")
    otherRows = numpy.setdiff1d(numpy.arange(len(beats["label"])), rows)
    assert (beats["rPeak"][rows] >= 30 * 360).all() and (beats["rPeak"][otherRows] < 30 * 360).all()
    rows = heartbeatData.trainingRows("DS1-no201")
    assert "201" not in set(beats["record"][rows]) and len(rows) == (beats["record"] != "201").sum()
    numpy.testing.assert_array_equal(heartbeatData.trainingRows("cv-r2f3"), heartbeatData.folds[(2, 3)][0])
    assert heartbeatData.evaluationRows("cv-r2f3")[0] == "DS1" and heartbeatData.evaluationRows("DS1-no201")[0] == "DS2"


# ---------------------------------------------------------------- 3.3 normalisation
def testRobustPercentilesFromTrainingBeatsOnly(heartbeatData, authorsCode):
    """3.6"""
    segments = heartbeatData.beatsOfSet["DS1"]["segments"]["morph"]
    trainingRows, validationRows = heartbeatData.folds[(1, 1)]
    percentiles = normalisation.robustPercentiles(authorsCode, segments[trainingRows])
    assert percentiles == tuple(numpy.percentile(segments[trainingRows], [0.1, 99.9]))
    changedSegments = segments.copy()
    changedSegments[validationRows] *= 10              # changing the validation beats changes nothing in training
    assert normalisation.robustPercentiles(authorsCode, changedSegments[trainingRows]) == percentiles
    numpy.testing.assert_array_equal(
        normalisation.normalise(authorsCode, changedSegments[trainingRows], "robust", percentiles),
        normalisation.normalise(authorsCode, segments[trainingRows], "robust", percentiles)
    )
    normalisedBeats = normalisation.normalise(authorsCode, segments, "robust", percentiles)
    assert normalisedBeats.dtype == numpy.float32 and normalisedBeats.min() >= 0 and normalisedBeats.max() <= 1


def testRobustActsSampleBySample(heartbeatData, authorsCode):
    """3.5: the whole record normalised gives each beat's segment the same values, bit for bit."""
    beats = heartbeatData.beatsOfSet["DS2"]
    percentiles = normalisation.robustPercentiles(authorsCode, heartbeatData.beatsOfSet["DS1"]["segments"]["median"])
    normalisedSegments = normalisation.normalise(authorsCode, beats["segments"]["median"][:50], "robust", percentiles)
    for i in range(50):
        normalisedRecord = normalisation.normalise(
            authorsCode,
            heartbeatData.filteredSignals["median"][beats["record"][i]],
            "robust",
            percentiles
        )
        numpy.testing.assert_array_equal(
            normalisedRecord[beats["rPeak"][i] - 288:beats["rPeak"][i] + 289],
            normalisedSegments[i]
        )


def testStandardPerBeat(heartbeatData, authorsCode):
    """3.3"""
    segments = heartbeatData.beatsOfSet["DS1"]["segments"]["morph"][:20]
    normalisedBeats = normalisation.normalise(authorsCode, segments, "standard")
    numpy.testing.assert_allclose(normalisedBeats.min(1), 0, atol = 1e-7)
    numpy.testing.assert_allclose(normalisedBeats.max(1), 1, atol = 1e-6)


# ---------------------------------------------------------------- 3.3 encoders = the authors'
@pytest.fixture(scope = "module")
def normalisedBeats(heartbeatData, authorsCode):
    segments = heartbeatData.beatsOfSet["DS1"]["segments"]["morph"]
    percentiles = normalisation.robustPercentiles(authorsCode, segments)
    return (
        normalisation.normalise(authorsCode, segments[:64], "robust", percentiles),
        normalisation.normalise(authorsCode, segments[:64], "standard")
    )


def testMultithresholdEqualsAuthors(normalisedBeats, authorsCode):
    """3.3"""
    for beats in normalisedBeats:
        reference = authorsCode.spikeCoding.MultiThreshold(
            beats,
            None,
            200,
            detect_edges = "both",
            include_endpoints = True,
            separate_polarity = False,
            save_to_disk = False
        )[0]
        spikes = encode.encode(authorsCode, beats, "multi", CPU).numpy()
        assert spikes.shape == (64, 577, 200)
        numpy.testing.assert_array_equal(spikes, reference)


def testLatencyEqualsAuthors(normalisedBeats, authorsCode):
    """3.3"""
    for beats in normalisedBeats:
        counts = authorsCode.spikeCoding.BoundedDelayLatencyCoding(
            beats,
            Dmax = 64,
            pop_size = 1,
            batch_size = 1024,
            device = CPU
        )
        numpy.testing.assert_array_equal(encode.latencyCounts(beats), counts[:, :, 0])
        reference = authorsCode.spikeCoding.counts_to_binary_population_roundrobin(
            counts,
            bin_pop = 10,
            save_to_disk = False
        )
        spikes = encode.encode(authorsCode, beats, "latency", CPU).numpy()
        assert spikes.shape == (64, 641, 10)
        numpy.testing.assert_array_equal(spikes, reference)


def testRateIsAuthorsAndSeeded(normalisedBeats, authorsCode):
    """3.3"""
    beats = normalisedBeats[0]
    torch.manual_seed(5)
    reference = numpy.asarray(
        authorsCode.spikeCoding.TemporalRateCoding(
            beats,
            None,
            gain = 1.0,
            offset = 0.0,
            pop_size = 64,
            batch_size = 1024,
            device = CPU,
            out_dir = None,
            spike_filename = None,
            labels_filename = None,
            save_to_disk = False
        ),
        numpy.uint8
    )
    torch.manual_seed(5)
    numpy.testing.assert_array_equal(encode.encode(authorsCode, beats, "rate", CPU).numpy(), reference)
    firstDraw = [spikes.numpy() for _, spikes in encode.batches(authorsCode, beats, "rate", CPU, 16, ("k",))]
    secondDraw = [spikes.numpy() for _, spikes in encode.batches(authorsCode, beats, "rate", CPU, 16, ("k",))]
    assert all(numpy.array_equal(first, second) for first, second in zip(firstDraw, secondDraw))       # A1 and every liquid see the same spikes
    assert reference.shape == (64, 577, 64)


def testWindowCounts():
    """3.6"""
    spikes = torch.zeros(2, 577, 3, dtype = torch.uint8)
    spikes[0, 0, 0] = spikes[0, 19, 0] = spikes[0, 20, 1] = spikes[1, 576, 2] = 1
    counts = encode.windowCounts(spikes)
    assert counts.shape == (2, 32, 3)
    assert counts[0, 0, 0] == 2 and counts[0, 1, 1] == 1 and counts[1, 28, 2] == 1
    assert int(counts.sum()) == 4                                    # steps 577.. silent
    longSpikes = torch.zeros(1, 700, 1, dtype = torch.uint8)
    longSpikes[0, 639, 0] = longSpikes[0, 640, 0] = 1                # step 640 is past the windows
    assert int(encode.windowCounts(longSpikes)[0, 31, 0]) == 1 and int(encode.windowCounts(longSpikes).sum()) == 1


def testInputActivity(normalisedBeats, authorsCode):
    """3.4: A_in"""
    beats = normalisedBeats[0]
    spikes = encode.encode(authorsCode, beats, "multi", CPU)
    expected = float(spikes[10:40].sum()) / (30 * 577)
    assert encode.inputActivity(authorsCode, beats, numpy.arange(10, 40), "multi", CPU, 7, ("k",)) == pytest.approx(
        expected,
        rel = 1e-12
    )


# ---------------------------------------------------------------- 3.5 the stream encoder
def testStreamEqualsPerBeatInsideSegments(heartbeatData, authorsCode):
    """3.5: inside each beat's segment the stream's spikes are the per-beat spikes, bit for bit (after the segment's
    first step, where the per-beat encoder has no previous sample); silent after the record's end; nothing at the
    record's first sample."""
    beats = heartbeatData.beatsOfSet["DS2"]
    percentiles = normalisation.robustPercentiles(authorsCode, heartbeatData.beatsOfSet["DS1"]["segments"]["morph"])
    records = list(config.DS2)
    signals = [
        normalisation.normalise(
            authorsCode,
            heartbeatData.filteredSignals["morph"][record],
            "robust",
            percentiles
        ) for record in records
    ]
    rows = numpy.arange(0, len(beats["label"]), 7)
    streamEncoder = StreamEncoder(
        signals,
        [records.index(record) for record in beats["record"][rows]],
        beats["rPeak"][rows] - 288,
        CPU
    )
    streamSpikes = streamEncoder(0, 577)
    streamSpikes[:, 0] = 0
    perBeatSpikes = encode.encode(
        authorsCode,
        normalisation.normalise(authorsCode, beats["segments"]["morph"][rows], "robust", percentiles),
        "multi",
        CPU
    )
    assert torch.equal(streamSpikes, perBeatSpikes)
    sampleCount = len(signals[0])
    afterEnd = StreamEncoder(signals[:1], [0], [sampleCount - 100], CPU)(0, 800)
    assert int(afterEnd[:, 100:].sum()) == 0 and int(afterEnd[:, :100].sum()) > 0
    atStart = StreamEncoder(signals[:1], [0], [0], CPU)(0, 10)
    assert int(atStart[:, 0].sum()) == 0
    whole = StreamEncoder(signals[:1], [0], [0], CPU)(0, 400)
    assert torch.equal(whole[:, 100:400], StreamEncoder(signals[:1], [0], [0], CPU)(100, 400))


# ---------------------------------------------------------------- 3.6 readout
def testReadoutSettings(monkeypatch):
    """Table 3.6: SGD, hinge or log loss, L2 alpha 1e-4, averaged, 15 epochs of batches of 4096 in a fresh order each
    epoch, class weights balanced ^ 0.6, the scaler fitted on the training rows only."""
    generator = numpy.random.default_rng(0)
    rowCount = 9000
    labels = generator.choice(3, rowCount, p = [0.9, 0.04, 0.06])
    counts = generator.integers(0, 5, (rowCount + 500, 30)).astype(numpy.uint8)
    counts[:rowCount][labels == 1, :3] += 6
    trainingRows = numpy.arange(rowCount)
    preparedFeatures = PreparedFeatures(counts, trainingRows)
    numpy.testing.assert_allclose(preparedFeatures.scaler.mean_, (counts[:rowCount] / 20.0).mean(0), rtol = 1e-6)
    batchSizes = []
    originalPartialFit = sklearn.linear_model.SGDClassifier.partial_fit

    def spy(self, features, batchLabels, classes = None, sample_weight = None):
        batchSizes.append(len(features))
        return originalPartialFit(self, features, batchLabels, classes = classes, sample_weight = sample_weight)
    monkeypatch.setattr(sklearn.linear_model.SGDClassifier, "partial_fit", spy)
    for loss in ("hinge", "log_loss"):
        batchSizes.clear()
        classifier = readout.fit(preparedFeatures, labels, loss, 2026)
        parameters = classifier.get_params()
        assert (
            parameters["loss"],
            parameters["penalty"],
            parameters["alpha"],
            parameters["average"],
            parameters["random_state"],
            parameters["learning_rate"]
        ) == (loss, "l2", 1e-4, True, 2026, "optimal")
        balanced = rowCount / (3 * numpy.bincount(labels))
        assert classifier.class_weight == pytest.approx({label: balanced[label] ** 0.6 for label in range(3)})
        assert batchSizes == [4096, 4096, 808] * 15
        predictions, scores = readout.predict(
            preparedFeatures,
            classifier,
            counts,
            numpy.arange(rowCount, rowCount + 500)
        )
        numpy.testing.assert_array_equal(predictions, scores.argmax(1))
    assert readout.shuffleSeedOf("cv-r2f3") == 2026 + 23 and readout.shuffleSeedOf("DS1") == 2026


def testMetrics():
    """4.1.1"""
    labels = numpy.array([0] * 6 + [1] * 3 + [2] * 3)
    predictions = numpy.array([0, 0, 0, 0, 1, 2, 1, 1, 0, 2, 2, 1])
    measures = readout.metrics(labels, predictions)
    truePositives, falsePositives, falseNegatives = 2, 2, 1          # SVEB
    assert measures["recall_SVEB"] == pytest.approx(truePositives / (truePositives + falseNegatives))
    assert measures["precision_SVEB"] == pytest.approx(truePositives / (truePositives + falsePositives))
    assert measures["f1_SVEB"] == pytest.approx(2 * truePositives / (2 * truePositives + falsePositives + falseNegatives))
    assert measures["macro_f1"] == pytest.approx(numpy.mean([measures["f1_N"], measures["f1_SVEB"], measures["f1_VEB"]]))
    assert measures["confusion_matrix"][1] == [1, 2, 0]
