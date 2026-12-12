# AI assistance log

## November 27, 2026 · ChatGPT / Codex

**Request.** Shawn supplied the proposal, the instructor's question about dataset size, the final project specification, the target directory and repository, and a request for conventional commits throughout the build. He asked the assistant to finish the project. This entry describes work performed by the assistant during that session.

| Build decision | What was kept or changed | Evidence and reason |
| --- | --- | --- |
| Define the contract first | Kept the proposed adjacency-list versus flat-pair comparison and the distinction between directed and either-direction paths. Wrote the initial contract before the graph implementation. | Both algorithms can return correct shortest paths. The useful difference to test is their cost on the same graph. |
| Select and acquire data | Chose three related machine-learning topics. Used six pinned, archived OpenAlex files for the graded demo after a direct API connection from the build environment failed. Kept a separate cursor-based live importer. | The six downloaded files matched their upstream Git blob IDs. The offline snapshot was rebuilt from those inputs. Mock pages exercised the live paginator, including exhaustion, a repeated cursor, row limits and authentication. A fresh live API fetch was not verified in this session. |
| Address the instructor's feedback | Kept reference-enrichment records and ID-only targets. Measured the initial and expanded graphs using only titled endpoints before measuring the full graph. | The largest group grew from 45 of 150 to 710 of 715 titled papers. This comparison avoids making the dataset appear connected solely by counting ID-only endpoints. |
| Implement the graph | Used a frozen Paper record, two directional indexes and one FIFO BFS. Added distinct handling for an unknown ID, a known ID without metadata, an unreachable destination, and a zero-hop result. | An ID-only reference can connect two citers. Claiming to know that reference's own bibliography would mislead readers, so the comparison interface requires metadata on both inputs. |
| Choose the interface | Implemented a standard-library CLI and local browser interface. Both load the same snapshot and call the same domain methods. Chose a dependency-free browser interface so the demo remains usable without installing a web framework. | The CLI produced the reported results from the normal entry point. The page and HTTP-handler tests exercised search, lookup, comparison, paths and error handling. The server bound a local port. A separate browser could not reach the isolated runtime during verification. |
| Evaluate the model-generated implementation | Compared all 64 three-node directed graphs against exhaustive simple paths. Added an ordered competing-path test, flat-list benchmark, actual paper example and source-cleaning tests. | The graph tests failed individually modified copies that used a LIFO stack, leaked reverse edges into directed mode, or substituted union for intersection. The final implementation passed. During the mutation check the first temporary test run imported the original package. Repeating it with a local pytest configuration confirmed the mutants were actually exercised. |
| Report performance | Replaced an anticipated speed claim with measured medians, inspected-edge counts and an equality check on complete distance maps. | At full size, both implementations reached 4,687 works from the same start. The two indexes supplied 7,887 outgoing neighbor entries and the flat representation examined 132,904,572 pairs. |

The explorer uses deterministic graph algorithms for its answers. No model is called by the running product.

## December 1, 2026

Codex updated the CLI on the homework server. Bibliography comparisons now identify works with truncated reference lists. After an unsuccessful directed path search, the CLI suggests retrying with `--either`. The new tests use small offline snapshots to exercise both messages.

## December 3, 2026 · ChatGPT / Codex

Shawn asked for the combined proposal and check-in in Markdown, with instructions for any details he needed to supply. The draft follows the three parts in the revised handout and includes fresh terminal output comparing the latent diffusion paper with *SuperGlue*. The target grade and personal confirmation were left for Shawn to select.

## December 12, 2026 · ChatGPT / Codex · Requirements review

Shawn asked for a comparison of the final deliverables handout with the project. Codex checked the local and GitHub versions in separate clean clones, ran the CLI and tests, rebuilt the archived data, and tried a stack traversal in memory. The test rejected the longer path. The review found different log entries and tests on the two branches. Shawn merged the histories. The review also identified Streamlit as an opportunity to address the Strong interface criterion.

## December 12, 2026 · ChatGPT / Codex · Streamlit dashboard

Shawn asked how Streamlit would fit the project and requested the proposed dashboard, tests and documentation. Codex kept the original CLI, local web server, offline data and graph methods so all three interfaces use the same algorithms. The benchmark now shares one measurement routine between the terminal and dashboard. It runs on demand because timing the flat scan on every interaction would slow down exploration.

Codex added a real shared-reference example, search and year filters, overlap counts, directional chain diagrams and collection analytics. Browser checks exposed a missing inline SVG, citation bands in alphabetical order and scroll position carrying over between views. The revisions use an embedded image, explicit numeric ordering and a scroll reset on navigation. AppTest also exposed a year filter reset, fixed by preserving widget state. The full suite passed with 35 tests, including five dashboard tests. The live benchmark checked equal distance maps and reproduced the indexed and scan operation counts. The dashboard labels coverage limits because a missing link in this snapshot may exist elsewhere.

## December 12, 2026 · ChatGPT / Codex · Submission preparation

Shawn asked Codex to publish the dashboard changes and help plan a narrated screen recording. The plan follows the latent diffusion and SuperGlue example through search, comparison and path finding. It uses operation counts for the performance comparison because timing varies by machine. The recording notes stay separate from the submitted code. Shawn will record and explain the project himself.
