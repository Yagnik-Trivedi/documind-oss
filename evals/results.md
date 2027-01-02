# Eval results

One row per run. Never edit old rows. Add a note when the corpus or golden set changes.

| Date | Git SHA | Mode | Rerank | Chat model | Embed model | Recall@5 | MRR | Faithfulness | Relevancy | Unanswerable acc. | Phantom % | p50 TTFT | Notes |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2027-01-02 | c3da168 | hybrid |  |  | bge-m3 | 0.850 | 0.818 |  |  |  |  |  | golden.jsonl, 40 questions (main baseline, 11-PDF corpus) |
| 2027-01-02 | c3da168 | dense |  |  | bge-m3 | 0.875 | 0.842 |  |  |  |  |  | golden.jsonl, 40 questions (main baseline, 11-PDF corpus) |
| 2027-01-02 | c3da168 | lexical |  |  | bge-m3 | 0.075 | 0.044 |  |  |  |  |  | golden.jsonl, 40 questions (main baseline, 11-PDF corpus) |
| 2027-01-02 | 0b8f5c1 | hybrid |  |  | bge-m3 | 0.925 | 0.888 |  |  |  |  |  | golden.jsonl, 40 questions |
| 2027-01-02 | 0b8f5c1 | dense |  |  | bge-m3 | 0.950 | 0.916 |  |  |  |  |  | golden.jsonl, 40 questions |
| 2027-01-02 | 0b8f5c1 | lexical |  |  | bge-m3 | 0.075 | 0.036 |  |  |  |  |  | golden.jsonl, 40 questions |
