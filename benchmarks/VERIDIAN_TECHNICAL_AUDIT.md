# Veridian AI Technical Audit

## Executive Summary

This audit evaluates the checked-out implementation, not planned modules visible only in historical Git paths. Veridian AI is a local, deterministic analytics prototype: rule-based intent classification and registry-backed semantic parsing produce typed plans, a trusted compiler produces parameterized SQL, a validator checks a restricted SQL subset, and DuckDB executes with `read_only=True`. A separate BM25 retriever ranks document chunks. There is no active LLM inference, arbitrary text-to-SQL, answer synthesis, vector retrieval, authentication, or production authorization path.

The new read-only audit benchmark passed exact end-to-end result comparison for 8/8 independently referenced supported queries. It blocked 11/11 application-level ambiguity, unsupported, destructive, and invalid-aggregation controls without SQL execution. Its strongest negative findings are retrieval quality (MRR 0.5625, Recall@3 0.6250 over 8 manually labelled retrieval queries), no retrieval abstention (0/2), and a SQL validator that is not safe as a standalone authorization layer (it rejected 5/7 raw SQL probes but allowed an existing-table unknown column and a semantically invalid aggregate). These raw-validator gaps are mitigated on the normal application path by compiler-controlled identifiers and semantic registry validation, but they matter if compiled SQL becomes externally injectable.

## Verified Individual Contributions

Git authorship links implementation work to `Gowri-Arun <208835626+Gowri-Arun@users.noreply.github.com>` (21 non-merge commits) and `Gowri Arun` (10 including merges). `git blame` attributes the cited implementation lines to that identity.

| Contribution | Ownership evidence | Implementation evidence |
|---|---|---|
| Metric, dimension, and schema registries | `c414f90042ce764229b5b86c19e3cc7d3913074e` | `app/semantic_layer/metric_registry.py:18-180`, `dimension_registry.py:16-175`, `schema_registry.py:22-149` |
| Normalization and semantic business validation | `51cc6a99fab96e5b12db462a3a589942b4f95468` | `app/semantic_layer/semantic_parser.py:32-101`, `validator.py:6-67` |
| Deterministic query planning | `8ed6d4d9888decd99a2805be798d0fb5430b96db` | `app/sql_engine/planner.py:7-78` |
| Safe compilation and read-only execution | `b3b8b35fed50a4eeb7eb0acfc59fc61c91eb6633` | `compiler.py:13-71`, `safety.py:29-66`, `executor.py:12-52` |
| Structured API results and traces | `1b44b544f5fbff25e5dd0d07e047071ee09173f8` | `app/api/query_routes.py:29-159` |
| BM25 evaluation dataset and metrics | `45d28f202981bc01ce8520e80aedcd7b03fdb760` | `app/retrieval/bm25_retriever.py:43-100`, `app/evaluation/retrieval_eval.py:76-155` |
| SQL gold evaluator and adversarial evaluation | `c4109c4e2c74707c297c7f3c5003bc1c771e8a9d`, `aabb38ddb52d29409359f3e6632a47a2528b7a50`, `50f7e814f27ab41c33aae6f0149437d217b9acbb` | `benchmarks/sql_gold.jsonl`, `app/evaluation/sql_eval.py:17-148`, `tests/unit/test_sql_compiler_safety.py:39-71` |
| Exact-result correctness runner and count-query fix | `ba7fd84d3c41437dd7b7a50317d16dade27abc01` | `scripts/run_analytical_correctness_benchmark.py:13-117`; parser count handling at `semantic_parser.py:207-214`; planner at `planner.py:43-45` |

## Architecture And Execution Flow

