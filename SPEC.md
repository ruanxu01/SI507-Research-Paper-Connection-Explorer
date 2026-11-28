# Research-Paper Connection Explorer

## User contract

Start with an OpenAlex work ID or a title search. Inspect a paper's recorded references and local citing papers, compare two bibliographies, or trace a shortest chain of citations. Every answer is relative to one frozen collection. A link from A to B means A lists B among its recorded references.

## Data contract

The offline collection combines three archived OpenAlex searches (graph neural network, diffusion model, large language model) and their reference-enrichment files. Use the OpenAlex work ID as identity. Merge repeated IDs, deduplicate directed links, discard self-citations and preserve referenced IDs without metadata as boundary nodes. Give these nodes an explicit ID-only label. A missing outgoing list supplies zero observed edges. A paper's total bibliography may be larger than its recorded list.

## Algorithm contract

Index outgoing and incoming neighbors by ID. Use a FIFO breadth-first search with a predecessor map and unit edge cost. Directed mode follows outgoing citations. Either-direction mode may also traverse incoming citations. Each hop must identify which paper cited which. Equal endpoints yield a zero-hop chain. Disconnected endpoints yield no path. Unknown IDs are input errors. When multiple minimum-hop chains exist, any one qualifies.

The comparison implementation will scan a flat list of directed pairs for every expanded vertex. Both representations should yield the same minimum distance. The difference should be visible in neighbor inspections and measured traversal time on the same data.

## Falsification

If either traversal mode reports a distance (including unreachable) different from an exhaustive simple-path oracle on the same graph, or returns a hop unsupported by a recorded citation in the selected mode, the shortest-chain contract is broken.
