"""Tests for the service layer: every operation, its undo, and save/load.

Run from the project root:
    python -m unittest discover -s tests -v
"""

import os
import shutil
import tempfile
import unittest

from museum360.services import MuseumSystem
from museum360.models import (LOC_GALLERY, LOC_STORAGE, COND_GOOD, COND_PENDING,
                              COND_UNDER, REQ_COMPLETED)


class ServiceTestCase(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.path = os.path.join(self.dir, "museum.json")

    def tearDown(self):
        shutil.rmtree(self.dir)

    def empty_system(self):
        return MuseumSystem(self.path, seed_if_empty=False)

    def snapshot(self, system):
        d = system.to_dict()
        d.pop("history")
        d.pop("ids")
        return d


class TestSeedAndPersistence(ServiceTestCase):
    def test_seed_is_consistent(self):
        s = MuseumSystem(self.path)
        st = s.stats()
        self.assertEqual(st["total_artifacts"], 10)
        self.assertEqual(st["exhibited"] + st["in_storage"], 10)
        self.assertEqual(st["storage_used"], st["in_storage"])
        self.assertEqual(st["pending_restoration"], 1)
        self.assertEqual(st["under_restoration"], 1)
        self.assertEqual(st["waiting_visitors"], 5)
        self.assertFalse(s.can_undo())                 # demo data not undoable
        _, counts = s.visitors.weekly_trend()
        self.assertEqual(counts.get(6), 46)            # today

    def test_save_and_reload_round_trip(self):
        s = MuseumSystem(self.path)
        s.artifacts.add("Test Mask", "New Kingdom", "Mask", "Gold")
        s.visitors.register("Mona Adel", "Student")
        before = s.to_dict()
        reloaded = MuseumSystem(self.path)
        self.assertEqual(reloaded.to_dict(), before)
        reloaded.undo()                                # history survived reload
        self.assertEqual(reloaded.visitors.waiting_count(), 5)


class TestArtifacts(ServiceTestCase):
    def setUp(self):
        super().setUp()
        self.s = self.empty_system()
        self.hall = self.s.galleries.add("Hall A", "Kings", 1, 2)

    def test_add_to_storage_takes_first_free_shelf(self):
        art = self.s.artifacts.add("Scarab", "NK", "Amulet", "Gold")
        self.assertEqual(art.location, LOC_STORAGE)
        self.assertEqual(self.s.storage.artifact_at(art.storage_slot), art.id)

    def test_validation(self):
        with self.assertRaises(ValueError):
            self.s.artifacts.add("", "NK", "Amulet", "Gold")
        self.s.artifacts.add("A", "x", "x", "x", location=LOC_GALLERY, gallery_index=self.hall)
        self.s.artifacts.add("B", "x", "x", "x", location=LOC_GALLERY, gallery_index=self.hall)
        with self.assertRaises(ValueError):           # hall capacity is 2
            self.s.artifacts.add("C", "x", "x", "x", location=LOC_GALLERY,
                                 gallery_index=self.hall)

    def test_search(self):
        self.s.artifacts.add("Golden Mask", "New Kingdom", "Mask", "Gold")
        self.s.artifacts.add("Stone Stela", "Middle Kingdom", "Stela", "Limestone")
        self.assertEqual([a.name for a in self.s.artifacts.search("kingdom")],
                         ["Golden Mask", "Stone Stela"])
        self.assertEqual([a.name for a in self.s.artifacts.search("lime")],
                         ["Stone Stela"])

    def test_each_operation_is_undone_exactly(self):
        a1 = self.s.artifacts.add("One", "x", "x", "x")
        a2 = self.s.artifacts.add("Two", "x", "x", "x")
        self.s.artifacts.add("Three", "x", "x", "x")
        base = self.snapshot(self.s)

        self.s.artifacts.update(a2.id, name="Two edited")
        self.s.artifacts.move_to_gallery(a1.id, self.hall)
        self.s.artifacts.delete(a2.id)
        self.s.artifacts.move_to_storage(a1.id, storage_slot=10)
        self.s.artifacts.add("Four", "x", "x", "x")
        for _ in range(5):
            self.s.undo()
        self.assertEqual(self.snapshot(self.s), base)   # back to the same state
        self.assertEqual([a.name for a in self.s.artifacts.all()],
                         ["One", "Two", "Three"])

    def test_cannot_delete_during_restoration(self):
        art = self.s.artifacts.add("Jar", "x", "x", "x")
        self.s.restoration.submit(art.id, "crack")
        with self.assertRaises(ValueError):
            self.s.artifacts.delete(art.id)


class TestGalleries(ServiceTestCase):
    def test_gallery_rules_and_undo(self):
        s = self.empty_system()
        hall = s.galleries.add("Hall A", "Kings", 1, 3)
        art = s.artifacts.add("Mask", "x", "x", "x", location=LOC_GALLERY, gallery_index=hall)
        with self.assertRaises(ValueError):
            s.galleries.remove(hall)                   # not empty
        with self.assertRaises(ValueError):
            s.galleries.update(hall, "Hall A", "Kings", 0, 3)
        s.artifacts.move_to_storage(art.id)
        s.galleries.update(hall, "Royal Hall", "Kings", 2, 2)
        s.galleries.remove(hall)
        self.assertEqual(s.galleries.size(), 0)
        s.undo()
        self.assertEqual(s.galleries.get(hall).name, "Royal Hall")
        s.undo()
        self.assertEqual(s.galleries.get(hall).name, "Hall A")


class TestHallGrid(ServiceTestCase):
    def test_positions_are_unique_and_undoable(self):
        s = self.empty_system()
        hall = s.galleries.add("Hall A", "Kings", 2, 2)
        a = s.artifacts.add("Mask", "x", "x", "x", location=LOC_GALLERY,
                            gallery_index=hall, gallery_row=1, gallery_col=1)
        self.assertEqual(s.galleries.grid(hall).get(1, 1), a.id)
        with self.assertRaises(ValueError):            # same cell twice
            s.artifacts.add("Jar", "x", "x", "x", location=LOC_GALLERY,
                            gallery_index=hall, gallery_row=1, gallery_col=1)
        b = s.artifacts.add("Jar", "x", "x", "x", location=LOC_GALLERY, gallery_index=hall)
        self.assertEqual((b.gallery_row, b.gallery_col), (0, 0))   # first free cell
        base = self.snapshot(s)
        s.artifacts.move_to_gallery(a.id, hall, 0, 1)    # move inside the hall
        self.assertIsNone(s.galleries.grid(hall).get(1, 1))
        s.artifacts.delete(b.id)
        s.undo()
        s.undo()
        self.assertEqual(self.snapshot(s), base)
        self.assertEqual(s.artifacts.location_label(a), "Hall A · B2")

    def test_resize_cannot_cut_off_an_artifact(self):
        s = self.empty_system()
        hall = s.galleries.add("Hall A", "Kings", 2, 3)
        s.artifacts.add("Mask", "x", "x", "x", location=LOC_GALLERY,
                        gallery_index=hall, gallery_row=1, gallery_col=2)
        with self.assertRaises(ValueError):
            s.galleries.update(hall, "Hall A", "Kings", 1, 3)
        s.galleries.update(hall, "Hall A", "Kings", 3, 3)
        s.undo()
        self.assertEqual(s.galleries.grid(hall).rows(), 2)
        self.assertEqual(s.galleries.grid(hall).get(1, 2), "ART-0001")


class TestVisitors(ServiceTestCase):
    def test_queue_order_and_undo(self):
        s = self.empty_system()
        for name in ["Ali", "Mona", "Omar"]:
            s.visitors.register(name, "Adult")
        self.assertEqual(s.visitors.admit_next().name, "Ali")   # FIFO
        s.undo()                                                # Ali back at front
        self.assertEqual([v.name for v in s.visitors.waiting()], ["Ali", "Mona", "Omar"])
        self.assertEqual(s.visitors.admitted_count(), 0)
        s.undo()                                                # Omar leaves line
        self.assertEqual([v.name for v in s.visitors.waiting()], ["Ali", "Mona"])

    def test_validation(self):
        s = self.empty_system()
        with self.assertRaises(ValueError):
            s.visitors.register("X", "VIP")
        with self.assertRaises(ValueError):
            s.visitors.register("X", "Adult", phone="abc")
        with self.assertRaises(ValueError):
            s.visitors.admit_next()


class TestRestoration(ServiceTestCase):
    def test_full_flow_and_undo(self):
        s = self.empty_system()
        a = s.artifacts.add("Jar", "x", "x", "x")
        b = s.artifacts.add("Bowl", "x", "x", "x")
        s.restoration.submit(a.id, "crack")
        s.restoration.submit(b.id, "chip")
        self.assertEqual(s.artifacts.get(a.id).condition, COND_PENDING)
        req = s.restoration.start_next()
        self.assertEqual(req.artifact_id, a.id)                 # FIFO
        self.assertEqual(s.artifacts.get(a.id).condition, COND_UNDER)
        done = s.restoration.complete(req.id)
        self.assertEqual(done.status, REQ_COMPLETED)
        self.assertEqual(s.artifacts.get(a.id).condition, COND_GOOD)

        s.undo()   # complete
        self.assertEqual(s.restoration.active_count(), 1)
        self.assertEqual(s.artifacts.get(a.id).condition, COND_UNDER)
        s.undo()   # start
        self.assertEqual([r.artifact_id for r in s.restoration.pending()], [a.id, b.id])
        s.undo()   # second submit
        self.assertEqual(s.artifacts.get(b.id).condition, COND_GOOD)
        with self.assertRaises(ValueError):
            s.restoration.submit(a.id, "again")                 # already pending


class TestTimeCapsuleAndTours(ServiceTestCase):
    def test_time_capsule(self):
        s = self.empty_system()
        e1 = s.time_capsule.add("Story 1", "Text", "Curator")
        s.time_capsule.add("Story 2", "Mask history", "Curator")
        self.assertEqual([e.title for e in s.time_capsule.search("mask")], ["Story 2"])
        s.time_capsule.delete(e1.id)
        s.undo()
        self.assertEqual([e.title for e in s.time_capsule.all()], ["Story 1", "Story 2"])

    def test_tours_rotate_and_undo(self):
        s = self.empty_system()
        for name in ["Morning", "Noon", "Evening"]:
            s.tours.add(name, "10:00", "Guide")
        self.assertEqual(s.tours.run_next().name, "Morning")
        self.assertEqual(s.tours.current().name, "Noon")
        s.undo()
        self.assertEqual([t.name for t in s.tours.all()], ["Morning", "Noon", "Evening"])


class TestHistory(ServiceTestCase):
    def test_history_is_newest_first_and_undo_empty(self):
        s = self.empty_system()
        with self.assertRaises(ValueError):
            s.undo()
        s.visitors.register("A", "Adult")
        s.time_capsule.add("T", "S", "A")
        self.assertEqual([a.module for a in s.history], ["Time Capsule", "Visitors"])


if __name__ == "__main__":
    unittest.main()
