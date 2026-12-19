"""Plain data classes for the museum entities (no data-structure logic here)."""

from dataclasses import dataclass, field, asdict, fields
from datetime import datetime

DATE_FMT = "%Y-%m-%d %H:%M"


def now_str():
    return datetime.now().strftime(DATE_FMT)


# Where an artifact physically is
LOC_GALLERY = "Gallery"
LOC_STORAGE = "Storage"

# Physical condition of an artifact (changed by the restoration module)
COND_GOOD = "Good"
COND_PENDING = "Pending Restoration"
COND_UNDER = "Under Restoration"

# Restoration request status
REQ_PENDING = "Pending"
REQ_IN_PROGRESS = "In Progress"
REQ_COMPLETED = "Completed"

TICKET_TYPES = ("Adult", "Student", "Child", "Foreign Visitor")


class Serializable:
    """to_dict / from_dict for saving to JSON."""

    def to_dict(self):
        return asdict(self)

    @classmethod
    def from_dict(cls, data):
        allowed = {f.name for f in fields(cls)}
        return cls(**{k: v for k, v in data.items() if k in allowed})

    def copy(self):
        return self.from_dict(self.to_dict())


@dataclass
class Artifact(Serializable):
    id: str
    name: str
    era: str
    category: str
    material: str
    description: str = ""
    image: str = ""
    location: str = LOC_STORAGE
    gallery_index: int = None
    gallery_row: int = None
    gallery_col: int = None
    storage_slot: int = None
    condition: str = COND_GOOD
    date_added: str = field(default_factory=now_str)


@dataclass
class Gallery(Serializable):
    name: str
    theme: str
    rows: int
    cols: int

    @property
    def capacity(self):
        return self.rows * self.cols


@dataclass
class Visitor(Serializable):
    id: str
    name: str
    ticket_type: str
    phone: str = ""
    arrived_at: str = field(default_factory=now_str)
    admitted_at: str = None


@dataclass
class RestorationRequest(Serializable):
    id: str
    artifact_id: str
    artifact_name: str
    issue: str
    status: str = REQ_PENDING
    requested_at: str = field(default_factory=now_str)
    started_at: str = None
    completed_at: str = None


@dataclass
class TimeCapsuleEntry(Serializable):
    id: str
    title: str
    story: str
    author: str
    artifact_id: str = None
    created_at: str = field(default_factory=now_str)


@dataclass
class Tour(Serializable):
    id: str
    name: str
    time: str
    guide: str


@dataclass
class Event(Serializable):
    title: str
    date: str
    kind: str          # Exhibition / Workshop / Tour
    image: str = ""


@dataclass
class Action(Serializable):
    """One entry in the Activity History stack.

    `data` holds exactly what is needed to reverse the operation
    (e.g. the deleted artifact and its old position in the linked list).
    """
    module: str
    kind: str
    description: str
    data: dict
    timestamp: str = field(default_factory=now_str)
