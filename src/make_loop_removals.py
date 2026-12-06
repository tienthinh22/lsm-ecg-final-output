"""Makes lsm_ecg/liquids/loop_removals.json: for each parent liquid of the controls B2, P2, M2 and Q2 (3.7), the
exact minimum set of internal synapses whose removal leaves no loop. The parents are Maass's network of each seed
(the same at any number of input channels, so M1's and Q1's) and the liquid of [1] of each seed with the 200 input
channels of the multi-threshold encoding (the same at any input size A_in, so every split's B1 and P1).

Run from src, with the authors' repository at its pinned commit:  python make_loop_removals.py <authors repository>"""
import json
import re
import sys

from lsm_ecg.config import config
from lsm_ecg.environment.authors_code import AuthorsCode
from lsm_ecg.liquids import construction, loops


def entryOf(liquid, name, seed, inputChannels):
    """(fingerprint, entry) of one parent liquid, with its exact minimum removal."""
    keep = loops.minimumLoopFreeSynapses(liquid.neuronCount, liquid.presynapticNeurons, liquid.postsynapticNeurons)
    removed = sorted(zip(liquid.presynapticNeurons[~keep].tolist(), liquid.postsynapticNeurons[~keep].tolist()))
    fingerprint = loops.synapseFingerprint(liquid.neuronCount, liquid.presynapticNeurons, liquid.postsynapticNeurons)
    entry = {
        "liquid": name,
        "seed": int(seed),
        "input_channels": inputChannels,
        "neurons": int(liquid.neuronCount),
        "synapses": int(liquid.synapseCount),
        "removed_count": len(removed),
        "removed": [list(pair) for pair in removed]
    }
    return fingerprint, entry


def main(authorsRepository):
    authorsCode = AuthorsCode(authorsRepository)
    removals = {}
    for seed in config.LIQUID_SEEDS:
        parents = (
            ("maass", construction.maassLiquid(seed), "any"),
            (
                "paper",
                construction.paperLiquid(authorsCode, config.MULTITHRESHOLD_LEVELS, 1.0, seed),
                config.MULTITHRESHOLD_LEVELS
            )
        )
        for name, liquid, inputChannels in parents:
            fingerprint, entry = entryOf(liquid, name, seed, inputChannels)
            removals[fingerprint] = entry
            print(f"{name} seed {seed}: {entry['removed_count']} of {entry['synapses']} synapses removed ({fingerprint})")
    text = json.dumps(removals, indent = 1, sort_keys = True)
    text = re.sub(r"\[\s+(\d+),\s+(\d+)\s+\]", r"[\1, \2]", text)          # one (pre, post) pair per line
    with open(loops.STORED_REMOVALS_PATH, "w") as file:
        file.write(text + "\n")
    print(f"written {loops.STORED_REMOVALS_PATH}")


if __name__ == "__main__":
    main(sys.argv[1])
