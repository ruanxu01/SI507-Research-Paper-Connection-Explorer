"""Interactive, offline Streamlit front end for the citation explorer."""
from hashlib import sha256
from html import escape
from pathlib import Path

import streamlit as st

from explorer import dashboard_visuals as ui
from explorer.benchmark import measure
from explorer.data import SNAPSHOT, load
from explorer.graph import CitationGraph

DEMO = ("W4312933868", "W2990957769")
ARCHIVE_HASH = "ceabc13ae2a9576febe0165172864e1a8107927ba19cc025f73fc831d98c0133"
PAGES = {"Overview": "space_dashboard", "Search papers": "search",
         "Compare": "compare_arrows", "Citation chain": "route", "Analytics": "bar_chart"}
state = st.session_state


@st.cache_resource(max_entries=2)
def collection(modified, size):
    """Share read-only indexes across reruns. Rebuild after replacing the file."""
    graph = CitationGraph(load())
    return graph, sha256(SNAPSHOT.read_bytes()).hexdigest()


def go(page, **changes):
    state.update(page=page, scroll_top=True, **changes)


def sidebar(g):
    with st.sidebar:
        mark = ui.svg_image("""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 40 40">
        <rect width="40" height="40" rx="12" fill="#076e60"/>
        <path d="M11 13L20 28L30 11Z" fill="none" stroke="#e8ffea" stroke-width="2"/>
        <circle cx="11" cy="13" r="4" fill="#fff"/><circle cx="20" cy="28" r="4" fill="#fff"/>
        <circle cx="30" cy="11" r="4" fill="#ffc871"/></svg>""", "")
        st.html(f"""<div class="brand"><div style="width:39px">{mark}</div>
        <div>Citation Explorer<small>Research papers</small></div></div>""")
        st.html('<div class="eyebrow">Workspace</div>')
        with st.container(gap="xxsmall"):
            for page, icon in PAGES.items():
                st.button(page, icon=f":material/{icon}:", on_click=go, args=(page,),
                          type="primary" if state.page == page else "tertiary", width="stretch")
        st.html(f"""<div class="source"><div class="eyebrow">Data source</div>
            <strong>OpenAlex</strong><br>{len(g.papers):,} papers with metadata<br>
            <span>●</span> Offline snapshot</div>""")
        with st.expander("Coverage & limits"):
            st.write(f"{len(g.ids)-len(g.papers):,} works have IDs only. "
                     f"{sum(p.truncated for p in g.papers.values()):,} bibliographies are flagged as truncated. "
                     "Missing citations can change both overlap and shortest paths.")
            st.caption("Counts reflect only this collection. A citation does not imply agreement.")


def ranked(g, ids):
    return sorted(ids, key=lambda pid: (-len(g.citing(pid)), pid))


def overview(g, archived):
    ui.heading("Collection overview", "Explore connections across diffusion models, graph neural networks and large language models.")
    ui.metrics([("Papers", f"{len(g.papers):,}", "With metadata"),
                ("Graph nodes", f"{len(g.ids):,}", "Including ID-only works"),
                ("Citations", f"{g.edge_count:,}", "Directed links"),
                ("Largest group", f"{g.components()[0]/len(g.ids):.1%}", "Either direction")])
    if archived:
        with st.container(key="feature", border=True):
            intro, diagram = st.columns([1, 1.12], vertical_alignment="center", gap="medium")
            with intro:
                st.html('<div class="eyebrow">Featured connection</div>'
                        '<div class="question">What links latent diffusion and SuperGlue?</div>'
                        '<div class="description">One generates images. The other matches features. '
                        'Of 99 distinct references in their recorded bibliographies, they share just one.</div>')
                st.button("Explore this pair", type="primary", icon=":material/arrow_forward:",
                          icon_position="right", on_click=go, args=("Compare",), kwargs={"pair": DEMO})
            with diagram:
                ui.network_example(g, *DEMO)
    left, right = st.columns(2, gap="medium")
    with left:
        st.subheader("Most cited papers")
        st.caption("Incoming citations by OpenAlex ID. Titles can repeat.")
        for pid in ranked(g, g.papers)[:5]:
            p = g.papers[pid]
            with st.container(key=f"rank_{pid}"):
                title, count = st.columns([5, 1], vertical_alignment="center")
                title.button(p.title, key=f"open_{pid}", help=f"{p.year} · {pid}", type="tertiary",
                             on_click=go, args=("Search papers",), kwargs={"query": pid, "year": "All years"})
                count.html(f'<div class="count">{len(g.citing(pid))}</div>')
    with right:
        st.subheader("Publication years")
        st.caption("Papers with a recorded year")
        ui.histogram((p.year for p in g.papers.values() if p.year), "Year")


