# Konkur Eval

Konkur Eval is a reproducible benchmark runner and leaderboard toolkit for evaluating language and multimodal models on Persian-language benchmarks. It uses an OpenAI-compatible API, resumes interrupted evaluations from per-model result files, and publishes both overall and text-only scores.

It now hosts **three benchmarks**:

| Benchmark | Dataset | What it measures | Directory |
|---|---|---|---|
| Konkur 1404 | 2,137 MCQs from the 2025 Iranian university entrance exam (10 sessions, text + multimodal) | Knowledge & reasoning | `benchmark/`, `benchmark_results/` |
| ParsiEval | 364 Persian multiple-choice questions (history, literature, general knowledge, science) | Language understanding | `parsi-eval/` |
| Persian Fluency Bench | 30 judge-scored cases: 10 everyday domains × casual/formal registers | Register awareness, naturalness, anti-translationese | `persian-fluency-bench/` |

## What is included

- A resumable benchmark runner for OpenAI-compatible providers.
- Per-exam JSON Lines result artifacts grouped by model.
- Text-only and full-dataset accuracy aggregation.
- A Gradio leaderboard for subject-matter performance.
- Separate Gradio leaderboards for Persian linguistic fluency (`hf_space_linguistic/`).
- ParsiEval runner + result plots (`parsi-eval/run_eval.py`, `plots/`).
- Fluency subject/judge harness over OpenAI-compatible providers (`persian-fluency-bench/linguistic_fluency/`).

## Repository layout

```text
konkur-eval/
|-- benchmark/                 # Main Konkur evaluation runner
|   `-- konkur_bench.py
|-- benchmark_results/         # Versioned Konkur results, grouped by model
|-- parsi-eval/                # ParsiEval benchmark: runner, datasets, results, plots
|-- persian-fluency-bench/     # Fluency/register benchmark: cases, subject/judge runners, leaderboard notes
|-- docs/                      # Extended workflow and provider notes
|-- hf_space/                  # Konkur benchmark leaderboard Space
|-- hf_space_linguistic/       # Persian linguistic leaderboard Space
```

## Secrets

Never commit `.env`. Copy `.env.example` and fill in provider keys locally.
