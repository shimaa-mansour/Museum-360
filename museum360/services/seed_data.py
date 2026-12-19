"""Demo data loaded on the first run (when no data file exists yet).

Everything goes through the normal managers, so the demo data is built by
the same data-structure operations the GUI uses. The artifacts are generic
demo records for the project, not entries from a real museum catalogue.
"""

import random
from datetime import datetime, timedelta

from ..models import LOC_GALLERY, LOC_STORAGE, DATE_FMT

FIRST_NAMES = ["Ahmed", "Mona", "Youssef", "Salma", "Omar", "Nour", "Karim",
               "Laila", "Mostafa", "Hana", "Tarek", "Yasmin", "Ali", "Farida",
               "Emma", "Lucas", "Sofia", "Kenji", "Maria", "David"]
LAST_NAMES = ["Hassan", "Mahmoud", "Farouk", "Saleh", "Nabil", "Adel",
              "Ibrahim", "Kamal", "Smith", "Rossi", "Tanaka", "Garcia"]


def seed(system):
    g = system.galleries
    kings = g.add("Hall of Kings", "Royal statues and portraits", 2, 3)
    afterlife = g.add("Hall of the Afterlife", "Funerary objects and burial rituals", 2, 4)
    daily = g.add("Daily Life Hall", "Writing, work and everyday objects", 2, 3)
    treasures = g.add("Treasures Hall", "Gold, jewelry and amulets", 2, 2)

    a = system.artifacts
    items = [
        ("Seated Scribe Statue", "Old Kingdom", "Statue", "Painted limestone",
         "A scribe seated cross-legged with a papyrus roll on his lap.",
         "art_scribe.jpg", LOC_GALLERY, daily),
        ("Anubis Canopic Jar", "New Kingdom", "Funerary", "Alabaster",
         "Jar with a jackal-headed lid, used to keep organs during mummification.",
         "art_canopic_jar.jpg", LOC_GALLERY, afterlife),
        ("Painted Wooden Sarcophagus", "Third Intermediate Period", "Funerary",
         "Painted wood", "Anthropoid coffin decorated with protective deities.",
         "art_sarcophagus.jpg", LOC_GALLERY, afterlife),
        ("Blue Faience Ushabti", "Late Period", "Funerary", "Faience",
         "Servant figurine meant to work for the deceased in the afterlife.",
         "art_ushabti.jpg", LOC_GALLERY, afterlife),
        ("Winged Scarab Pectoral", "New Kingdom", "Jewelry", "Gold and lapis lazuli",
         "Scarab with outstretched wings, a symbol of rebirth.",
         "art_scarab.jpg", LOC_GALLERY, treasures),
        ("Turquoise Collar Necklace", "Middle Kingdom", "Jewelry", "Gold and turquoise",
         "Broad collar of inlaid gold plaques with a scarab centrepiece.",
         "art_necklace.jpg", LOC_GALLERY, treasures),
        ("Bastet Cat Statue", "Late Period", "Statue", "Bronze with gold inlay",
         "Statue of the cat goddess Bastet wearing a collar and earring.",
         "bastet_statue.png", LOC_GALLERY, kings),
        ("Book of the Dead Papyrus", "New Kingdom", "Manuscript", "Papyrus",
         "Scroll with spells and a judgement scene before Osiris.",
         "art_papyrus.jpg", LOC_STORAGE, None),
        ("Weathered Ushabti", "Late Period", "Funerary", "Faience",
         "Ushabti with worn glaze, kept in storage for study.",
         "art_ushabti_2.jpg", LOC_STORAGE, None),
        ("Winged Sun Disk Stela", "New Kingdom", "Stela", "Limestone",
         "Round-topped stela showing an offering scene under a winged sun.",
         "art_stela.jpg", LOC_STORAGE, None),
    ]
    created = {}
    for name, era, cat, mat, desc, img, loc, gi in items:
        art = a.add(name, era, cat, mat, desc, img, location=loc, gallery_index=gi)
        created[img] = art.id

    r = system.restoration
    r.submit(created["art_papyrus.jpg"], "Cracks along the fold lines, faded ink")
    r.submit(created["art_ushabti_2.jpg"], "Glaze loss on the back and base")
    r.start_next()

    tc = system.time_capsule
    tc.add("The Scribe's Silent Work",
           "Scribes were among the few who could read and write. This statue "
           "shows the posture they used while recording grain, taxes and letters.",
           "Museum Education Team", created["art_scribe.jpg"])
    tc.add("Journey of the Canopic Jars",
           "Four jars protected the organs of the deceased, each guarded by one "
           "of the four sons of Horus. Anubis watched over the whole ritual.",
           "Curator Notes", created["art_canopic_jar.jpg"])
    tc.add("Why the Scarab?",
           "The scarab beetle rolling its ball reminded Egyptians of the sun "
           "moving across the sky, so it became a symbol of daily rebirth.",
           "Curator Notes", created["art_scarab.jpg"])

    t = system.tours
    t.add("Kings and Gods Tour", "10:00 AM", "Nour Adel")
    t.add("Secrets of the Afterlife", "12:00 PM", "Karim Saleh")
    t.add("Treasures and Jewelry", "02:00 PM", "Salma Nabil")

    now = datetime.now()
    e = system.events
    e.add("Ancient Egypt Exhibition", (now + timedelta(days=1)).replace(
        hour=10, minute=0).strftime(DATE_FMT), "Exhibition", "event_exhibition.jpg")
    e.add("Restoration Workshop", (now + timedelta(days=2)).replace(
        hour=14, minute=0).strftime(DATE_FMT), "Workshop", "event_workshop.jpg")
    e.add("Guided Tour: Sphinx Hall", (now + timedelta(days=3)).replace(
        hour=11, minute=0).strftime(DATE_FMT), "Tour", "event_tour.jpg")

    _seed_visitors(system, now)


def _random_name(rng):
    return f"{rng.choice(FIRST_NAMES)} {rng.choice(LAST_NAMES)}"


def _seed_visitors(system, now):
    """Admitted visitors over the past week (for the trend chart) and a few
    people still waiting in the entry line."""
    rng = random.Random(360)
    v = system.visitors
    daily_counts = [38, 52, 47, 66, 71, 88, 0]     # today's are added below
    from ..models import TICKET_TYPES
    for days_ago, count in zip(range(6, -1, -1), daily_counts):
        day = now - timedelta(days=days_ago)
        for i in range(count):
            v.register(_random_name(rng), rng.choice(TICKET_TYPES))
            visitor = v.admit_next()
            stamp = day.replace(hour=9 + i % 8, minute=(i * 7) % 60)
            visitor.arrived_at = visitor.admitted_at = stamp.strftime(DATE_FMT)
    for _ in range(46):                              # admitted earlier today
        v.register(_random_name(rng), rng.choice(TICKET_TYPES))
        v.admit_next()
    for _ in range(5):                               # still in the line
        v.register(_random_name(rng), rng.choice(TICKET_TYPES),
                   f"010{rng.randint(10000000, 99999999)}")