def table(g, ids):
    """Keep boundary IDs and separate versions identifiable in every table."""
    rows = []
    for pid in ids:
        p = g.papers.get(pid)
        rows.append({"Paper": p.title if p else "ID only", "Year": p.year if p else None,
                     "Local citers": len(g.citing(pid)), "OpenAlex ID": pid})
    if rows:
        st.dataframe(rows, hide_index=True, width="stretch", placeholder="—",
                     column_config={"Year": st.column_config.NumberColumn(format="%d"),
                                    "Paper": st.column_config.TextColumn(width="large")})
    else:
        st.caption("No recorded works in this list.")


def label(g, pid):
    p = g.papers.get(pid)
    if p:
        return f"{p.title} · {p.year or 'Unknown year'} · {pid}"
    return pid


def search(g):
    ui.heading("Search papers", "Look up a title fragment, OpenAlex ID or OpenAlex work URL.")
    # Persist filters when navigating from a result into a comparison and back.
    query, year, order = st.columns([2.3, 1, 1.25])
    state.setdefault("search_term", state.get("query", ""))
    state.setdefault("year_filter", state.get("year", "All years"))
    term = query.text_input("Title or ID", key="search_term", placeholder="Try latent diffusion",
                            icon=":material/search:")
    years = ["All years"] + sorted({p.year for p in g.papers.values() if p.year}, reverse=True)
    selected = year.selectbox("Year", years, key="year_filter")
    sort = order.selectbox("Sort by", ["Local citers", "Title", "Newest first"])
    state.query, state.year = term, selected
    ids = g.search(term) if term.strip() else sorted(g.papers, key=lambda i: (g.title(i).casefold(), i))
    if selected != "All years":
        ids = [i for i in ids if i in g.papers and g.papers[i].year == selected]
    if sort == "Local citers":
        ids = ranked(g, ids)
    if sort == "Newest first":
        ids.sort(key=lambda i: -(g.papers[i].year or 0) if i in g.papers else 0)
    if not ids:
        st.info("No matching papers. Try a shorter title or choose All years.")
        return
    pid = st.selectbox(f"Inspect a result · {len(ids):,} found", ids, format_func=lambda i: label(g, i))
    p = g.papers.get(pid)
    with st.container(border=True):
        st.html(f'<div class="eyebrow">{escape(pid)} · {(p.year or "Year unknown") if p else "ID only"}</div>'
                f'<div class="paper-title">{escape(g.title(pid))}</div>')
        if not p:
            st.info("Only the ID was collected. The bibliography is unknown.")
        elif p.truncated:
            st.warning("The archive flags this bibliography as truncated.")
        with st.container(horizontal=True):
            partner = state.pair[1] if state.pair[1] != pid else state.pair[0]
            if p:
                st.button("Compare references", on_click=go, args=("Compare",),
                          kwargs={"pair": (pid, partner)}, type="primary")
            st.button("Start a chain", on_click=go, args=("Citation chain",),
                      kwargs={"pair": (pid, partner)})
            st.link_button("Open in OpenAlex", f"https://openalex.org/{pid}")
        refs, citers = g.references(pid), g.citing(pid)
        outgoing, incoming = st.tabs([f"References ({len(refs)})" if p else "References (unknown)",
                                      f"Local citers ({len(citers)})"])
        with outgoing:
            if p:
                table(g, ranked(g, refs))
            else:
                st.caption("Reference list unavailable.")
        with incoming:
            table(g, ranked(g, citers))
    with st.expander("All matching papers"):
        table(g, ids)


def pair_picker(g, path):
    ids = sorted(g.papers, key=lambda i: (g.title(i).casefold(), i))
    if path:
        st.caption("Pick a title or paste an ID, including an ID-only reference. Press Enter to confirm.")
    picks = []
    for col, pid, name in zip(st.columns(2), state.pair, ("First paper", "Second paper")):
        options = ids if pid in g.papers else [pid, *ids]
        key = f"{state.page}_{name}"
        state.setdefault(key, pid)
        value = col.selectbox(name, options, key=key, format_func=lambda i: label(g, i),
                              accept_new_options=path)
        picks.append(value)
    try:
        a, b = map(g.resolve, picks)
    except ValueError as exc:
        st.error(str(exc))
        return None
    state.pair = (a, b)
    return a, b


def compare(g):
    ui.heading("Compare bibliographies", "Which earlier works do two papers draw on?")
    pair = pair_picker(g, False)
    if not pair:
        return
    a, b = pair
    if not all(pid in g.papers for pid in pair):
        st.info("Select two works with metadata. ID-only works have no known bibliography.")
        return
    result = g.compare(a, b)
    score = "Undefined" if result.jaccard is None else f"{result.jaccard:.2%}"
    ui.metrics([("Shared references", len(result.shared), "In both lists"),
                ("Distinct references", result.union_size, "In either list"),
                ("Jaccard overlap", score, "Shared divided by distinct")])
    ui.overlap(g, a, b, result)
    if any(g.papers[i].truncated for i in pair):
        st.warning("At least one bibliography is truncated. Overlap covers observed references only.")
    if result.shared:
        st.subheader("Shared works")
        table(g, ranked(g, result.shared))
    else:
        st.info("These papers have no shared references in this snapshot.")
    st.button("Trace this connection", type="primary", on_click=go, args=("Citation chain",),
              kwargs={"direction": "Either direction"})


