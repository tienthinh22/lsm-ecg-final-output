"""The whole session in SMOKE mode on tiny mock data, on the CPU, in this process (no notebook): every job, the
checks, the benchmark and the export, then the comparator's smoke check on the output. A quick check of the wiring;
the real end-to-end test is compare_notebooks.py on a GPU.

    python tests/e2e_cpu.py [ROOT] [RECORD_SECONDS] [workers]"""
import os
import shutil
import sys
import time

TESTS_DIRECTORY = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(TESTS_DIRECTORY))
sys.path.insert(0, TESTS_DIRECTORY)

import compare_notebooks                    # noqa: E402  (found through the path above)
from lsm_ecg.session import session          # noqa: E402

root = sys.argv[1] if len(sys.argv) > 1 else "/tmp/e2e"
recordSeconds = float(sys.argv[2]) if len(sys.argv) > 2 else 16.0
gpus = "CPU2" if len(sys.argv) > 3 and sys.argv[3] == "workers" else "ALL"   # "CPU2": two CPU worker processes
dataDirectory = os.path.join(root, "mock")
if not os.path.exists(os.path.join(dataDirectory, "234.atr")):
    compare_notebooks.makeMockMITBIH(dataDirectory, recordSeconds)
shutil.rmtree(os.path.join(root, "out_smoke"), ignore_errors = True)
os.environ.setdefault("LSM_AUTHORS_REPOSITORY", "/home/claude/ext/authors_repo")
startTime = time.time()
session.run(
    {
        "INPUT_DIRECTORY": dataDirectory,
        "WORK_DIRECTORY": os.path.join(root, "out"),
        "SCRATCH_DIRECTORY": None,
        "MODE": "SMOKE",
        "SELF_TEST": True,
        "SHARE": "ALL",
        "GPU": gpus,
        "SMOKE_SECONDS": recordSeconds - 4,
        "STACK_SEEDS": True,
        "CHUNK_RECORDS": True,
        "STREAM_CONFIGURATIONS": (11,),
        "SMOKE_PER_BEAT_CONFIGURATIONS": (11,),
        "FIT_THREAD_COUNT": 2
    }
)
result = compare_notebooks.smokeCheck(os.path.join(root, "out_smoke"))
print(
    f"\nE2E {'PASSED' if result['passed'] else 'FAILED'} in {time.time() - startTime:.0f} s: {result['problems']}\n"
    f"{result['counts']}"
)
sys.exit(0 if result["passed"] else 1)
