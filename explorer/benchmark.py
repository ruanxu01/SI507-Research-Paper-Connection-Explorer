"""Compare equal lookup workloads and BFS results across nested real collections."""
import random
from collections import deque
from statistics import median
from time import perf_counter

from .data import load
from .graph import CitationGraph


class FlatEdges:
    """The baseline stores every directed pair once and scans all pairs per lookup."""
    def __init__(self, papers):
        self.edges = [(paper.id, ref) for paper in papers for ref in paper.references]

    def references(self, pid):
        return [target for source, target in self.edges if source == pid]


def distances(start, neighbors):
    """Explore every reachable node so neighbor order cannot change the workload."""
    reached = {start: 0}
    queue = deque([start])
    while queue:
        source = queue.popleft()
        for target in neighbors(source):
            if target not in reached:
                reached[target] = reached[source] + 1
                queue.append(target)
    return reached


def timed(fn, repeats=3):
    times = []
    for _ in range(repeats):
        before = perf_counter()
        result = fn()
        times.append((perf_counter() - before) * 1000)
    return result, median(times)


def main():
    papers = list(load())
    # Nested samples from a fixed permutation, not the provider's ID or ranking order.
    random.Random(507).shuffle(papers)
    print("records | nodes | arcs | largest weak component | BFS reached | "
          "indexed visits | scan checks | indexed ms | scan ms")
    for n in (50, 250, len(papers)):
        subset = papers[:n]
        g = CitationGraph(subset)
        baseline = FlatEdges(subset)
        # Same start at all scales. Restrict the choice to the smallest sample.
        start = max(papers[:50], key=lambda p: len(p.references)).id
        indexed, index_ms = timed(lambda: distances(start, g.references))
        scanned, flat_ms = timed(lambda: distances(start, baseline.references))
        if indexed != scanned:
            raise AssertionError("Indexed and flat distances disagree")
        visits = sum(len(g.references(pid)) for pid in indexed)
        print(f"{n} | {len(g.ids)} | {g.edge_count} | {g.components()[0]} | {len(indexed)} | "
              f"{visits} | {len(indexed) * g.edge_count} | {index_ms:.3f} | {flat_ms:.3f}")
    print("Start:", start, g.title(start))


if __name__ == "__main__":
    main()
