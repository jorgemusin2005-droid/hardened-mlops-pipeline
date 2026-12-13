# Hardened MLOps Pipeline

[![DevSecOps CI](https://github.com/jorgemusin2005-droid/hardened-mlops-pipeline/actions/workflows/devsecops.yml/badge.svg?branch=main)](https://github.com/jorgemusin2005-droid/hardened-mlops-pipeline/actions/workflows/devsecops.yml)

A small offline inference demo that validates a model artifact and input records before scoring. The example uses a linear model stored as JSON and returns a machine-readable count of scored and rejected samples.

![Formatted sample report with one scored record and two rejected records](docs/screenshots/mlops.jpg)

*Visual summary of the CLI output for `examples/samples.jsonl` and `examples/clean.jsonl`. The mixed batch intentionally includes two invalid records. The tool writes JSON results and rejection events.*

## Architecture

```mermaid
flowchart LR
    Model["Model JSON and expected SHA-256"] --> Validate["Checksum and schema checks"]
    Input["JSONL sample batch"] --> Gate["Input validation"]
    Validate --> Score["Offline linear inference"]
    Gate -->|Accepted| Score
    Gate -->|Rejected| Summary["JSON summary"]
    Score --> Summary
```

**Stack** · Python standard library, unittest, a non-root Python container, GHCR and GitHub Actions. CI includes Ruff, strict mypy, unit tests, Bandit and Trivy.

## Quickstart

Run the published image with the clean synthetic batch:

```sh
docker run --rm --network none --read-only --cap-drop ALL --security-opt no-new-privileges ghcr.io/jorgemusin2005-droid/hardened-mlops-pipeline:v1.0.0 --input examples/clean.jsonl
```

To compare the clean and mixed batches locally using Python 3.13:

```sh
git clone https://github.com/jorgemusin2005-droid/hardened-mlops-pipeline.git
cd hardened-mlops-pipeline
python -m unittest discover -s tests -v
python main.py --input examples/clean.jsonl
python main.py --input examples/samples.jsonl
```

The mixed fixture prints a summary with `"scored": 1` and `"rejected": 2` and exits with status `1`. Status `0` means the batch was accepted. Status `2` indicates a model or batch validation error before inference.

## Demo and verification

- [Compare the clean fixture](examples/clean.jsonl) with [the mixed fixture](examples/samples.jsonl).
- [Inspect CI](https://github.com/jorgemusin2005-droid/hardened-mlops-pipeline/actions/runs/48353558420) and [open the v1.0.0 release](https://github.com/jorgemusin2005-droid/hardened-mlops-pipeline/releases/tag/v1.0.0).
- The repository pairs the sample model with its expected digest for repeatable runs. A deployed system would obtain that digest from an independently trusted source. The text checks cover a small set of heuristics and the synthetic results describe only these fixtures.