def chain(g):
    ui.heading("Citation chain", "Find a shortest route between two works using breadth-first search.")
    pair = pair_picker(g, True)
    state.setdefault("path_mode", state.get("direction", "Either direction"))
    direction = st.radio("Traversal", ["Follow references", "Either direction"], horizontal=True,
                         key="path_mode")
    state.direction = direction
    if not pair:
        return
    route = g.path(*pair, either=direction == "Either direction")
    if route is None:
        st.info("No chain found in this direction. Try Either direction." if direction == "Follow references"
                else "No chain connects these works in this snapshot.")
        return
    hops = len(route) - 1
    st.subheader(f"{hops} citation {'hop' if hops == 1 else 'hops'}")
    st.caption("Read from top to bottom. Each arrow points toward the cited paper.")
    ui.trail(g, route)
    st.caption("This is one shortest route in the snapshot. Missing references may hide shorter routes.")
    if all(i in g.papers for i in pair):
        st.button("Compare these papers", on_click=go, args=("Compare",))


def analytics(g, archived):
    ui.heading("Collection analytics", "Explore coverage, citation patterns and the cost of finding a path.")
    sizes = g.components()
    ui.metrics([("Connected groups", len(sizes), "Ignoring citation direction"),
                ("Largest group", f"{sizes[0]:,}", "Works including ID-only records"),
                ("Isolates", sizes.count(1), "No recorded links"),
                ("Truncated lists", sum(p.truncated for p in g.papers.values()), "Flagged by the source")])
    left, right = st.columns(2, gap="medium")
    with left:
        st.subheader("Local citation distribution")
        st.caption("Number of papers in each incoming citation range")
        ui.citation_distribution(len(g.citing(pid)) for pid in g.papers)
    with right:
        st.subheader("Connected components")
        st.caption("Group sizes, including works without metadata")
        st.dataframe([{"Group": i, "Works": size, "Share": f"{size/len(g.ids):.3%}"}
                      for i, size in enumerate(sizes, 1)], hide_index=True, width="stretch")
    if archived:
        st.subheader("What did reference enrichment change?")
        st.write("The largest connected group grew from **45 of 150 papers (30.0%)** to "
                 "**710 of 715 (99.3%)**. Both counts use only works with metadata and links between them.")
        st.caption("The archive deliberately follows references. This connected sample may overrepresent well-linked research.")
    st.divider()
    st.subheader("Indexed BFS vs. flat scan")
    st.write("Run the same directed search on nested samples. Each run checks every reachable "
             "distance and times each method three times. The full scan may take several seconds.")
    if st.button("Run benchmark", icon=":material/play_arrow:", type="primary"):
        with st.spinner("Checking distances and measuring both methods…"):
            state.results = list(measure(g.papers.values()))
    if "results" in state:
        rows = state.results
        last = rows[-1]
        st.write(f"Both methods reached **{last['reached']:,} works** from {last['start']} at full scale. "
                 f"The index supplied **{last['visits']:,} entries**. The flat scan checked "
                 f"**{last['checks']:,} pairs**.")
        ui.timings(rows)
        st.dataframe([{"Papers": r["records"], "Indexed visits": r["visits"], "Pair checks": r["checks"],
                       "Indexed (ms)": round(r["indexed_ms"], 3), "Flat (ms)": round(r["flat_ms"], 3)}
                      for r in rows], hide_index=True, width="stretch")
        st.caption("Median elapsed times on this machine exclude graph construction and file loading.")


def main():
    st.set_page_config(page_title="Citation Explorer", page_icon=":material/hub:", layout="wide")
    st.html(Path(__file__).parent / "explorer" / "dashboard.css")
    try:
        info = SNAPSHOT.stat()
        g, digest = collection(info.st_mtime_ns, info.st_size)
        if not g.papers:
            raise ValueError("The snapshot contains no metadata records.")
    except (OSError, KeyError, ValueError) as exc:
        st.error(f"Could not load the collection. Restore data/papers.jsonl and reload. {exc}")
        return
    archived = digest == ARCHIVE_HASH
    if state.get("snapshot") != digest:
        ids = list(g.papers)
        state.clear()
        state.update(snapshot=digest, page="Overview",
                     pair=DEMO if archived else (ids[0], ids[-1]))
    sidebar(g)
    if state.page == "Overview":
        overview(g, archived)
    elif state.page == "Search papers":
        search(g)
    elif state.page == "Compare":
        compare(g)
    elif state.page == "Citation chain":
        chain(g)
    elif state.page == "Analytics":
        analytics(g, archived)
    if state.pop("scroll_top", False):
        # Streamlit preserves scroll on widget reruns. Only reset it for page changes.
        # This literal contains no query text, paper metadata or other user input.
        st.html('<script>document.querySelector(".stMain")?.scrollTo(0, 0)</script>',
                unsafe_allow_javascript=True)


if __name__ == "__main__":
    main()
