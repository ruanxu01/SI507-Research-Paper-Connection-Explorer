"""Check source normalization, pagination and the all-or-nothing snapshot write."""
from urllib.parse import parse_qs, urlsplit

import pytest

from explorer.collect import live_rows
from explorer.data import Paper, consolidate, load, save, work_id


def test_duplicates_are_merged_and_reference_only_ids_survive(tmp_path):
    rows = [
        {"id": "https://openalex.org/W1", "title": "  First title ", "publication_year": 2019,
         "referenced_works": ["w1", "W2", "https://openalex.org/W2"], "refsTruncated": True},
        {"id": "w1", "title": "Other version of title", "referenced_works": ["W3", "W2"]},
        {"id": "W4", "display_name": "Fallback", "referenced_works": None},
        {"id": "W5"},
    ]
    papers = consolidate(rows)
    assert papers == (Paper("W1", "First title", 2019, ("W2","W3"), True),
                      Paper("W4", "Fallback", None, ()), Paper("W5", "[Untitled work]", None, ()))
    path = tmp_path / "collection.jsonl"
    save(papers, path)
    assert list(load(path)) == list(papers)


@pytest.mark.parametrize("bad", [None, "A42", "W12suffix", "https://example.com/W1"])
def test_invalid_id_cannot_create_a_node(bad):
    with pytest.raises(ValueError):
        work_id(bad)


def test_reject_malformed_reference_container():
    with pytest.raises(ValueError, match="list"):
        consolidate([{"id": "W1", "referenced_works": "W200"}])


def test_failed_write_preserves_existing_snapshot(tmp_path):
    path = tmp_path / "collection.jsonl"
    path.write_bytes(b"original")
    def failing_records():
        yield Paper("W1", "A", 2020, ())
        raise ValueError("incomplete source")
    with pytest.raises(ValueError, match="incomplete"):
        save(failing_records(), path)
    assert path.read_bytes() == b"original"
    assert list(tmp_path.iterdir()) == [path]


def test_cursor_pagination_preserves_query_respects_limit_and_auth(monkeypatch):
    monkeypatch.setenv("OPENALEX_API_KEY", "unit-test")
    calls = []
    def fetch(url, headers):
        params = parse_qs(urlsplit(url).query)
        assert params["search"] == ["graphs & language"]
        assert "api_key" not in params
        assert headers["Authorization"] == "Bearer unit-test"
        calls.append((params["cursor"][0], params["per_page"][0]))
        if len(calls) == 1:
            return {"results": [{"id":"W1"}], "meta":{"next_cursor":"abc+/="}}
        return {"results": [{"id":"W2"}, {"id":"W3"}], "meta":{"next_cursor":None}}
    assert list(live_rows("graphs & language", 2, fetch)) == [{"id":"W1"}, {"id":"W2"}]
    assert calls == [("*","2"), ("abc+/=","1")]


def test_cursor_exhaustion_and_repeated_token():
    def empty(url, headers):
        return {"results":[], "meta":{"next_cursor":"*"}}
    assert list(live_rows("graphs", 100, empty)) == []
    def repeating(url, headers):
        return {"results":[{"id":"W1"}], "meta":{"next_cursor":"*"}}
    with pytest.raises(ValueError, match="repeated cursor"):
        list(live_rows("graphs", 200, repeating))
