# Benchmark

Device: NVIDIA GeForce RTX 3090; 300 s of every record.

| liquid | beats | stacked differ | chunked differ | plain s | stacked s | chunked s |
|---|---|---|---|---|---|---|
| paper | 49458 | 0 | 0 | 30.3 | 10.5 | 6.9 |
| maass | 49458 | 0 | 0 | 697.9 | 464.7 | 258.1 |

Choice (STACK_SEEDS / CHUNK_RECORDS = "auto"): stacking {'paper': True, 'maass': True}, chunking {'paper': False, 'maass': True}.

Projected FULL (simulation): 1 GPU(s) 35.8 h, 2 GPU(s) 17.9 h, 3 GPU(s) 11.9 h, 4 GPU(s) 8.9 h, 5 GPU(s) 7.2 h, 6 GPU(s) 6.0 h, 7 GPU(s) 5.1 h, 8 GPU(s) 4.5 h
