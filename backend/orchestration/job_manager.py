"""In-memory idempotent job manager for local development and testing."""

from __future__ import annotations

import hashlib
import json
import uuid
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from typing import Dict, List, Optional

from backend.orchestration.workflow_state import WorkflowState


@dataclass
class JobRecord:
    job_id: str
    idempotency_key: str
    state: WorkflowState
    created_at: str
    updated_at: str
    logs: List[str] = field(default_factory=list)
    error: Optional[str] = None


class JobManager:
    def __init__(self) -> None:
        self._jobs: Dict[str, JobRecord] = {}
        self._by_key: Dict[str, str] = {}

    @staticmethod
    def compute_key(payload: Dict[str, object]) -> str:
        raw = json.dumps(payload, sort_keys=True, default=str).encode("utf-8")
        return hashlib.sha256(raw).hexdigest()[:16]

    def create_or_get(self, payload: Dict[str, object]) -> JobRecord:
        key = self.compute_key(payload)
        if key in self._by_key:
            return self._jobs[self._by_key[key]]
        now = datetime.now(timezone.utc).isoformat()
        job = JobRecord(
            job_id=str(uuid.uuid4()),
            idempotency_key=key,
            state=WorkflowState.RECEIVED,
            created_at=now,
            updated_at=now,
            logs=["Job received."],
        )
        self._jobs[job.job_id] = job
        self._by_key[key] = job.job_id
        return job

    def transition(self, job_id: str, new_state: WorkflowState, note: str = "") -> JobRecord:
        job = self._jobs[job_id]
        job.state = new_state
        job.updated_at = datetime.now(timezone.utc).isoformat()
        if note:
            job.logs.append(note)
        return job

    def to_dict(self, job_id: str) -> Dict[str, object]:
        d = asdict(self._jobs[job_id])
        d["state"] = self._jobs[job_id].state.value
        return d
