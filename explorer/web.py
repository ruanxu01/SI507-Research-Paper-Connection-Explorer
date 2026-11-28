"""A local, server-rendered interface. All navigation uses bookmarkable GET requests."""
from html import escape
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlencode, urlsplit

STYLE = Path(__file__).with_name("style.css").read_text(encoding="utf-8")
DEMO = ("W4312933868", "W2990957769")
SECTIONS = {"/": "Search", "/compare": "Compare", "/path": "Find a chain", "/collection": "Collection"}


def link(path, label, **params):
    target = path + ("?" + urlencode(params) if params else "")
    return f'<a href="{escape(target)}">{escape(label)}</a>'


def work_link(g, pid):
    paper = g.papers.get(pid)
    detail = f"{paper.year or 'Year unknown'} · {pid}" if paper else "ID only"
    return link("/paper", g.title(pid), id=pid) + f'<span class="pid">{detail}</span>'


def works(g, ids):
    return '<ul class="works">' + "".join(f"<li>{work_link(g, pid)}</li>" for pid in ids) + "</ul>"


def overview(g):
    numbers = [(len(g.papers), "works with metadata"), (len(g.ids) - len(g.papers), "ID-only references"),
               (g.edge_count, "recorded citations")]
    return '<div class="numbers">' + "".join(
        f"<div><strong>{n:,}</strong>{label}</div>" for n, label in numbers) + "</div>"


def search_page(g, params):
    q = params.get("q", "")
    body = ('<h1>Research-Paper Connection Explorer</h1>'
            '<p class="lead">Find a paper, follow its references, and see how two bibliographies connect.</p>'
            '<form class="row" action="/"><label>Paper title or OpenAlex ID'
            f'<input type="search" name="q" value="{escape(q)}" placeholder="e.g. graph attention" required></label>'
            '<button>Search papers</button></form>')
    if q.strip():
        matches = g.search(q)
        offset = max(0, int(params.get("offset", "0")))
        body += f"<h2>{len(matches):,} matching works</h2>" + works(g, matches[offset:offset+25])
        if not matches:
            body += "<p>Try a shorter title fragment or paste the OpenAlex work ID.</p>"
        if offset >= 25:
            body += link("/", "Previous 25", q=q, offset=offset-25) + " "
        if offset + 25 < len(matches):
            body += link("/", "Next 25", q=q, offset=offset+25)
    else:
        body += overview(g)
        if set(DEMO) <= g.papers.keys():
            a, b = DEMO
            body += ('<section class="panel"><h2>What connects latent diffusion and SuperGlue?</h2>'
                     '<p>One paper synthesizes images. The other matches image features. '
                     'Explore the reference that both papers cite.</p>'
                     + link("/compare", "Compare their bibliographies", left=a, right=b) + " · "
                     + link("/path", "Trace the chain", left=a, right=b, mode="either") + "</section>")
    return body


def paper_page(g, params):
    pid = g.resolve(params.get("id", ""))
    paper = g.papers.get(pid)
    body = (f"<h1>{escape(g.title(pid))}</h1><p>{pid} · "
            + link("https://openalex.org/" + pid, "Open in OpenAlex") + "</p>")
    if paper:
        if paper.year:
            body += f"<p>Published in {paper.year}.</p>"
        if paper.truncated:
            body += "<p>The source export truncated this paper's reference list.</p>"
        body += link("/compare", "Compare this bibliography", left=pid) + " · "
    else:
        body += "<p>Only the reference ID was collected. Its bibliography is unknown.</p>"
    body += link("/path", "Start a chain here", left=pid)
    for label, ids in (("Observed references", g.references(pid)), ("Local citing works", g.citing(pid))):
        ids = sorted(ids, key=lambda i: (i not in g.papers, g.title(i).casefold(), i))
        body += f"<h2>{label} ({len(ids):,})</h2>" + works(g, ids)
    return body


