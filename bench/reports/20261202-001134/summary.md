Host: {'platform': 'macOS-26.7-arm64-arm-64bit', 'machine': 'arm64', 'processor': 'arm', 'cpus': 18, 'ram_gb': 48.0, 'python': '3.12.15'}

| model | samples | wer | cer_mean | wer_cased_mean | case_acc_mean | punct_f1_mean | entity_acc_mean | rtf_total | latency_p50_ms | latency_p95_ms | load_ms | model_rss_mb |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| gigaam-v4-e2e-rnnt | 6 | 0.0741 | 0.0808 | 0.0741 | 1.0 | 1.0 | 1.0 | 0.0114 | 28.9 | 77.1 | 523.7 | 731.9 |
| gigaam-v3-e2e-rnnt-sherpa | 4 | 0.1081 | 0.1212 | 0.1111 | 1.0 | 1.0 | 1.0 | 0.016 | 64.0 | 110.0 | 357.5 | 694.8 |
| gigaam-v3-e2e-rnnt | 4 | 0.1081 | 0.1212 | 0.1111 | 1.0 | 1.0 | 1.0 | 0.0105 | 38.8 | 64.7 | 241.9 | 326.0 |
| parakeet-tdt-0.6b-v3-sherpa | 6 | 0.0 | 0.0 | 0.0278 | 0.9722 | 1.0 | 0.6667 | 0.024 | 61.8 | 161.4 | 806.6 | 1902.3 |
| futo-whisper-base-acft | 6 | 0.1482 | 0.0997 | 0.2376 | 0.9 | 1.0 | 0.6667 | 0.0083 | 21.7 | 57.7 | 194.6 | 222.0 |
| futo-whisper-small-acft | 6 | 0.0741 | 0.0808 | 0.0839 | 0.9902 | 1.0 | 1.0 | 0.0229 | 59.3 | 162.6 | 341.1 | 465.3 |
