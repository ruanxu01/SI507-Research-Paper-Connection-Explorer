"""A small independent oracle checks distances, reachability and edge orientation."""
from itertools import permutations, product

import pytest

from explorer.data import Paper
from explorer.graph import CitationGraph, shortest_chain


def graph_from(ids, edges):
    return CitationGraph(Paper(pid, f"Paper {pid}", 2020,
                               tuple(b for a, b in edges if a == pid)) for pid in ids)


def exhaustive_distance(start, end, arcs, ids):
    if start == end:
        return 0
    remaining = set(ids) - {start, end}
    for length in range(len(remaining) + 1):
        for middle in permutations(remaining, length):
            path = (start, *middle, end)
            if all(edge in arcs for edge in zip(path, path[1:])):
                return length + 1
    return None


def test_all_three_node_digraphs_against_exhaustive_simple_paths():
    ids = ("W1", "W2", "W3")
    possibilities = list(permutations(ids, 2))
    for mask in range(1 << len(possibilities)):
        arcs = {edge for i, edge in enumerate(possibilities) if mask & (1 << i)}
        graph = graph_from(ids, arcs)
        for start, end, either in product(ids, ids, (False, True)):
            allowed = arcs | {(b, a) for a, b in arcs} if either else arcs
            found = graph.path(start, end, either)
            expected = exhaustive_distance(start, end, allowed, ids)
            assert (None if found is None else len(found) - 1) == expected
            if found:
                assert (found[0], found[-1]) == (start, end)
                assert all(edge in allowed for edge in zip(found, found[1:]))


def test_competing_three_and_two_hop_routes():
    g = graph_from(["W1","W2","W3","W4","W5"],
                   [("W1","W2"),("W2","W3"),("W3","W5"),("W1","W4"),("W4","W5")])
    assert g.path("W1", "W5") == ["W1", "W4", "W5"]


def test_stack_traversal_would_choose_the_long_branch_first():
    # A LIFO queue expands C and D before B, locking in the three-hop predecessor.
    ordered = {"A": ("B", "C"), "B": ("E",), "C": ("D",), "D": ("E",), "E": ()}
    assert shortest_chain("A", "E", ordered.__getitem__) == ["A", "B", "E"]


def test_shared_boundary_work_can_bridge_two_papers():
    g = graph_from(["W1","W2","W3"], [("W1","W9"),("W2","W9"),("W1","W3")])
    assert g.path("W1","W2") is None
    assert g.path("W1","W2", either=True) == ["W1","W9","W2"]
    assert g.hop_label("W9","W2") == "is cited by"
    assert g.references("W9") == set()
    assert g.citing("W9") == {"W1", "W2"}
    result = g.compare("W1","W2")
    assert result.shared == {"W9"}
    assert result.jaccard == 0.5
    assert g.compare("W3","W3").jaccard is None
    with pytest.raises(ValueError, match="metadata"):
        g.compare("W1","W9")
    with pytest.raises(ValueError, match="outside"):
        g.path("W1", "W99")


def test_search_and_isolates():
    g = graph_from(["W2","W1","W10"], [("W1","W9")])
    assert g.search(" PAPER ") == ["W1", "W10", "W2"]
    assert g.search("https://openalex.org/w9") == ["W9"]
    assert g.search("W1234") == g.search(" ") == []
    assert g.components() == [2, 1, 1]
