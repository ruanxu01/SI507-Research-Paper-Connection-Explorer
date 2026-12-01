"""Exercise public entry points with the committed dataset and real paper IDs."""
from html.parser import HTMLParser
from io import BytesIO
from urllib.parse import urlencode

import pytest

from explorer.__main__ import main
from explorer.data import Paper, load, save
from explorer.graph import CitationGraph
from explorer.web import DEMO, handler_for, render


@pytest.fixture(scope="module")
def graph():
    return CitationGraph(load())


def test_offline_demo(graph):
    a, b = DEMO
    assert graph.compare(a, b).shared == {"W2626778328"}
    assert graph.path(a, b) is None
    assert graph.path(a, b, True) == [a, "W2626778328", b]
    assert sum(graph.components()) == len(graph.ids)
    assert graph.edge_count == sum(len(graph.citing(pid)) for pid in graph.ids)


@pytest.mark.parametrize("args,expected", [
    (["stats"], "28,356 directed citations"),
    (["search", "graph attention"], "W2766453196"),
    (["paper", DEMO[0], "--limit", "1"], "truncated"),
    (["compare", *DEMO], "1 shared / 99 distinct"),
    (["path", *DEMO, "--either"], "is cited by"),
    (["path", *DEMO], "No chain"),
])
def test_cli(args, expected, capsys):
    main(args)
    assert expected in capsys.readouterr().out


def test_cli_compare_identifies_truncated_bibliographies(tmp_path, capsys):
    data = tmp_path / "papers.jsonl"
    save([Paper("W1", "First", None, ("W3",), True),
          Paper("W2", "Second", None, ("W3",))], data)
    main(["--data", str(data), "compare", "W2", "https://openalex.org/w1"])
    output = capsys.readouterr().out
    assert "1 shared / 1 distinct" in output
    assert "truncated the bibliography for W1." in output
    assert "truncated the bibliography for W2." not in output
    main(["--data", str(data), "compare", "W2", "W2"])
    assert "truncated" not in capsys.readouterr().out


def test_cli_path_retry_hint_depends_on_direction_and_result(tmp_path, capsys):
    data = tmp_path / "papers.jsonl"
    save([Paper("W1", "Source", None, ("W2",)),
          Paper("W3", "Isolated", None, ())], data)
    path = ["--data", str(data), "path"]
    main([*path, "W2", "W1"])
    assert "Retry with --either" in capsys.readouterr().out
    main([*path, "W2", "W1", "--either"])
    assert "is cited by" in capsys.readouterr().out
    main([*path, "W1", "W3", "--either"])
    output = capsys.readouterr().out
    assert "No chain" in output and "--either" not in output
    main([*path, "W1", "W2"])
    assert "--either" not in capsys.readouterr().out


def test_unknown_paper_is_user_error(capsys):
    with pytest.raises(SystemExit) as exc:
        main(["paper", "W999999999999999999"])
    assert exc.value.code == 2
    assert "outside this collection" in capsys.readouterr().err


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.urls = []

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            self.urls.append(dict(attrs)["href"])


def test_browser_demo_links_render_actionable_results(graph):
    status, home = render(graph, "/")
    assert status == 200
    links = Links()
    links.feed(home)
    for path, expected in [("/compare?", "1 shared reference</h2>"), ("/path?", "2 citation hops")]:
        target = next(url for url in links.urls if url.startswith(path))
        status, result = render(graph, target)
        assert status == 200 and expected in result
        assert "Attention Is All You Need" in result


def test_browser_controls_accept_titles_and_escape_user_text(graph):
    left, right = DEMO
    query = urlencode({"left": f"{graph.title(left)} [{left}]", "right": right})
    assert "No chain found" in render(graph, "/path?" + query)[1]
    assert "truncated" in render(graph, "/paper?id=" + left)[1]
    assert render(graph, "/unknown")[0] == 404
    assert render(graph, "/paper?id=bad")[0] == 400
    assert "<script>" not in render(graph, "/?q=%3Cscript%3E")[1]
    assert "Most cited works" in render(graph, "/collection")[1]


@pytest.mark.parametrize("target,status,expected", [
    ("/path?left=W4312933868&right=W2990957769&mode=either", 200, "2 citation hops"),
    ("/paper?id=bad", 400, "Check your input"),
    ("/no-such-page", 404, "Page not found"),
])
def test_http_request_and_response_bytes(graph, target, status, expected):
    # Exercise HTTP parsing, dispatch, headers and UTF-8 encoding without a port.
    class Connection:
        def __init__(self):
            self.sent = bytearray()

        def makefile(self, mode, buffering):
            return BytesIO(f"GET {target} HTTP/1.0\r\nHost: localhost\r\n\r\n".encode())

        def sendall(self, data):
            self.sent.extend(data)

    connection = Connection()
    handler_for(graph)(connection, ("127.0.0.1", 12345), None)
    headers, body = bytes(connection.sent).split(b"\r\n\r\n", 1)
    assert headers.startswith(f"HTTP/1.0 {status} ".encode())
    assert f"Content-Length: {len(body)}".encode() in headers
    assert b"Content-Type: text/html; charset=utf-8" in headers
    assert expected in body.decode("utf-8")
