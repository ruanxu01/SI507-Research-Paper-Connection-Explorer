"""Normalize OpenAlex metadata and load the frozen JSON-lines collection."""
import json
import re
from dataclasses import asdict, dataclass
from pathlib import Path
from tempfile import NamedTemporaryFile

SNAPSHOT = Path(__file__).resolve().parents[1] / "data" / "papers.jsonl"
ID = re.compile(r"(?:https?://openalex\.org/)?(W[0-9]+)", re.IGNORECASE)


def work_id(value):
    """Accept a bare work ID or an OpenAlex work URL."""
    match = ID.fullmatch(value.strip()) if isinstance(value, str) else None
    if not match:
        raise ValueError(f"Invalid OpenAlex work ID: {value!r}")
    return match[1].upper()


@dataclass(frozen=True)
class Paper:
    """One metadata record. References are sorted unique IDs excluding its own ID."""
    id: str
    title: str
    year: int | None
    references: tuple[str, ...]
    truncated: bool = False

    @classmethod
    def from_openalex(cls, row):
        pid = work_id(row["id"])
        refs = row.get("referenced_works")
        if refs is not None and not isinstance(refs, list):
            raise ValueError(f"Expected a list of references for {pid}")
        cleaned = {work_id(ref) for ref in refs or []} - {pid}
        title = (row.get("title") or row.get("display_name") or "").strip()
        return cls(pid, title or "[Untitled work]", row.get("publication_year"),
                   tuple(sorted(cleaned)), bool(row.get("refsTruncated")))


def consolidate(rows):
    """Keep first metadata, union observed references, retain any truncation flag."""
    papers = {}
    for row in rows:
        paper = Paper.from_openalex(row)
        old = papers.get(paper.id)
        if old:
            paper = Paper(old.id, old.title, old.year, tuple(sorted(
                set(old.references).union(paper.references))), old.truncated or paper.truncated)
        papers[paper.id] = paper
    return tuple(papers[key] for key in sorted(papers))


def save(papers, path):
    """Replace a snapshot only after all records have been serialized successfully."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = None
    try:
        with NamedTemporaryFile(mode="w", encoding="utf-8", newline="\n",
                                dir=path.parent, delete=False) as out:
            tmp = Path(out.name)
            for paper in papers:
                out.write(json.dumps(asdict(paper), ensure_ascii=False, separators=(",", ":")) + "\n")
        tmp.replace(path)
    finally:
        if tmp:
            tmp.unlink(missing_ok=True)


def load(path=SNAPSHOT):
    with Path(path).open(encoding="utf-8") as source:
        for line in source:
            row = json.loads(line)
            yield Paper(row["id"], row["title"], row["year"], tuple(row["references"]), row["truncated"])
