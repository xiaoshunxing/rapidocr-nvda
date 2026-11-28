# Benchmarks

These numbers are indicative, not a guarantee. They were measured on one
machine with NVDA 2026.3.1, Windows 11, a 720×220 mixed Chinese/English image,
and the PP-OCRv6 model family.

| Model | CPU | DirectML |
|---|---|---|
| tiny (bundled) | ~337 ms | ~412 ms |
| v6 small | ~821 ms | ~485 ms |
| v6 medium | ~1865 ms | ~489 ms |
| v5 server | ~2213 ms | ~982 ms |

Test machine: AMD RX 9060 XT (DX12), 64-bit Windows. Results vary with CPU, GPU,
driver, image size, and the selected provider.

Practical guidance:

- tiny: use CPU; DirectML transfer overhead can make it slower.
- small/medium/server: DirectML is usually faster.
- The first recognition after startup includes model loading; preload on startup
  if latency matters.
- If DirectML is unavailable, the engine falls back to CPU and records the
  reason in diagnostics.

[![](https://img.shields.io/badge/powered_by-dsh-4D6BFE?style=flat-square&logo=deepseek&logoColor=white)](https://github.com/deepseek-ai/deepseek-harness)
