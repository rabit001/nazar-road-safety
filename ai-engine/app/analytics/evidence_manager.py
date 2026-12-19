from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass(slots=True)
class EvidenceReference:
    """Lightweight reference to a frame without copying video files."""

    frame_index: int
    timestamp: float | None
    frame_path: str | None
    exists: bool
    note: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "frame_index": self.frame_index,
            "timestamp": self.timestamp,
            "frame_path": self.frame_path,
            "exists": self.exists,
            "note": self.note,
        }


class EvidenceManager:
    """Stores lightweight frame evidence references per risk event."""

    def __init__(self, max_references_per_event: int = 20) -> None:
        if max_references_per_event <= 0:
            raise ValueError("max_references_per_event must be greater than zero")
        self.max_references_per_event = max_references_per_event
        self._references: dict[str, list[EvidenceReference]] = {}

    def record(
        self,
        event_id: str,
        frame_index: int,
        timestamp: float | None = None,
        frame_path: str | None = None,
    ) -> EvidenceReference:
        if frame_index < 0:
            raise ValueError("frame_index must be non-negative")

        exists = False
        note: str | None = None
        if frame_path is None:
            note = "no_frame_path_provided"
        else:
            path = Path(frame_path)
            exists = path.exists() and path.is_file()
            if not exists:
                note = "frame_file_missing"

        ref = EvidenceReference(
            frame_index=frame_index,
            timestamp=timestamp,
            frame_path=frame_path,
            exists=exists,
            note=note,
        )
        refs = self._references.setdefault(event_id, [])
        refs.append(ref)
        if len(refs) > self.max_references_per_event:
            self._references[event_id] = refs[-self.max_references_per_event :]
        return ref

    def get_references(self, event_id: str) -> list[EvidenceReference]:
        return list(self._references.get(event_id, []))

    def remove_event(self, event_id: str) -> None:
        self._references.pop(event_id, None)

    def clear(self) -> None:
        self._references.clear()
