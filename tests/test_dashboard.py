"""Drive the Streamlit app through its actual widgets against the frozen collection."""
from pathlib import Path

import pytest

# The original interfaces and their tests remain usable without the dashboard extras.
AppTest = pytest.importorskip("streamlit.testing.v1").AppTest
APP = Path(__file__).resolve().parents[1] / "streamlit_app.py"


@pytest.fixture
def app():
    result = AppTest.from_file(str(APP), default_timeout=25).run()
    assert not result.exception
    return result


def click(app, label):
    next(b for b in app.button if b.label == label).click().run()
    assert not app.exception


def html(app):
    return "\n".join(h.value for h in app.get("html"))


def test_demo_transfers_pair_and_respects_direction(app):
    assert "13,458" in html(app)
    assert 'alt="Both papers cite Attention Is All You Need' in html(app)
    click(app, "Explore this pair")
    assert "1.01%" in html(app) and "truncated" in app.warning[0].value
    assert list(app.dataframe[0].value["OpenAlex ID"]) == ["W2626778328"]
    click(app, "Trace this connection")
    assert [s.value for s in app.selectbox] == ["W4312933868", "W2990957769"]
    assert app.subheader[0].value == "2 citation hops"
    assert "↓</b>cites" in html(app) and "↑</b>is cited by" in html(app)
    app.radio[0].set_value("Follow references").run()
    assert "No chain" in app.info[0].value
    assert 'class="trail"' not in html(app)
    app.selectbox[0].select("W2990957769").run()
    assert app.subheader[0].value == "0 citation hops"


def test_search_filter_and_handoff(app):
    click(app, "Search papers")
    app.text_input[0].input("latent diffusion").run()
    assert "W4312933868" in html(app)
    assert "truncated" in app.warning[0].value
    app.selectbox[0].select(2020).run()
    assert "No matching papers" in app.info[0].value
    app.selectbox[0].select(2022).run()
    assert len(app.dataframe[0].value) == 50
    click(app, "Compare references")
    assert app.selectbox[0].value == "W4312933868"
    click(app, "Search papers")
    assert app.text_input[0].value == "latent diffusion"
    assert app.selectbox[0].value == 2022


def test_boundary_record_and_unknown_id(app):
    click(app, "Search papers")
    app.text_input[0].input("https://openalex.org/w1909320841").run()
    assert "ID only" in html(app)
    assert "Compare references" not in [b.label for b in app.button]
    click(app, "Start a chain")
    assert app.selectbox[0].value == "W1909320841"
    assert "Compare these papers" not in [b.label for b in app.button]
    click(app, "Compare")
    assert "ID-only" in app.info[0].value
    app.selectbox[0].select("W4312933868").run()
    assert "1.01%" in html(app)
    click(app, "Search papers")
    app.text_input[0].input("W9999999999999999").run()
    assert "No matching papers" in app.info[0].value


def test_ranked_result_opens_distinct_work(app):
    app.button(key="open_W1522301498").click().run()
    assert app.text_input[0].value == "W1522301498"
    assert "Adam: A Method" in html(app)
    click(app, "Start a chain")
    assert app.selectbox[0].value == "W1522301498"


def test_analytics_and_benchmark(app, monkeypatch):
    from explorer import benchmark
    from explorer.data import Paper

    # Exercise the real timing/comparison logic on a small fixed graph in CI.
    original = benchmark.measure
    papers = [Paper(f"W{i}", str(i), 2020, ("W999",)) for i in range(55)]
    monkeypatch.setattr(benchmark, "measure", lambda _: original(papers))
    click(app, "Analytics")
    assert list(app.dataframe[0].value["Works"]) == [13440, 15, 1, 1, 1]
    click(app, "Run benchmark")
    results = app.dataframe[1].value
    assert list(results["Papers"]) == [50, 55]
    assert list(results["Indexed visits"]) == [1, 1]
    assert list(results["Pair checks"]) == [100, 110]
