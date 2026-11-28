"""Rebuild the pinned collection, or fetch a new topic from OpenAlex."""
import argparse
import json
import os
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from .data import SNAPSHOT, consolidate, save

ARCHIVE = ("https://raw.githubusercontent.com/neilmorse/paper_start/"
           "17038f233425023ab0593bc07d21b698ba22bd02/public/data/demo/")
TOPICS = ("diffusion-model", "graph-neural-network", "large-language-model")


def get_json(url, headers=None):
    with urlopen(Request(url, headers=headers or {}), timeout=45) as response:
        return json.load(response)


def archive_rows(directory=None, *, include_enrichment=True):
    for topic in TOPICS:
        for suffix in (("", "-refs") if include_enrichment else ("",)):
            name = topic + suffix + ".json"
            if directory is None:
                page = get_json(ARCHIVE + name)
            else:
                page = json.loads((directory / name).read_text(encoding="utf-8"))
            yield from page["results"]


def live_rows(query, limit, fetch=get_json):
    """Use cursor pagination. Stop after limit source rows or an exhausted cursor."""
    headers = {}
    if key := os.environ.get("OPENALEX_API_KEY"):
        headers["Authorization"] = "Bearer " + key
    cursor = "*"
    seen = set()
    while cursor and limit > 0:
        if cursor in seen:
            raise ValueError("OpenAlex returned a repeated cursor")
        seen.add(cursor)
        params = urlencode({"search": query, "cursor": cursor, "per_page": min(100, limit),
                            "select": "id,title,publication_year,referenced_works"})
        page = fetch("https://api.openalex.org/works?" + params, headers)
        rows = page["results"][:limit]
        yield from rows
        if not rows:
            break
        limit -= len(rows)
        cursor = page["meta"]["next_cursor"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--archive-dir", type=Path, help="directory containing the six pinned JSON files")
    mode.add_argument("--query", help="collect a new topic from the live API")
    parser.add_argument("--limit", type=int, default=1000, help="maximum live source records")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if args.limit < 1 or (args.query is not None and not args.query.strip()):
        parser.error("provide a positive limit and a nonblank query")
    if args.query and (args.output is None or args.output.resolve() == SNAPSHOT.resolve()):
        parser.error("choose a separate --output path for a live collection")
    output = args.output or SNAPSHOT
    rows = live_rows(args.query, args.limit) if args.query else archive_rows(args.archive_dir)
    try:
        papers = consolidate(rows)
        if not papers:
            parser.error("source returned no works")
        save(papers, output)
    except (OSError, ValueError, KeyError) as error:
        parser.exit(1, f"Collection failed: {error}\n")
    print(f"Wrote {len(papers):,} work records to {output}")


if __name__ == "__main__":
    main()
