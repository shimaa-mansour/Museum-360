"""Restoration Management.

Requests wait in a Queue and the lab takes them first come, first served.
- pending   -> LinkedQueue   (submitted, waiting for the lab)
- active    -> LinkedList    (currently being restored, any can finish first)
- completed -> LinkedList    (archive of finished work)
"""

from ..data_structures import LinkedList, LinkedQueue
from ..models import (RestorationRequest, COND_GOOD, COND_PENDING, COND_UNDER,
                      REQ_PENDING, REQ_IN_PROGRESS, REQ_COMPLETED, now_str)

MODULE = "Restoration"


class RestorationManager:
    def __init__(self, history, ids, artifacts):
        self._history = history
        self._ids = ids
        self._artifacts = artifacts
        self._pending = LinkedQueue()
        self._active = LinkedList()
        self._completed = LinkedList()

    # ---- queries --------------------------------------------------------
    def pending(self):
        return iter(self._pending)

    def active(self):
        return iter(self._active)

    def completed(self):
        return iter(self._completed)

    def pending_count(self):
        return self._pending.size()

    def active_count(self):
        return self._active.size()

    def completed_count(self):
        return self._completed.size()

    # ---- operations -----------------------------------------------------
    def submit(self, artifact_id, issue):
        artifact = self._artifacts.get(artifact_id)
        if artifact is None:
            raise ValueError("Artifact not found")
        if artifact.condition != COND_GOOD:
            raise ValueError("This artifact already has a restoration request")
        if not issue.strip():
            raise ValueError("Describe the damage or issue")
        request = RestorationRequest(self._ids.next("RES"), artifact.id,
                                     artifact.name, issue.strip())
        self._pending.enqueue(request)
        self._artifacts.set_condition(artifact.id, COND_PENDING)
        self._history.record(MODULE, "SUBMIT",
                             f"Restoration requested for '{artifact.name}'",
                             {"id": request.id})
        return request

    def start_next(self):
        if self._pending.is_empty():
            raise ValueError("No pending restoration requests")
        request = self._pending.dequeue()
        request.status = REQ_IN_PROGRESS
        request.started_at = now_str()
        self._active.add_last(request)
        self._artifacts.set_condition(request.artifact_id, COND_UNDER)
        self._history.record(MODULE, "START",
                             f"Started restoring '{request.artifact_name}'",
                             {"id": request.id})
        return request

    def complete(self, request_id):
        found = self._active.remove(lambda r: r.id == request_id)
        if found is None:
            raise ValueError("Request is not in progress")
        index, request = found
        request.status = REQ_COMPLETED
        request.completed_at = now_str()
        self._completed.add_last(request)
        self._artifacts.set_condition(request.artifact_id, COND_GOOD)
        self._history.record(MODULE, "COMPLETE",
                             f"Finished restoring '{request.artifact_name}'",
                             {"id": request.id, "index": index})
        return request

    # ---- undo -----------------------------------------------------------
    def undo(self, action):
        d = action.data
        if action.kind == "SUBMIT":
            request = self._pending.remove_last()
            self._artifacts.set_condition(request.artifact_id, COND_GOOD)
        elif action.kind == "START":
            _, request = self._active.remove(lambda r: r.id == d["id"])
            request.status, request.started_at = REQ_PENDING, None
            self._pending.enqueue_front(request)
            self._artifacts.set_condition(request.artifact_id, COND_PENDING)
        elif action.kind == "COMPLETE":
            _, request = self._completed.remove(lambda r: r.id == d["id"])
            request.status, request.completed_at = REQ_IN_PROGRESS, None
            self._active.insert_at(d["index"], request)
            self._artifacts.set_condition(request.artifact_id, COND_UNDER)

    # ---- persistence ----------------------------------------------------
    def to_dict(self):
        return {"pending": [r.to_dict() for r in self._pending],
                "active": [r.to_dict() for r in self._active],
                "completed": [r.to_dict() for r in self._completed]}

    def load_dict(self, data):
        self._pending = LinkedQueue()
        for r in data["pending"]:
            self._pending.enqueue(RestorationRequest.from_dict(r))
        self._active = LinkedList()
        for r in data["active"]:
            self._active.add_last(RestorationRequest.from_dict(r))
        self._completed = LinkedList()
        for r in data["completed"]:
            self._completed.add_last(RestorationRequest.from_dict(r))
