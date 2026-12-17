from typing import Any, Generic, Protocol, TypeVar


class _SupportsLessThan(Protocol):
    def __lt__(self, other: Any, /) -> bool: ...


T = TypeVar("T", bound=_SupportsLessThan)


class MinHeap(Generic[T]):
    """A fixed-capacity binary min-heap for mutually comparable items."""

    def __init__(self, capacity: int) -> None:
        """Create an empty heap that can hold at most ``capacity`` items."""
        if isinstance(capacity, bool) or not isinstance(capacity, int):
            raise TypeError("capacity must be an integer")
        if capacity <= 0:
            raise ValueError("capacity must be greater than zero")

        self.capacity = capacity
        self._heap: list[T] = []

    def insert(self, item: T) -> None:
        """Insert an item, raising OverflowError if the heap is full."""
        if len(self._heap) >= self.capacity:
            raise OverflowError("heap capacity exceeded")

        self._heap.append(item)
        self.heapify_up(len(self._heap) - 1)

    def extract_min(self) -> T:
        """Remove and return the smallest item."""
        if not self._heap:
            raise IndexError("cannot extract from an empty heap")

        minimum = self._heap[0]
        last_item = self._heap.pop()
        if self._heap:
            self._heap[0] = last_item
            self.heapify_down(0)
        return minimum

    def peek(self) -> T:
        """Return the smallest item without removing it."""
        if not self._heap:
            raise IndexError("cannot peek at an empty heap")
        return self._heap[0]

    def heapify_up(self, index: int) -> None:
        """Restore heap order from ``index`` toward the root."""
        while index > 0:
            parent_index = (index - 1) // 2
            if not self._heap[index] < self._heap[parent_index]:
                break

            self._heap[index], self._heap[parent_index] = (
                self._heap[parent_index],
                self._heap[index],
            )
            index = parent_index

    def heapify_down(self, index: int) -> None:
        """Restore heap order from ``index`` toward the leaves."""
        size = len(self._heap)
        while True:
            smallest_index = index
            left_index = 2 * index + 1
            right_index = 2 * index + 2

            if (
                left_index < size
                and self._heap[left_index] < self._heap[smallest_index]
            ):
                smallest_index = left_index
            if (
                right_index < size
                and self._heap[right_index] < self._heap[smallest_index]
            ):
                smallest_index = right_index
            if smallest_index == index:
                break

            self._heap[index], self._heap[smallest_index] = (
                self._heap[smallest_index],
                self._heap[index],
            )
            index = smallest_index

    def __len__(self) -> int:
        """Return the number of items currently stored."""
        return len(self._heap)