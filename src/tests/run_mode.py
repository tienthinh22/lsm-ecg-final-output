#!/usr/bin/env python3
"""Run a session without Jupyter (the same as the notebook's run cell), e.g. for BENCHMARK or a long FULL run:

    python tests/run_mode.py --mode BENCHMARK --input ~/lsm_ecg/mitdb-1.0.0/mit-bih-arrhythmia-database-1.0.0 \\
        --work ~/lsm_ecg/output_rebuild [--gpus all] [--share ALL] [--self-test] [--set SMOKE_SECONDS=60]
"""
import argparse
import ast
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from lsm_ecg.session import session          # noqa: E402  (found through the path above)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", required = True, choices = ["SMOKE", "BENCHMARK", "FULL"])
    parser.add_argument("--input", required = True)
    parser.add_argument("--work", required = True)
    parser.add_argument("--gpus", default = "ALL", help = '"ALL", "CPUn", or a Python list, e.g. "[0, 1]"')
    parser.add_argument("--share", default = "ALL")
    parser.add_argument("--self-test", dest = "selfTest", action = "store_true")
    parser.add_argument(
        "--set",
        dest = "settings",
        action = "append",
        default = [],
        help = "another setting, e.g. --set SMOKE_SECONDS=60"
    )
    arguments = parser.parse_args()
    constants = {
        "INPUT_DIRECTORY": arguments.input,
        "WORK_DIRECTORY": arguments.work,
        "MODE": arguments.mode,
        "SHARE": arguments.share,
        "SELF_TEST": arguments.selfTest,
        "GPU": arguments.gpus if arguments.gpus in (
            "ALL",
        ) or arguments.gpus.startswith("CPU") else ast.literal_eval(arguments.gpus)
    }
    for assignment in arguments.settings:
        name, value = assignment.split("=", 1)
        constants[name] = ast.literal_eval(value)
    session.run(constants)


if __name__ == "__main__":
    main()
