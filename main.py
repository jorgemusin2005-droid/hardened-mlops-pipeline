"""Verify a JSON model, screen incoming samples, and run offline inference."""
from __future__ import annotations

import argparse
import hashlib
import hmac
import json
import logging
import math
import re
import unicodedata
from pathlib import Path

OVERRIDE = re.compile(
    r"\b(ignore|disregard|olvida|ignora)\b.{0,80}"
    r"\b(instructions?|instrucciones|system prompt)\b"
)
MAX_BYTES = 65_536
LOGGER = logging.getLogger("mlops")


def read_bounded(path: Path) -> bytes:
    with path.open("rb") as stream:
        raw = stream.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError("input exceeds size budget")
    return raw


def vector(value: object, limit: float) -> tuple[float, float]:
    if not isinstance(value, list) or len(value) != 2:
        raise ValueError("expected two numeric features")
    numbers = []
    for item in value:
        if type(item) not in (float, int) or not -limit <= item <= limit:
            raise ValueError("feature outside the accepted range")
        numbers.append(float(item))
    return numbers[0], numbers[1]


def verify_model(raw: bytes, trusted_digest: str) -> tuple[tuple[float, float], float]:
    if not re.fullmatch(r"[a-f0-9]{64}", trusted_digest):
        raise ValueError("invalid expected digest")
    if not hmac.compare_digest(hashlib.sha256(raw).hexdigest(), trusted_digest):
        raise ValueError("model digest mismatch")
    entry = json.loads(raw)
    if (not isinstance(entry, dict) or set(entry) != {"version", "weights", "bias"}
            or type(entry["version"]) is not int or entry["version"] != 1):
        raise ValueError("unsupported model schema")
    return vector(entry["weights"], 10), vector([entry["bias"], 0], 10)[0]


def score_sample(entry: object, weights: tuple[float, float], bias: float) -> float:
    if not isinstance(entry, dict) or set(entry) != {"text", "features"}:
        raise ValueError("invalid sample schema")
    prompt = entry["text"]
    if not isinstance(prompt, str) or len(prompt) > 1024:
        raise ValueError("invalid text")
    normalized = " ".join(unicodedata.normalize("NFKC", prompt).casefold().split())
    if OVERRIDE.search(normalized):
        raise ValueError("possible instruction override")
    x, y = vector(entry["features"], 5)
    logit = x * weights[0] + y * weights[1] + bias
    return 1 / (1 + math.exp(-logit))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", type=Path, default=Path("examples/model.json"))
    parser.add_argument("--digest", type=Path, default=Path("examples/model.sha256"))
    parser.add_argument("--input", type=Path, default=Path("examples/samples.jsonl"))
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    try:
        model = verify_model(read_bounded(args.model), read_bounded(args.digest).decode().strip())
        lines = read_bounded(args.input).decode("utf-8").splitlines()
    except (OSError, ValueError, RecursionError):
        LOGGER.error(json.dumps({"event": "artifact_or_batch_rejected"}))
        return 2

    quarantined = 0
    for index, line in enumerate(lines, start=1):
        try:
            probability = score_sample(json.loads(line), *model)
        except (ValueError, RecursionError):
            quarantined += 1
            LOGGER.warning(json.dumps({"event": "sample_rejected", "line": index}))
            continue
        print(json.dumps({"line": index, "probability": round(probability, 4)}))
    print(json.dumps({"scored": len(lines) - quarantined, "rejected": quarantined}))
    return 1 if quarantined else 0


if __name__ == "__main__":
    raise SystemExit(main())
