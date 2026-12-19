"""Console demo of each data structure in its museum role (Step 1).

Run:  python demo_console.py
The GUI will replace this later; it is useful during the discussion to show
each structure working on its own.
"""

from museum360.data_structures import (
    StaticArray, LinkedList, LinkedQueue, CircularQueue, LinkedStack,
)


def line(title):
    print("\n" + "=" * 10, title, "=" * 10)


line("Array: gallery halls (fixed 4 halls)")
halls = StaticArray(4)
for h in ["Hall of Kings", "Hall of Gods", "Daily Life Hall"]:
    print(f"  {h} -> slot {halls.add(h)}")
print("  free slot:", halls.first_empty_index())

line("Linked List: artifacts")
artifacts = LinkedList()
for a in ["Golden Mask", "Scarab Amulet", "Canopic Jar"]:
    artifacts.add_last(a)
print("  all:", " -> ".join(artifacts))
print("  search 'Jar':", artifacts.find(lambda x: "Jar" in x))
print("  delete Scarab:", artifacts.remove(lambda x: x == "Scarab Amulet"))
print("  now:", " -> ".join(artifacts))

line("Queue: visitor line")
visitors = LinkedQueue()
for v in ["Ahmed", "Mona", "Youssef"]:
    visitors.enqueue(v)
print("  line:", list(visitors))
print("  admitted:", visitors.dequeue(), "| next:", visitors.peek())

line("Circular Queue: repeating tours")
tours = CircularQueue(3)
for t in ["10:00 Pyramids tour", "12:00 Mummies tour", "14:00 Jewelry tour"]:
    tours.enqueue(t)
for _ in range(4):
    print("  now running:", tours.rotate())

line("Stack: activity history / undo")
history = LinkedStack()
for op in ["ADD Golden Mask", "UPDATE Canopic Jar", "DELETE Scarab Amulet"]:
    history.push(op)
print("  undo ->", history.pop())
print("  last remaining action:", history.peek())
