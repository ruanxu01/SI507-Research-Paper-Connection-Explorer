# Research-Paper Connection Explorer

## Scope

A reader can find a work by title or OpenAlex ID, inspect its bibliography and local citers, compare two bibliographies, find a minimum-hop citation chain, and inspect collection-wide connectivity. Every result uses one loaded snapshot. An arc A → B records that A's source metadata lists B as a reference. Citation counts describe recorded relationships, and a chain provides a reading route. Neither establishes agreement between authors.

## Data contract

The primary source is OpenAlex. The frozen collection uses six JSON exports from three topic searches and their reference-enrichment files. The archive is pinned to a Git commit. Rebuilding from these six files yields the same normalized records. The live importer is a separate acquisition mode and can produce different results. [Pinned archive](https://github.com/neilmorse/paper_start/tree/17038f233425023ab0593bc07d21b698ba22bd02/public/data/demo) · [OpenAlex works API](https://api.openalex.org/works)

| Source field | Rule |
| --- | --- |
| `id` | Required work ID. Accept a bare W followed by ASCII digits or the equivalent HTTP(S) OpenAlex URL. Strip surrounding whitespace and uppercase the W. Reject malformed IDs. Identity is at the OpenAlex record level. Two versions with the same title can retain separate IDs. |
| `title`, `display_name` | Prefer the title, fall back to display name when the title is absent or empty, strip surrounding whitespace, then use “[Untitled work]” if the result is blank. |
| `publication_year` | Source integer or null. Preserve it for display. It never determines whether a citation is valid or traversable. |
| `referenced_works` | An array of valid work IDs. Missing or null means zero observed outgoing arcs. Deduplicate, remove self-citations, sort by ID for storage and retain targets missing from the source records. Reject a malformed reference or a non-array field. |
| `refsTruncated` | Archive flag. Preserve whether any contributing record flags truncation. Missing or false supplies no evidence that the bibliography is complete. |

An archive page has a `results` list. The live API also supplies a next cursor. The importer stops at the requested row limit, an empty page or cursor exhaustion. A repeated cursor is an error. It processes diffusion models, graph neural networks and large language models in that order when building the archive, loading each topic's search rows before its enrichment rows. For duplicate IDs, keep the first title/year, union all references and retain any truncation flag. Save one UTF-8 JSON object per metadata work per line, ordered by ID. Failed acquisition or serialization leaves an existing snapshot intact.

The shipped dataset contains 749 input rows and 715 distinct metadata records. Another 12,743 works occur only as reference IDs. All 13,458 nodes participate in path finding. An ID-only work can terminate a directed path or bridge two citers in either-direction mode. Its own bibliography is unknown. Of the 715 source works, 295 carry the truncation flag. Topic selection, source coverage and multiple versions of a work all affect connectivity.

## Observable behavior

| Operation | Contract |
| --- | --- |
| Search | A recognized ID or OpenAlex URL matches exactly one known node or none. Otherwise perform a case-insensitive substring search over titles with metadata. Order matches by case-folded title, then ID. Whitespace-only input returns no matches. |
| Inspect | Show available title and year, local outgoing references, and local incoming citers. Label ID-only works and archived bibliographies flagged as truncated. |
| Compare | Both endpoints must have metadata. Return the intersection of their observed outgoing reference sets, including ID-only references. Jaccard overlap is intersection size divided by union size. Two empty sets have undefined overlap. One empty and one nonempty set have zero overlap. |
| Find a chain | Directed mode follows citing → cited. Either-direction mode permits either orientation on every hop. Return any minimum-hop chain, including both endpoints, with each hop labeled according to the actual citation. Two equal known endpoints yield one work and zero hops. Distinct unreachable endpoints yield no chain. An unknown endpoint is an input error. |
| Summarize | Count unique work IDs, metadata records, unique directed arcs and weakly connected components, including isolates. The browser ranks works with metadata by local incoming count and breaks ties by ID. |

### Streamlit dashboard

The dashboard reads the same bundled snapshot and uses the same graph as the CLI. It caches the read-only indexes by file modification time and size. A change in snapshot content after reloading resets the current selection and benchmark. The worked example and historical enrichment comparison appear only with the bundled snapshot.

- Overview ranks the five most cited metadata records by local incoming count, then ID. Publication counts include records with a year. In the example, the two large colored nodes are the source papers. Each outer dot is a reference exclusive to that bibliography. The gold node belongs to both.
- Search papers starts with every metadata record when the field is blank. A nonblank query uses the search contract above. An optional exact year filter excludes unknown years. Users can sort by local citer count, title or newest year and inspect one result. Records without metadata have no known reference list.
- Compare partitions the observed union into references unique to each paper and references they share. A zero union yields undefined Jaccard overlap. The selected pair carries over to Citation chain. Only works with metadata can be compared.
- Citation chain accepts known IDs including boundary works. It initially allows either direction. Arrows always point from the citing work to the cited one. An upward arrow records a reverse step, and a two-headed arrow records reciprocal citations.
- Analytics counts incoming citations for metadata works and weak components over all nodes. Its optional benchmark uses the same measurements and distance checks as the terminal. The chart uses a logarithmic time axis. Timings belong to the current session and machine.

## Why index citations?

Each Paper holds immutable source metadata. CitationGraph builds outgoing and incoming hash-set indexes. A FIFO breadth-first search marks each work when first discovered and stores its predecessor. With unit-cost citations, all vertices at distance k are expanded before vertices at k + 1. The first predecessor therefore reconstructs a minimum-hop path. Incoming neighbors make it possible to find two papers citing the same third work without scanning every bibliography. Neighbor order can change which tied chain is returned.

A flat list stores one ordered pair per directed citation. The same BFS is correct when its neighbor provider scans the entire list. Its cost comes from inspecting unrelated edges again for every expansion. The index pays a one-time construction and memory cost for repeated interactive queries. In these sparse collections the number of edges incident to one work is usually much smaller than the edge list.

### Expected complexity

V counts all known nodes, E distinct directed arcs, R expanded vertices, and A inspected adjacency entries during a traversal. The table assumes expected constant-time hashing and fixed-length IDs. d is output degree, a and b are the two out-degrees, and C is the number of weak components. Costs exclude source normalization and presentation unless noted.

| Operation | Outgoing and incoming indexes | Flat pairs with the same metadata/ID dictionary |
| --- | --- | --- |
| Construct from normalized records / storage | O(V + E) / O(V + E), including reverse memberships | O(V + E) / O(V + E), with fewer edge memberships |
| Inspect all outgoing or incoming neighbors | O(1) to obtain indexed set, O(d) to enumerate it | O(E + d) including the scan |
| Shared references and Jaccard | Expected O(min(a, b)) to compute the intersection and its count; O(1) extra for union size | O(E + a + b) to collect and compare both sets |
| Minimum-hop chain, either mode | O(R + A), at most O(V + E); O(V) auxiliary memory | O(R(E + 1)) worst case; O(V) traversal memory plus temporary neighbors |
| Weak component sizes in descending order | O(V + E + C log C) | O(V(E + 1) + C log C) |
| Exact ID search | Expected O(1) | Expected O(1) |
| Title substring search | Scan each metadata title, then O(H log H) comparisons for H hits | Same title scan and output ordering |
| Rank titled works by local citer count | O(M log M) for M metadata records | O(E + M log M) if counts are accumulated in one pass |

Title matching also depends on title and query length. Sorting d neighbors for display adds O(d log d) comparisons under either representation. The flat baseline used below implements outgoing lookup, which is sufficient for the directed benchmark.

## Evidence from the bundled collection

**Enrichment.** For a fair comparison of walkable bibliographies, induce each graph on its metadata records only. The 150 initial search records contain 94 directed links and form 71 weak components. Their largest component contains 45 works. The 715 enriched records contain 7,569 directed links and form six components, with 710 works in the largest. Thus 99.3% of titled works connect in the enriched sample, compared with 30.0% in the searches alone. Adding the ID-only targets produces the full five-component graph, with 13,440 of 13,458 nodes in the largest component. The sample was enriched through references and favors well-linked works. These percentages characterize this collection.

**Traversal.** Run `python -m explorer.benchmark`. The benchmark shuffles ID-sorted metadata records with seed 507, builds nested prefixes, and retains every reference target of each prefix. For each representation it runs directed BFS to exhaustion from W4393160302, *Graph of Thoughts*. It checks equality of the full distance maps. Times are medians of three traversals on Windows 11 with CPython 3.13.8, excluding construction and file loading. Indexed visits count returned adjacency entries. Scan checks count every flat pair inspected, including failed matches.

| Metadata works | Nodes | Arcs | Reached | Indexed visits | Flat pair checks | Indexed ms | Flat ms |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 50 | 1,711 | 2,056 | 97 | 100 | 199,432 | 0.055 | 3.262 |
| 250 | 6,433 | 10,141 | 855 | 1,046 | 8,670,555 | 0.517 | 155.511 |
| 715 | 13,458 | 28,356 | 4,687 | 7,887 | 132,904,572 | 2.807 | 3,301.184 |

At full scale, the scan performs 4,687 × 28,356 pair checks, even for reached works with no recorded outgoing references. This explains the roughly three-second wait for this query. Timings vary by machine and source paper. For a single lightly connected paper the savings can be much smaller.

## Falsification

If either traversal mode reports a distance (including unreachable) different from an exhaustive simple-path oracle on the same graph, or returns a hop unsupported by a recorded citation in the selected mode, the shortest-chain contract is broken.

The pytest suite compares endpoint pairs and both modes on all directed graphs with three labeled nodes, checks a longer competing-route case, and follows a real two-hop bridge across bibliographies. Independent ingestion and interface tests exercise the other contracts.
