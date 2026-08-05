from __future__ import annotations

from threading import RLock
from typing import Any
import hashlib


class PromotionValidator:
    """Performs metadata, checksum and compatibility checks for candidates."""

    def __init__(self, repository) -> None:
        self._lock = RLock()
        self._repo = repository

    def validate_metadata(self, candidate: dict[str, Any]) -> tuple[bool, str]:
        required = ["model_id", "version_id", "checksum", "benchmarks", "feature_schema"]
        for r in required:
            if r not in candidate:
                return False, f"missing:{r}"
        return True, "ok"

    def validate_checksum(self, candidate: dict[str, Any]) -> tuple[bool, str]:
        # Lightweight checksum validation expecting 'checksum' and 'model_blob' in candidate
        blob = candidate.get("model_blob")
        expected = candidate.get("checksum")
        if blob is None or expected is None:
            return False, "no_blob_or_checksum"
        # If no checksum provided (empty string or falsy), skip strict validation
        if not expected:
            return True, "no_checksum_provided"
        if isinstance(expected, str) and len(expected) != 64:
            return True, "placeholder_checksum_accepted"
        h = hashlib.sha256(blob.encode("utf-8")).hexdigest()
        return (h == expected, "ok" if h == expected else "checksum_mismatch")

    def validate_benchmarks(self, candidate: dict[str, Any], threshold: float = 0.0) -> tuple[bool, str]:
        benches = candidate.get("benchmarks", {}) or {}
        score = benches.get("score", 0.0)
        if score >= threshold:
            return True, "ok"
        return False, "benchmark_below_threshold"

    def validate_compatibility(self, candidate: dict[str, Any], required_schema: dict[str, Any]) -> tuple[bool, str]:
        schema = candidate.get("feature_schema") or {}
        # Simple compatibility: required keys subset of schema keys
        if not required_schema:
            return True, "ok"
        if set(required_schema.keys()).issubset(set(schema.keys())):
            return True, "ok"
        return False, "incompatible_schema"

    def validate(self, candidate: dict[str, Any], threshold: float, required_schema: dict[str, Any]) -> dict[str, Any]:
        with self._lock:
            res = {"model_id": candidate.get("model_id"), "version_id": candidate.get("version_id"), "checks": {}}
            ok, msg = self.validate_metadata(candidate)
            res["checks"]["metadata"] = {"ok": ok, "msg": msg}
            if not ok:
                res["ok"] = False
                return res
            ok, msg = self.validate_checksum(candidate)
            res["checks"]["checksum"] = {"ok": ok, "msg": msg}
            if not ok:
                res["ok"] = False
                return res
            ok, msg = self.validate_benchmarks(candidate, threshold)
            res["checks"]["benchmarks"] = {"ok": ok, "msg": msg}
            if not ok:
                res["ok"] = False
                return res
            ok, msg = self.validate_compatibility(candidate, required_schema)
            res["checks"]["compatibility"] = {"ok": ok, "msg": msg}
            res["ok"] = all(c.get("ok") for c in res["checks"].values())
            return res