def pair_page(g, path, params):
    is_path = path == "/path"
    left, right = params.get("left", ""), params.get("right", "")
    mode = params.get("mode", "directed")
    if mode not in ("either", "directed"):
        raise ValueError("Choose a supported traversal direction")
    heading = "Find a citation chain" if is_path else "Compare bibliographies"
    description = ("Find the fewest recorded citation hops between two works." if is_path else
                   "See which recorded references appear in both papers and how much of their bibliographies overlap.")
    body = f'<h1>{heading}</h1><p class="lead">{description}</p><form action="{path}"><div class="row">'
    # A visible title is unambiguous even when several works have the same title.
    options = {f"{p.title} [{p.id}]": p.id for p in g.papers.values()}
    def picker(label, name, value):
        return (f'<label>{label}<input name="{name}" list="papers" value="{escape(value)}" '
                'placeholder="Type a title or paste an ID" required></label>')
    body += picker("Starting paper" if is_path else "First paper", "left", left)
    body += picker("Destination paper" if is_path else "Second paper", "right", right)
    body += '</div><datalist id="papers">' + "".join(
        f'<option value="{escape(label)}"></option>' for label in sorted(options)) + "</datalist>"
    if is_path:
        body += '<p><label>Traversal direction<select name="mode">'
        for value, label in (("directed", "Follow references"), ("either", "Allow either direction")):
            selected = " selected" if value == mode else ""
            body += f'<option value="{value}"{selected}>{label}</option>'
        body += "</select></label></p>"
    body += f"<p><button>{'Find shortest chain' if is_path else 'Compare papers'}</button></p></form>"
    if not (left and right):
        return body
    a, b = g.resolve(options.get(left, left)), g.resolve(options.get(right, right))
    if is_path:
        found = g.path(a, b, either=mode == "either")
        if found is None:
            body += "<h2>No chain found</h2><p>These works are disconnected under the selected direction in this collection.</p>"
            if mode == "directed":
                body += link("/path", "Try either direction", left=a, right=b, mode="either")
        else:
            hops = len(found) - 1
            body += f'<h2>{hops} citation {"hop" if hops == 1 else "hops"}</h2><ol class="trail">'
            body += f"<li>{work_link(g, found[0])}</li>"
            for source, target in zip(found, found[1:]):
                body += f'<li><span class="relation">{g.hop_label(source, target)}</span>{work_link(g, target)}</li>'
            body += "</ol>"
    else:
        result = g.compare(a, b)
        score = "undefined (both lists are empty)" if result.jaccard is None else f"{result.jaccard:.1%}"
        label = "reference" if len(result.shared) == 1 else "references"
        body += (f"<h2>{len(result.shared)} shared {label}</h2><p>{work_link(g, a)} and {work_link(g, b)} "
                 f"have {result.union_size} distinct observed references between them. Jaccard overlap is {score}.</p>")
        if g.papers[a].truncated or g.papers[b].truncated:
            body += '<p class="note">The archive flags at least one of these bibliographies as truncated.</p>'
        body += works(g, sorted(result.shared, key=lambda i: (i not in g.papers, g.title(i), i)))
        body += link("/path", "Explore a chain between these papers", left=a, right=b, mode="either")
    return body


def collection_page(g):
    sizes = g.components()
    ranked = sorted(g.papers, key=lambda pid: (-len(g.citing(pid)), pid))[:10]
    body = ("<h1>The collection</h1>" + overview(g) + "<h2>How connected is it?</h2>"
            f"<p>{max(sizes, default=0):,} of {len(g.ids):,} nodes belong to the largest group reachable "
            f"in either direction. There are {len(sizes):,} such groups.</p>"
            "<h2>Most cited works with metadata in this collection</h2><ol>")
    body += "".join(f"<li>{work_link(g, pid)} · {len(g.citing(pid))} local citing works</li>" for pid in ranked)
    return body + "</ol><p>Rankings count incoming edges from this collection. Different OpenAlex IDs can represent different versions of the same paper.</p>"


def render(g, target):
    parsed = urlsplit(target)
    params = {k: v[0] for k, v in parse_qs(parsed.query).items()}
    path = parsed.path
    status = 200
    try:
        if path == "/":
            body = search_page(g, params)
        elif path == "/paper":
            body = paper_page(g, params)
        elif path in ("/compare", "/path"):
            body = pair_page(g, path, params)
        elif path == "/collection":
            body = collection_page(g)
        else:
            status, body = 404, "<h1>Page not found</h1>"
    except ValueError as error:
        status = 400
        body = "<h1>Check your input</h1><p>" + escape(str(error)) + "</p>" + link("/", "Find a paper")
    nav = "".join(f'<a href="{url}"' + (' aria-current="page"' if path == url else '') + f'>{label}</a>'
                  for url, label in SECTIONS.items())
    return status, (f'<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" '
                    f'content="width=device-width,initial-scale=1"><title>{SECTIONS.get(path,"Paper")} | Citation Explorer</title>'
                    f'<style>{STYLE}</style><header><nav aria-label="Main"><a class="brand" href="/">Citation Explorer</a>'
                    f'{nav}</nav></header><main>{body}</main><footer>Source: OpenAlex · Results describe recorded links '
                    'within the loaded collection.</footer></html>')


def handler_for(graph):
    """Bind an immutable collection to a standard-library HTTP request handler."""
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            status, document = render(graph, self.path)
            data = document.encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
    return Handler


def serve(graph, port):
    handler = handler_for(graph)
    with ThreadingHTTPServer(("127.0.0.1", port), handler) as server:
        print(f"Open http://127.0.0.1:{server.server_port} in your browser. Press Ctrl+C to stop.", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
