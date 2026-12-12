# Research-Paper Connection Explorer

Shawn Ruan · University of Michigan · SI 507

What connects a paper about generating images to one about matching image features? The explorer lets you look up both bibliographies, identify their shared references and follow the shortest recorded citation chain. The bundled OpenAlex collection covers graph neural networks, diffusion models and large language models.

## Run the project

Run the commands below from the repository root. The snapshot is included. After installing dependencies, you can explore it offline without an API key.

### Streamlit dashboard

Use Python 3.11 or newer (tested with 3.13). To install the dashboard and its tests in a virtual environment on Windows PowerShell, run

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements-dev.txt
.\.venv\Scripts\python -m pytest -q
.\.venv\Scripts\python -m streamlit run streamlit_app.py
```

On macOS or Linux, run

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
python -m pytest -q
python -m streamlit run streamlit_app.py
```

Open the local URL printed by Streamlit (usually [localhost:8501](http://localhost:8501)). Stop with Ctrl+C. Add `--server.port 8502` if another app is on port 8501. For just the dashboard, install `requirements.txt` instead.

1. **Overview** shows coverage, the five most cited local records and publication years. In the example, each outer dot is a reference unique to one paper. The gold dot is the shared work.
2. **Search papers** accepts a title fragment or OpenAlex ID or URL. Press Enter, choose a year and sort order, then select a result to see its references and local citers. Separate versions may share a title. Check their IDs.
3. **Compare** shows how the observed reference lists overlap. From Overview, choose **Explore this pair** to reproduce the latent diffusion and SuperGlue comparison.
4. **Citation chain** keeps the selected pair. Choose **Trace this connection** from Compare, then switch between **Either direction** and **Follow references**. Arrows always point to the cited paper.
5. **Analytics** shows connected groups, citation counts and enrichment results. **Run benchmark** compares indexed and flat BFS on this computer and checks the full distance maps before plotting the times.

The archive flags 295 bibliographies as truncated. The remaining lists may also be incomplete. Paths, overlaps and rankings describe only recorded citations.

### Standard-library browser and CLI

These interfaces work with Python 3.10 or newer and need no extra packages.

```sh
python -m explorer web
```

Open [the local explorer](http://127.0.0.1:8501). The home page has a worked example. To explore your own pair, search for a title fragment, open a paper, then choose **Compare this bibliography** or **Start a chain here**. In a pair selector, choose a title from the suggestions or enter an OpenAlex ID. Each hop names the direction of the original citation. Use Ctrl+C to stop the server or pass `--port 8502` to choose another port.

### Reproduce the example in a terminal

```sh
python -m explorer search "latent diffusion"
python -m explorer paper W4312933868 --limit 5
python -m explorer compare W4312933868 W2990957769
python -m explorer path W4312933868 W2990957769
python -m explorer path W4312933868 W2990957769 --either
python -m explorer stats
```

The latent diffusion paper and *SuperGlue* share one of their 99 distinct observed references, *Attention Is All You Need*. The directed search from latent diffusion to *SuperGlue* finds no chain. Switching to either direction gives two hops. Latent diffusion **cites** the Transformer paper, which **is cited by** *SuperGlue*. The archive flags both bibliographies as truncated, so the count describes the references available here.

## Why expand the dataset?

The initial three topic searches returned 150 distinct works. Adding metadata for referenced works turned many dead ends into papers whose bibliographies could be followed. The comparison below uses only works with metadata in each collection and only citations with both endpoints inside that group.

| Collection | Titled works | Citations between titled works | Largest group reachable in either direction |
| --- | ---: | ---: | ---: |
| Three topic searches | 150 | 94 | 45 (30.0%) |
| Searches plus reference enrichment | 715 | 7,569 | 710 (99.3%) |

The full explorer also retains 12,743 referenced IDs without metadata. That gives 13,458 nodes and 28,356 directed links. An ID-only work can reveal a common reference even when its own bibliography is unavailable. See [SPEC.md](SPEC.md) for the measured traversal costs and scope.

## Data provenance and reproduction

OpenAlex supplies the work identities and citation metadata. The bundled file was built from six archived OpenAlex exports in the upstream `paper_start` repository. Its three search files each contain 50 results. The three reference-enrichment files add 200, 200 and 199 rows, respectively. The importer merges overlaps by work ID and stores only fields used here. Pinning the input version keeps grading independent of API credentials, quotas and changing search results. [Pinned source files](https://github.com/neilmorse/paper_start/tree/17038f233425023ab0593bc07d21b698ba22bd02/public/data/demo) · [OpenAlex](https://openalex.org/) · [OpenAlex API reference](https://help.openalex.org/api/)

| Action | Command |
| --- | --- |
| Rebuild the bundled snapshot from the pinned source | `python -m explorer.collect` |
| Rebuild from six previously downloaded source files | `python -m explorer.collect --archive-dir PATH_TO_FILES` |
| Repeat the enrichment experiment | `python -m explorer.benchmark --expansion` |
| Run that experiment from local source files | `python -m explorer.benchmark --expansion --archive-dir PATH_TO_FILES` |
| Collect a different topic through the live OpenAlex works API | `python -m explorer.collect --query "graph neural networks" --limit 1000 --output my-works.jsonl` |
| Explore the new file | `python -m explorer --data my-works.jsonl web` |

The live importer accepts an optional `OPENALEX_API_KEY` environment variable and follows page cursors. Its limit counts source search rows. A live collection can have different coverage from the enriched archive. A failed collection leaves any existing output intact.

## Evaluate the project

In an activated environment with Python 3.11 or newer, run the full suite and the standalone benchmark with

```sh
python -m pip install -r requirements-dev.txt
python -m pytest -q
python -m explorer.benchmark
```

The tests enumerate all 64 directed graphs on three labeled works and check both traversal modes against an exhaustive simple-path oracle. Other tests exercise competing path lengths, boundary works, duplicate metadata, cursor handling, snapshot writes and interface results. Streamlit AppTest drives the dashboard widgets. With pytest alone, the dashboard module skips. Install the development requirements above to include it. The benchmark compares distance maps from the same starting paper on three nested real samples and times both representations.

| File | Role |
| --- | --- |
| [SPEC.md](SPEC.md) | Contracts, complexity, falsification condition and measured evidence |
| [AI_LOG.md](AI_LOG.md) | How model assistance was used and checked |
| [explorer/data.py](explorer/data.py), [explorer/collect.py](explorer/collect.py) | Domain records, snapshot format and acquisition |
| [explorer/graph.py](explorer/graph.py) | Citation indexes, comparisons and shortest chains |
| [streamlit_app.py](streamlit_app.py), [dashboard_visuals.py](explorer/dashboard_visuals.py) | Streamlit navigation, paper selection, diagrams and charts |
| [explorer/benchmark.py](explorer/benchmark.py) | Flat-list baseline and scale experiments |
| [tests](tests/) | Offline pytest evaluation |
