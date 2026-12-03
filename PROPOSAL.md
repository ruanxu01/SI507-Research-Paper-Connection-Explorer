# Research-Paper Connection Explorer

Shawn Ruan · SI 507 Capstone Proposal and Check-in

## 1. Direction

When I start reading about an unfamiliar topic, I want to know which earlier papers two studies draw on and how I could trace a citation chain between them. My explorer uses archived [OpenAlex citation records](https://github.com/neilmorse/paper_start/tree/17038f233425023ab0593bc07d21b698ba22bd02/public/data/demo) for papers on diffusion models, graph neural networks, and large language models. I use adjacency lists and breadth-first search to find the shortest chain within the collection, and I compare this approach with scanning a flat list of citations at each step. My target grade is **[TARGET GRADE]**.

<!-- Replace [TARGET GRADE] with B, A-, or A. Section 6.2 of ../final_project_spec.pdf defines B as Minimum in all five categories, A- as also reaching Strong or Exceptional in at least two, and A as doing so in at least four. -->

## 2. Progress

[Project repository on GitHub](https://github.com/ruanxu01/SI507-Research-Paper-Connection-Explorer)

My initial search found 150 papers with 94 citations between them. Adding records for referenced papers expanded the collection to 715 titled papers with 7,569 citations between them. The explorer can already compare two bibliographies. For example, the latent diffusion paper and *SuperGlue* both cite *Attention Is All You Need*.

```text
> python -m explorer compare W4312933868 W2990957769
1 shared / 99 distinct observed references. Jaccard 0.010.
W2626778328  Attention Is All You Need (2017)
```

## 3. Confirmation

[CONFIRMATION STATEMENT]

<!-- Open ../capstone_final_deliverables.pdf, one folder above this repository. Replace [CONFIRMATION STATEMENT] with whichever statement below applies, copied exactly.

I have read the Final Deliverables document, and I understand what the final submission must contain.

I have questions about the requirements.

If you choose the second statement, list your questions directly beneath it. Then export the rendered Markdown as one PDF for Canvas. -->
