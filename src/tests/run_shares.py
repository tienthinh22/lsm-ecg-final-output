#!/usr/bin/env python3
"""Several machines on mock data, on this one: SMOKE with SHARE "1/2" and "2/2" in two folders, each merged with the
other's, run again (stage 2), merged again; the result must be the whole plan, done, with every output a single run
has. Then the comparator's smoke check on both folders.

    python tests/run_shares.py --dir ~/shares_test [--gpus "[0]"]
"""
import argparse
import ast
import os
import shutil
import sys

TESTS_DIRECTORY = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(TESTS_DIRECTORY))
sys.path.insert(0, TESTS_DIRECTORY)

import compare_notebooks                    # noqa: E402  (found through the path above)
from lsm_ecg.session import session          # noqa: E402


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dir", dest = "directory", default = "shares_test")
    parser.add_argument("--gpus", default = "ALL")
    parser.add_argument("--record-seconds", dest = "recordSeconds", type = float, default = 90.0)
    parser.add_argument("--smoke-seconds", dest = "smokeSeconds", type = int, default = 40)
    arguments = parser.parse_args()
    root = os.path.abspath(arguments.directory)
    dataDirectory = os.path.join(root, "mock_mitbih")
    if not os.path.exists(os.path.join(dataDirectory, "234.atr")):
        compare_notebooks.makeMockMITBIH(dataDirectory, arguments.recordSeconds)
    workDirectoryOfMachine = {machine: os.path.join(root, f"machine{machine}") for machine in (1, 2)}
    for workDirectory in workDirectoryOfMachine.values():
        shutil.rmtree(workDirectory + "_smoke", ignore_errors = True)
    gpus = arguments.gpus if arguments.gpus == "ALL" or arguments.gpus.startswith("CPU") else ast.literal_eval(arguments.gpus)
    baseConstants = {
        "INPUT_DIRECTORY": dataDirectory,
        "MODE": "SMOKE",
        "SELF_TEST": False,
        "GPU": gpus,
        "SMOKE_SECONDS": arguments.smokeSeconds,
        "STACK_SEEDS": True,
        "CHUNK_RECORDS": True
    }

    def runMachine(machine, **extraConstants):
        return session.run(
            {
                **baseConstants,
                "WORK_DIRECTORY": workDirectoryOfMachine[machine],
                "SHARE": f"{machine}/2",
                **extraConstants
            }
        )
    for roundNumber in (1, 2, 3):               # run, merge both ways; stage 2 needs the merged picks; a last round
        for machine in (1, 2):
            print(f"\n===== round {roundNumber}: machine {machine} runs share {machine}/2 =====", flush = True)
            runMachine(machine)
        for machine in (1, 2):
            print(f"\n===== round {roundNumber}: machine {machine} merges the other's folder =====", flush = True)
            runMachine(
                machine,
                MERGE_DIRECTORIES = [workDirectoryOfMachine[3 - machine] + "_smoke"],
                MERGE_STATES = True
            )
    results = [
        compare_notebooks.smokeCheck(workDirectory + "_smoke") for workDirectory in workDirectoryOfMachine.values()
    ]
    for machine, result in zip((1, 2), results):
        print(
            f"machine {machine}: {'complete' if result['passed'] else 'NOT complete'} {result['problems']} "
            f"{result['counts']}"
        )
    sys.exit(0 if all(result["passed"] for result in results) else 1)


if __name__ == "__main__":
    main()
