import pytest

from backend.algorithms.min_heap import MinHeap


def assert_min_heap_property(heap: MinHeap) -> None:
    for child_index in range(1, len(heap._heap)):
        parent_index = (child_index - 1) // 2
        assert not heap._heap[child_index] < heap._heap[parent_index]


def test_empty_heap_has_no_items() -> None:
    heap = MinHeap(3)

    assert len(heap) == 0
    assert heap._heap == []


def test_single_item_can_be_inserted_and_extracted() -> None:
    heap = MinHeap(1)

    heap.insert(7)

    assert len(heap) == 1
    assert heap.peek() == 7
    assert heap.extract_min() == 7
    assert len(heap) == 0


def test_insert_maintains_heap_property() -> None:
    heap = MinHeap(5)

    for item in (7, 3, 9, 1, 6):
        heap.insert(item)
        assert_min_heap_property(heap)


def test_extract_min_returns_the_smallest_item() -> None:
    heap = MinHeap(5)
    for item in (7, 3, 9, 1, 6):
        heap.insert(item)

    assert heap.extract_min() == 1
    assert_min_heap_property(heap)
    assert len(heap) == 4


def test_all_items_are_extracted_in_ascending_order() -> None:
    items = [7, 3, 9, 1, 6, 2]
    heap = MinHeap(len(items))

    for item in items:
        heap.insert(item)

    assert [heap.extract_min() for _ in items] == sorted(items)
    assert len(heap) == 0


def test_peek_does_not_change_the_heap() -> None:
    heap = MinHeap(4)
    for item in (5, 2, 8):
        heap.insert(item)
    before_peek = heap._heap.copy()

    assert heap.peek() == 2
    assert heap._heap == before_peek
    assert len(heap) == 3


def test_equal_items_are_supported() -> None:
    heap = MinHeap(4)
    for item in (4, 4, 2, 4):
        heap.insert(item)

    assert [heap.extract_min() for _ in range(4)] == [2, 4, 4, 4]


def test_capacity_is_enforced_without_losing_existing_items() -> None:
    heap = MinHeap(2)
    heap.insert(3)
    heap.insert(1)

    with pytest.raises(OverflowError):
        heap.insert(2)

    assert len(heap) == 2
    assert_min_heap_property(heap)
    assert [heap.extract_min(), heap.extract_min()] == [1, 3]


@pytest.mark.parametrize("operation", ["peek", "extract_min"])
def test_empty_heap_operations_raise_index_error(operation: str) -> None:
    heap = MinHeap(2)

    with pytest.raises(IndexError):
        getattr(heap, operation)()


@pytest.mark.parametrize("capacity", [True, False, 1.5, "3", None])
def test_non_integer_capacity_raises_type_error(capacity: object) -> None:
    with pytest.raises(TypeError):
        MinHeap(capacity)


@pytest.mark.parametrize("capacity", [0, -1])
def test_non_positive_capacity_raises_value_error(capacity: int) -> None:
    with pytest.raises(ValueError):
        MinHeap(capacity)


def test_length_tracks_insertions_and_extractions() -> None:
    heap = MinHeap(3)
    assert len(heap) == 0

    heap.insert(2)
    heap.insert(1)
    assert len(heap) == 2

    heap.extract_min()
    assert len(heap) == 1


def test_tuple_items_support_file_size_and_sequence_tiebreaking() -> None:
    items = [
        (8, 0, object()),
        (3, 1, object()),
        (8, 2, object()),
        (1, 3, object()),
    ]
    heap = MinHeap(len(items))

    for item in items:
        heap.insert(item)

    extracted = [heap.extract_min() for _ in items]
    expected = sorted(items, key=lambda item: (item[0], item[1]))
    assert extracted == expected