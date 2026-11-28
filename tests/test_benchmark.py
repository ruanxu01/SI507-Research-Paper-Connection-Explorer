"""Verify that a full edge scan makes the same distance predictions at higher cost."""
from explorer.benchmark import FlatEdges, distances
from explorer.data import Paper
from explorer.graph import CitationGraph


def test_baseline_and_index_handle_convergence_cycles_and_unreachable_nodes():
    papers = [Paper("W1", "A", 2020, ("W2","W3")), Paper("W2", "B", 2020, ("W1","W9")),
              Paper("W3", "C", 2020, ("W9",)), Paper("W4", "D", 2020, ())]
    g, flat = CitationGraph(papers), FlatEdges(papers)
    expected = {"W1":0, "W2":1, "W3":1, "W9":2}
    assert distances("W1", g.references) == distances("W1", flat.references) == expected
    assert sum(len(g.references(i)) for i in expected) == 5
    assert len(flat.edges) * len(expected) == 20
