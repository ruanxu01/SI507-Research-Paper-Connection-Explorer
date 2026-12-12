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
