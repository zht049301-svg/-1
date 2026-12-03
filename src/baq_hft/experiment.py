"""Minimal pre-registration registry for research experiments."""

from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass
from pathlib import Path


@dataclass(frozen=True)
class ExperimentSpec:
    experiment_id: str
    version: str
    hypothesis: str
    feature_spec: str
    label_spec: str
    data_version: str
    split_spec: str
    cost_model: str
    execution_model: str
    kill_criteria: str
    status: str = "REGISTERED"

    def digest(self) -> str:
        raw = json.dumps(asdict(self), sort_keys=True, ensure_ascii=False)
        return hashlib.sha256(raw.encode("utf-8")).hexdigest().upper()


class ExperimentRegistry:
    def __init__(self, path: Path) -> None:
        self.path = Path(path)

    def entries(self) -> list[dict]:
        if not self.path.exists():
            return []
        return [
            json.loads(line)
            for line in self.path.read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]

    def register(self, spec: ExperimentSpec) -> bool:
        if any(
            item.get("spec", {}).get("experiment_id") == spec.experiment_id
            for item in self.entries()
        ):
            return False
        self.path.parent.mkdir(parents=True, exist_ok=True)
        record = {"spec": asdict(spec), "digest": spec.digest()}
        with self.path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(record, ensure_ascii=False) + "\n")
        return True

    def verify(self) -> list[str]:
        issues = []
        seen = set()
        for record in self.entries():
            spec = record.get("spec", {})
            experiment_id = spec.get("experiment_id")
            if not experiment_id:
                issues.append("missing experiment_id")
            elif experiment_id in seen:
                issues.append(f"duplicate experiment_id: {experiment_id}")
            seen.add(experiment_id)
            if record.get("digest") != ExperimentSpec(**spec).digest():
                issues.append(f"digest mismatch: {experiment_id}")
        return issues