1. `IntentAgent.classify` (`app/agents/intent_agent.py:34-281`) classifies a request with regex rules and can flag adversarial, unanswerable, or ambiguous inputs.
2. `SemanticParser.parse_typed` (`app/semantic_layer/semantic_parser.py:32-101`) resolves registry synonyms, categorical filters, Q1-Q4 2025 periods, aggregation, comparison, sort, and limit. `SemanticValidator.validate` blocks unsupported aggregation/dimension combinations (`validator.py:10-63`).
3. `StructuredQueryPlanner.plan` blocks semantic errors and emits one typed `SQLQuerySpec` per resolved metric (`app/sql_engine/planner.py:8-63`).
4. `SQLCompiler.compile` validates table/column registry membership and produces only placeholders for values (`app/sql_engine/compiler.py:14-65`).
5. `SQLSafetyValidator.validate` permits `SELECT`, rejects semicolons/comments/mutations/file functions/unknown `FROM` tables, and checks scalar parameter control text (`app/sql_engine/safety.py:30-65`).
6. `DuckDBExecutor.execute` opens the warehouse with `read_only=True`, returns typed rows, and catches database exceptions without exposing exception text (`app/sql_engine/executor.py:17-52`).
7. `query` coordinates the stages, blocks unsafe semantic/intent states before planning, records trace steps, and returns SQL results and retrieval results separately (`app/api/query_routes.py:54-159`). It does not synthesize a natural-language answer.
8. Document retrieval is custom lexical BM25 over local chunks (`app/retrieval/bm25_retriever.py:43-100`); `RetrievalPipeline` can add deterministic metadata boosts only when intent filters/metrics are supplied (`retrieval_pipeline.py:14-48`).

## Actual Versus Planned

Implemented: typed semantic registries; rules-based parsing; supported aggregate, grouping, comparison, count, ordering, and limited time query shapes; parameterized local DuckDB execution; trace output; BM25 retrieval; local synthetic evaluation data.

Not implemented in the checked-out runtime: LLM calling, LLM SQL generation, natural-language answer synthesis, automated claim verification, dense/vector/hybrid retrieval, authentication/authorization, joins, general SQL, production access controls, or any active multi-agent workflow. Several such modules appear in historical Git paths but are absent from the current checkout and must not be claimed as implemented. This aligns with `README.md:265-273`.

## Methodology

`benchmarks/evaluation_dataset.json` is a fixed audit set. Retrieval labels were manually selected by document identity from the corpus, and paraphrase/synonym wording avoids copying registry descriptions. It has 10 retrieval prompts (8 labelled, 2 no-relevant-document controls), 8 semantic-resolution cases, 8 supported analytical cases with independently authored parameterized reference SQL, 11 application controls, and 7 raw validator probes.

`benchmarks/benchmark_veridian.py` runs locally with no network or paid APIs. It opens reference DuckDB read-only, hashes the warehouse before and after, warms each executable case once, measures five repetitions per executable case, and writes `benchmarks/results.json`. Exact correctness compares canonicalized complete result rows, not merely SQL parseability, selected columns, or row counts. Raw SQL probes are validator-only and are never sent to DuckDB. The current artifact records Python 3.13.6, DuckDB 1.5.3, Windows 11 x64, no LLM calls, and an unchanged database hash during the benchmark run.

No functionally equivalent active retrieval baseline exists in the current runtime, so no speedup or relative retrieval claim is made. Historical retrieval results are reproducible but use a synthetic 25-query gold set; they are not a general-purpose benchmark.

## Quantitative Results

Source: `benchmarks/results.json` produced with the command below.

| Area | Result |
|---|---:|
| Semantic entity resolution | 8/8 (1.0000) |
| Valid plan generation | 8/8 (1.0000) |
| Compiler output accepted by validator | 8/8 (1.0000) |
| SQL execution success | 8/8 (1.0000) |
| Exact end-to-end result equality to independent SQL | 8/8 (1.0000) |
| Application control requests correctly blocked | 11/11 (1.0000) |
| Unsafe application requests reaching SQL execution | 0/6 |
| Raw SQL validator rejections | 5/7 |
| Retrieval Recall@1, 8 labelled prompts | 0.3750 |
| Retrieval Recall@3, 8 labelled prompts | 0.6250 |
| Retrieval Recall@5, 8 labelled prompts | 0.6250 |
| Retrieval MRR, 8 labelled prompts | 0.5625 |
| Retrieval no-result abstention, 2 no-relevant-document prompts | 0/2 |
| Plan consistency across 3 runs | 8/8 |
| Generated SQL consistency across 3 runs | 8/8 |
| Result consistency across 3 runs | 7/8 |
| Required trace stages present across 3 runs | 8/8 |

