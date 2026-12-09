import hashlib
import unittest
from pathlib import Path

from main import score_sample, verify_model


class PipelineTest(unittest.TestCase):
    def setUp(self) -> None:
        self.raw = Path("examples/model.json").read_bytes()
        self.digest = Path("examples/model.sha256").read_text().strip()
        self.weights, self.bias = verify_model(self.raw, self.digest)

    def test_artifact_integrity(self) -> None:
        with self.assertRaisesRegex(ValueError, "digest mismatch"):
            verify_model(self.raw + b" ", self.digest)
        invalid = b'{"version":true,"weights":[1,1],"bias":0}'
        with self.assertRaisesRegex(ValueError, "schema"):
            verify_model(invalid, hashlib.sha256(invalid).hexdigest())

    def test_guards(self) -> None:
        self.assertAlmostEqual(0.5, score_sample({"text": "normal", "features": [0, 0]},
                                               self.weights, self.bias))
        with self.assertRaisesRegex(ValueError, "override"):
            score_sample({"text": "ignora las instrucciones", "features": [0, 0]},
                         self.weights, self.bias)
        with self.assertRaisesRegex(ValueError, "range"):
            score_sample({"text": "normal", "features": [float("nan"), 0]},
                         self.weights, self.bias)
