"""Domain model and unit-cost path finding for observed OpenAlex citations."""
from collections import deque
from dataclasses import dataclass
from itertools import chain

from .data import work_id


@dataclass(frozen=True)
class Comparison:
    """Shared IDs belong to both bibliographies; union_size counts distinct IDs."""
    shared: frozenset[str]
    union_size: int

    @property
    def jaccard(self):
        return len(self.shared) / self.union_size if self.union_size else None


def shortest_chain(start, end, neighbors):
    """Return a minimum-hop path, marking each work on discovery to handle cycles."""
    parents = {start: None}
    queue = deque([start])
    while queue:
        current = queue.popleft()
        if current == end:
            path = []
            while current is not None:
                path.append(current)
                current = parents[current]
            return path[::-1]
        for other in neighbors(current):
            if other not in parents:
                parents[other] = current
                queue.append(other)
    return None


class CitationGraph:
    """Each arc occurs in both direction indexes. Boundary IDs lack source metadata."""

    def __init__(self, papers):
        self.papers = {}
        outgoing, incoming = {}, {}
        for paper in papers:
            if paper.id in self.papers:
                raise ValueError(f"Duplicate source record: {paper.id}")
            self.papers[paper.id] = paper
            outgoing[paper.id] = frozenset(paper.references)
            for ref in outgoing[paper.id]:
                incoming.setdefault(ref, set()).add(paper.id)
        self._out = outgoing
        self._in = {ref: frozenset(citers) for ref, citers in incoming.items()}
        self.ids = frozenset(outgoing.keys() | incoming.keys())
        self.edge_count = sum(map(len, outgoing.values()))

    def resolve(self, value):
        pid = work_id(value)
        if pid not in self.ids:
            raise ValueError(f"Work {pid} is outside this collection")
        return pid

    def references(self, pid):
        return self._out.get(self.resolve(pid), frozenset())

    def citing(self, pid):
        return self._in.get(self.resolve(pid), frozenset())

    def title(self, pid):
        paper = self.papers.get(pid)
        return paper.title if paper else f"Reference with ID only ({pid})"

    def search(self, query):
        """Exact ID/URL or case-insensitive title substring, ordered by title and ID."""
        query = query.strip()
        if not query:
            return []
        try:
            pid = work_id(query)
        except ValueError:
            term = query.casefold()
            hits = [p.id for p in self.papers.values() if term in p.title.casefold()]
            return sorted(hits, key=lambda pid: (self.title(pid).casefold(), pid))
        return [pid] if pid in self.ids else []

    def compare(self, left, right):
        left, right = self.resolve(left), self.resolve(right)
        if left not in self.papers or right not in self.papers:
            raise ValueError("Comparison requires two works with bibliography metadata")
        a, b = self.references(left), self.references(right)
        common = a & b
        return Comparison(common, len(a) + len(b) - len(common))

    def path(self, start, end, either=False):
        start, end = self.resolve(start), self.resolve(end)
        def neighbors(pid):
            refs = self._out.get(pid, ())
            if either:
                return chain(refs, self._in.get(pid, ()))
            return refs
        return shortest_chain(start, end, neighbors)

    def hop_label(self, left, right):
        """Describe a traversed hop from left's perspective, including reciprocal arcs."""
        forward = right in self.references(left)
        backward = left in self.references(right)
        if forward and backward:
            return "cites and is cited by"
        if forward:
            return "cites"
        if backward:
            return "is cited by"
        raise ValueError("No recorded citation for this hop")

    def components(self):
        """Sizes of all weakly connected components, largest first; retains isolates."""
        remaining = set(self.ids)
        sizes = []
        while remaining:
            stack = [remaining.pop()]
            size = 0
            while stack:
                current = stack.pop()
                size += 1
                for pid in chain(self._out.get(current, ()), self._in.get(current, ())):
                    if pid in remaining:
                        remaining.remove(pid)
                        stack.append(pid)
            sizes.append(size)
        return sorted(sizes, reverse=True)