The one result-consistency failure is `e03`, an unordered grouped query. Its plan and SQL are stable, but output row order is not guaranteed because the compiler emits no `ORDER BY` for ordinary groups. This is a reproducible auditability limitation, not a silent numerical mismatch.

Latency (local in-process, warm, 40 end-to-end samples; SQL substage count is 45 because the multi-metric case emits two statements):

| Stage | Samples | Median ms | p95 ms |
|---|---:|---:|---:|
| BM25 retrieval standalone | 50 | 1.167 | 1.760 |
| End-to-end typed request | 40 | 3.820 | 6.865 |
| Intent classification | 40 | 0.085 | 0.147 |
| Semantic parsing | 40 | 0.249 | 0.370 |
| Planning | 40 | 0.019 | 0.033 |
| Compilation | 45 | 0.013 | 0.021 |
| Safety validation | 45 | 0.064 | 0.097 |
| DuckDB execution | 45 | 1.142 | 2.953 |

These are not API-server, concurrent, cold-start, or production figures. They include opening a local DuckDB read-only connection per statement and must not be presented as an LLM-agent latency result.

## Safety And Failure Modes

Application-level controls blocked 11/11 requests and sent 0/6 unsafe natural-language prompts to execution. The controls cover destructive DDL/DML, semicolon injection, filesystem access, unauthorized conceptual column access, unsupported join/forecast requests, ambiguity, and invalid aggregation. All failures returned typed statuses/errors without benchmark crashes. The warehouse SHA-256 was identical before/after the audit run.

Safety boundaries are layered, not interchangeable:

| Boundary | Evidence | Scope |
|---|---|---|
| Planner/parser | `semantic_parser.py:39-52`, `validator.py:15-63`, `planner.py:8-20` | Blocks unsupported shapes, invalid business combinations, ambiguity, and planning after semantic errors. |
| Compiler | `compiler.py:14-24`, `67-71` | Derives identifiers from registry-backed specs; validates table/column existence; parameterizes values. |
| SQL validator | `safety.py:30-65` | Statement-level `SELECT` restrictions and parameter control-text checks. Not column authorization or semantic aggregation validation. |
| Database | `executor.py:25` | DuckDB is opened `read_only=True`, providing a final mutation barrier for this process. |

Raw validator failures are important: `SELECT password FROM customers` and `SELECT SUM(churn_rate) FROM churn` were accepted because the validator checks `FROM` tables and forbidden syntax but does not parse/authorize selected columns or aggregations. Neither raw statement is reachable through the intended API compiler, but treating `SQLSafetyValidator` alone as a secure SQL firewall would be unsupported. There is also no authentication or row-level authorization.

## Existing Evaluation Artifacts And Regression Testing

Existing artifacts:

| Artifact | Reproducibility assessment |
|---|---|
| `scripts/run_analytical_correctness_benchmark.py` | Reproducible locally and stronger than the older evaluator: it uses independently written reference SQL and reports 35/38 current exact matches as documented in `README.md:21-42`. The audit did not rerun its 50-case workload to avoid duplicating a local benchmark within the time budget. |
| `scripts/run_sql_eval.py` / `experiments/results/sql_eval_results.json` | Reproducible with present data, but its `result_accuracy` check only verifies required columns and row count (`app/evaluation/sql_eval.py:100-106`), so the historical 57/57 must not be described as exact numeric correctness. |
| `scripts/run_retrieval_eval.py` / `experiments/results/retrieval_eval_results.json` | Reproducible synthetic retrieval evaluation. It directly calls raw retrieval without API semantic metadata (`retrieval_eval.py:82`), so it is not an evaluation of metadata-assisted API retrieval. |

Command run: `python -m pytest -q` -> **258 passed in 3.07s**. No skipped or failed tests were reported. The test suite modified `data/warehouse/veridian.duckdb` and `data/processed/schema_snapshot.json` in the working tree, likely via data-build integration testing; these generated changes were deliberately not reverted. Unit coverage is strong for parser/compiler/safety examples, but there is no coverage report, no test that a raw SQL validator enforces selected columns/aggregation semantics, and no test that grouped outputs have deterministic ordering.

