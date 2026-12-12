"""Command-line interface for the frozen citation collection."""
import argparse
import sys
from pathlib import Path

from .data import SNAPSHOT, load
from .graph import CitationGraph


def record(graph, pid):
    paper = graph.papers.get(pid)
    year = f" ({paper.year})" if paper and paper.year else ""
    return f"{pid}  {graph.title(pid)}{year}"


def listing(graph, ids, limit):
    ids = list(ids)
    for pid in ids[:limit]:
        print(record(graph, pid))
    if len(ids) > limit:
        print(f"Showing {limit} of {len(ids)}.")


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure") and sys.stdout.encoding:
        sys.stdout.reconfigure(errors="backslashreplace")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=SNAPSHOT)
    commands = parser.add_subparsers(dest="command", required=True)
    search = commands.add_parser("search", help="find a title or an exact work ID")
    search.add_argument("query")
    paper = commands.add_parser("paper", help="inspect a bibliography and its local citers")
    paper.add_argument("id")
    compare = commands.add_parser("compare", help="find shared references")
    path = commands.add_parser("path", help="find a shortest citation chain")
    for sub in (compare, path):
        sub.add_argument("left")
        sub.add_argument("right")
    for sub in (search, paper, compare):
        sub.add_argument("--limit", type=int, default=15)
    path.add_argument("--either", action="store_true", help="also travel against citation direction")
    commands.add_parser("stats", help="summarize size and weak connectivity")
    web = commands.add_parser("web", help="serve the local browser interface")
    web.add_argument("--port", type=int, default=8501)
    args = parser.parse_args(argv)
    if args.command == "web" and not 0 <= args.port <= 65535:
        parser.error("--port must be between 0 and 65535")
    if getattr(args, "limit", 1) < 1:
        parser.error("--limit must be positive")
    try:
        g = CitationGraph(load(args.data))
        if args.command == "search":
            hits = g.search(args.query)
            print(f"{len(hits)} matching works")
            listing(g, hits, args.limit)
        elif args.command == "paper":
            pid = g.resolve(args.id)
            print(record(g, pid))
            if pid not in g.papers:
                print("ID-only reference. Its bibliography was not collected.")
            elif g.papers[pid].truncated:
                print("The source export truncated this bibliography.")
            for label, ids in (("Observed references", g.references(pid)), ("Local citing works", g.citing(pid))):
                print(f"\n{label} ({len(ids)})")
                listing(g, sorted(ids), args.limit)
        elif args.command == "compare":
            result = g.compare(args.left, args.right)
            score = "undefined (both empty)" if result.jaccard is None else f"{result.jaccard:.3f}"
            print(f"{len(result.shared)} shared / {result.union_size} distinct observed references. Jaccard {score}.")
            for pid in dict.fromkeys(map(g.resolve, (args.left, args.right))):
                if g.papers[pid].truncated:
                    print(f"The source export truncated the bibliography for {pid}.")
            listing(g, sorted(result.shared), args.limit)
        elif args.command == "path":
            found = g.path(args.left, args.right, args.either)
            if found is None:
                print("No chain in this collection for the selected direction.")
                if not args.either:
                    print("Retry with --either to follow citations in both directions.")
            else:
                print(f"{len(found)-1} hops\n{record(g, found[0])}")
                for left, right in zip(found, found[1:]):
                    print(f"  {g.hop_label(left, right)}  {record(g, right)}")
        elif args.command == "stats":
            sizes = g.components()
            print(f"{len(g.papers):,} metadata records; {len(g.ids)-len(g.papers):,} reference-only IDs")
            print(f"{g.edge_count:,} directed citations; {len(sizes)} weak components")
            print(f"Largest component: {max(sizes, default=0):,} of {len(g.ids):,} nodes")
        else:
            from .web import serve
            serve(g, args.port)
    except (ValueError, OSError) as error:
        parser.exit(2, f"Explorer: {error}\n")


if __name__ == "__main__":
    main()
