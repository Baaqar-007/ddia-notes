# DDIA — Implementing the Concepts

My chapter-by-chapter notes and implementation of concepts from
[*Designing Data-Intensive Applications*](https://dataintensive.net/) by Martin Kleppmann.

**Language:** Python

---

## Chapters

| # | Chapter | Status |
|---|---------|--------|
| 1 | [Reliable, Scalable, and Maintainable Applications](./ch01_reliable_scalable_maintainable/) | ✅ |
| 2 | [Data Models and Query Languages](./ch02_data_models_and_query_languages/) | ⬜ |
| 3 | [Storage and Retrieval](./ch03_storage_and_retrieval/) | ⬜ |
| 4 | [Encoding and Evolution](./ch04_encoding_and_evolution/) | ⬜ |
| 5 | [Replication](./ch05_replication/) | ⬜ |
| 6 | [Partitioning](./ch06_partitioning/) | ⬜ |
| 7 | [Transactions](./ch07_transactions/) | ⬜ |
| 8 | [The Trouble with Distributed Systems](./ch08_trouble_with_distributed_systems/) | ⬜ |
| 9 | [Consistency and Consensus](./ch09_consistency_and_consensus/) | ⬜ |
| 10 | [Batch Processing](./ch10_batch_processing/) | ⬜ |
| 11 | [Stream Processing](./ch11_stream_processing/) | ⬜ |
| 12 | [The Future of Data Systems](./ch12_future_of_data_systems/) | ⬜ |

---

## Structure

Each chapter folder contains:
- `notes.md` — what I implemented and key takeaways
- One or more `.py` files — skeletal-to-fleshed-out implementations
- No external dependencies unless truly necessary

## Running anything

```bash
python ch03_storage_and_retrieval/log_structured_store.py
```