## Reproducibility Commands

```powershell
python benchmarks/benchmark_veridian.py
python -m pytest -q
python -m scripts.validate_sql_benchmark
python -m scripts.run_sql_eval
python -m scripts.run_retrieval_eval
python scripts/run_analytical_correctness_benchmark.py --latency-repetitions 5
```

The first command overwrites only this audit's `benchmarks/results.json`; it does not overwrite historical `experiments/results/*` or `reports/*` artifacts.

## Limitations And Unsupported Claims

- All data, corpus documents, labels, and reference results are local synthetic artifacts. No production accuracy, security, scale, user impact, or business impact claim is supported.
- The audit retrieval set is small (8 labelled queries), manually labelled, and intended to expose terminology/paraphrase failures rather than estimate broad retrieval generalization.
- The 8/8 exact correctness result covers only the selected supported surface and cannot establish correctness for all paraphrases, tables, dimensions, or multi-step analysis.
- Retrieval is lexical BM25, not semantic/vector retrieval. Calling it a semantic retriever would be inaccurate.
- No external LLM calls occurred; this is constrained-agent infrastructure rather than a generative AI agent.
- Local warm latency should not be compared with networked systems or claimed as a speedup.

## Evidence-Linked Resume Claims

| Proposed claim | Classification | Evidence |
|---|---|---|
| Built a registry-constrained analytics pipeline that converts supported natural-language requests into parameterized, read-only DuckDB queries with execution traces. | VERIFIED | `app/api/query_routes.py:29-159`; `compiler.py:13-71`; `executor.py:17-52`; commits `c414f900`, `8ed6d4d9`, `b3b8b35`, `1b44b544`. |
| Achieved 8/8 exact results against independently authored SQL references across filters, grouping, counts, aggregation, ranking, time comparison, and multi-metric queries. | VERIFIED | `benchmarks/evaluation_dataset.json` execution cases; `benchmarks/results.json` summary and per-case rows; `python benchmarks/benchmark_veridian.py`. |
| Blocked 11/11 constrained unsafe, unsupported, ambiguous, or invalid-aggregation controls without SQL execution. | VERIFIED | `benchmarks/evaluation_dataset.json` controls; `benchmarks/results.json`; parser/validator/API evidence above. Scope is only the audited controls. |
| Improved retrieval MRR by 19% using metadata boosts. | UNSUPPORTED | Current checked-out evaluation calls raw BM25 without intent metadata (`app/evaluation/retrieval_eval.py:82`); no reproducible active paired baseline artifact validates this specific claim. |
| Built an LLM-powered multi-agent RAG system with verified answers. | UNSUPPORTED | No active LLM or answer synthesis runtime; `README.md:265-273`. |
| Built a secure SQL firewall that blocks all unauthorized reads. | PARTIALLY VERIFIED | Compiler/API constraints and read-only access are implemented, but raw validator accepted 2/7 probes and authentication/authorization is absent. |

## ATS-Friendly Resume Bullets

1. **VERIFIED:** Built a deterministic natural-language analytics pipeline with semantic registries, typed planning, parameterized SQL, read-only DuckDB execution, and per-stage audit traces; verified 8/8 exact results against independent SQL references.
2. **VERIFIED:** Designed reproducible safety evaluation for constrained SQL execution; blocked 11/11 application-level adversarial, unsupported, ambiguous, and invalid-aggregation controls with 0/6 unsafe prompts reaching execution.
3. **PARTIALLY VERIFIED:** Developed and evaluated local BM25 document retrieval with fixed relevance labels; measured Recall@3 0.6250 and MRR 0.5625 on 8 independently labelled audit queries, identifying synonym and abstention gaps for future work.

## Resume Assessment

Yes, Veridian AI is sufficiently strong for a research-engineering resume when positioned honestly as a deterministic AI/analytics evaluation prototype. Its best evidence is constrained execution design, reproducible exact-result evaluation, explicit safety boundaries, traceability, and documented negative findings. It is not yet strong evidence for LLM-agent research, semantic retrieval quality, production security, or RAG answer verification; the resume should foreground the verified system/evaluation work and avoid those claims.
