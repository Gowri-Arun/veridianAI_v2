
<div align="center">

# Veridian AI

### Predictable Analytics. Constrained Execution. Inspectable Decisions.

**A deterministic analytics and evaluation system for structured enterprise data and internal documents.**

![Python](https://img.shields.io/badge/Python-3776AB?style=flat-square&logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=flat-square&logo=fastapi&logoColor=white)
![DuckDB](https://img.shields.io/badge/DuckDB-FFF000?style=flat-square&logo=duckdb&logoColor=black)
![Streamlit](https://img.shields.io/badge/Streamlit-FF4B4B?style=flat-square&logo=streamlit&logoColor=white)
![BM25](https://img.shields.io/badge/Retrieval-BM25-blue?style=flat-square)
![Tests](https://img.shields.io/badge/Tests-258%20passed-brightgreen?style=flat-square)
![Status](https://img.shields.io/badge/Status-Research%20Prototype-orange?style=flat-square)

[Architecture](#architecture) ·
[Evaluation](#evaluation-results) ·
[Execution Safety](#execution-safety) ·
[Getting Started](#getting-started) ·
[Limitations](#current-limitations)

</div>

---

## Overview

Enterprise analytics requires more than generating plausible answers. Business metrics must be interpreted correctly, queries must respect schema and business constraints, and every result should be traceable to its underlying computation.

Veridian AI explores a deterministic approach to this problem.

It translates supported natural-language business questions into typed semantic representations, validated query plans, and parameterized SQL executed against a read-only DuckDB warehouse.

A separate BM25 retrieval pipeline surfaces relevant internal documents, while a Streamlit interface exposes the complete execution trace.

Rather than allowing a language model to generate unrestricted executable SQL, Veridian constrains execution through maintained semantic registries, explicit validation rules, and a trusted compiler.

**The central design principle: interpret within known boundaries, execute through trusted components, and expose the evidence behind every result.**

---

## Key Results

<div align="center">

| Analytical Correctness | Application Controls | Automated Tests |
| :---: | :---: | :---: |
| **76.3% → 92.1%** | **11/11 blocked** | **258 passed** |
| Historical exact-result benchmark | Latest constrained-execution audit | Full test suite |

| Plan Consistency | Unsafe Prompt Execution | Local Median Latency |
| :---: | :---: | :---: |
| **8/8** | **0/6** | **3.82 ms** |
| Repeated deterministic plans | Latest application audit | Warm in-process requests |

</div>

These results are drawn from separate local synthetic benchmarks. They do not represent production accuracy, security guarantees, or networked API performance.

See the [technical audit](benchmarks/VERIDIAN_TECHNICAL_AUDIT.md) and [raw benchmark results](benchmarks/results.json) for methodology, individual test cases, and limitations.

---

## Core Capabilities

| Capability | Implementation |
| :--- | :--- |
| **Semantic interpretation** | Registry-backed metric resolution, synonyms, dimensions, filters, and business rules |
| **Deterministic planning** | Typed query specifications for supported analytical operations |
| **Constrained execution** | Trusted SQL compilation, parameter binding, statement validation, and read-only database access |
| **Document retrieval** | Lexical BM25 ranking over section-aware Markdown chunks |
| **Explicit failure handling** | Structured clarification, rejection, and error states |
| **Execution transparency** | Inspectable intent, semantic parse, query plan, SQL, parameters, results, and traces |
| **Reproducible evaluation** | Independent SQL references, adversarial controls, retrieval metrics, and automated tests |

---

## Architecture

```text
                       Natural-Language Question
                                  |
                                  v
                       FastAPI POST /api/query
                                  |
                                  v
                     Rule-Based Intent Classification
                                  |
                                  v
                    Semantic Parsing and Validation
                                  |
                    +-------------+-------------+
                    |                           |
                    v                           v
            Structured Data Path         Document Retrieval Path
                    |                           |
                    v                           v
            Typed Query Planner           BM25 Chunk Ranking
                    |                           |
                    v                           v
            Trusted SQL Compiler         Metadata-Based Scoring
                    |                    (when applicable)
                    v                           |
            SQL Safety Validator                v
                    |                    Ranked Source Chunks
                    v                           |
            Read-Only DuckDB                    |
                    |                           |
                    +-------------+-------------+
                                  |
                                  v
                     Typed Results + Execution Trace
                                  |
                                  v
                           Streamlit Interface
```

### Design Principles

- **Deterministic interpretation:** Supported requests are resolved through explicit rules and semantic registries.
- **Constrained compilation:** SQL identifiers originate from trusted specifications rather than unrestricted user text.
- **Parameterized execution:** User-provided filter values are passed as bound parameters.
- **Explicit abstention:** Unsupported analytical requests return clarification or error states.
- **Traceability:** Intermediate representations and execution decisions remain inspectable.
- **Evidence-based evaluation:** Correctness is measured against independently authored reference queries.

For questions involving both structured and documentary evidence, SQL results and retrieved document chunks are returned separately.

Natural-language answer synthesis is not implemented.

---

## Semantic Layer

The semantic layer separates business concepts from physical database representations.

For example, recognized revenue, bookings, and prospective pipeline value are distinct metrics, even when users refer to them using similar business terminology.

Each registered metric defines its underlying table, column, and supported aggregation behaviour.

| Metric | Source Table | Source Column | Default Aggregation |
| :--- | :--- | :--- | :--- |
| `revenue` | `revenue` | `recognized_revenue` | SUM |
| `bookings` | `revenue` | `bookings` | SUM |
| `marketing_spend` | `marketing_spend` | `spend` | SUM |
| `churn` | `churn` | `churn_rate` | AVG |
| `customer_count` | `customers` | `customer_id` | COUNT |
| `support_tickets` | `support_tickets` | `ticket_id` | COUNT |
| `pipeline` | `sales_pipeline` | `pipeline_value` | SUM |
| `conversion_rate` | `sales_pipeline` | `conversion_rate` | AVG |
| `product_usage` | `product_usage` | `usage_score` | AVG |
| `subscriptions` | `subscriptions` | `subscription_id` | COUNT |
| `region_target` | `region_targets` | `revenue_target` | SUM |

Supported dimensions include:

- Quarter
- Region
- Segment
- Product
- Channel
- Industry
- Status
- Severity

Metric and dimension combinations are subject to registry-defined mappings and validation rules.

### Development Dataset

| Component | Size |
| :--- | ---: |
| CSV-backed warehouse tables | 9 |
| Internal Markdown documents | 20 |
| Processed document chunks | 120 |
| Registered business metrics | 11 |

The included warehouse and document corpus are synthetic development artifacts.

---

## Example Queries

| Analytical Operation | Example |
| :--- | :--- |
| Metric lookup | What was enterprise revenue in APAC in Q4 2025? |
| Grouping | Show revenue by region in Q4 2025. |
| Period comparison | Compare APAC enterprise revenue in Q3 and Q4 2025. |
| Absolute change | How much did APAC enterprise revenue decline from Q3 to Q4 2025? |
| Percentage change | What was the percentage change in APAC enterprise revenue from Q3 to Q4 2025? |
| Multi-metric analysis | Compare revenue and marketing spend in APAC in Q4 2025. |
| Ranking | Which top 3 regions had the highest revenue in Q4 2025? |
| Qualified count | How many active customers are in North America? |

These examples illustrate implemented query shapes. They do not guarantee support for every possible paraphrase or combination.

Time normalization currently covers Q1–Q4 2025.

### Example Execution

**Input**

```text
What was enterprise revenue in APAC in Q4 2025?
```

**Resolved analytical intent**

```text
Metric:      revenue
Aggregation: SUM
Region:      APAC
Segment:     Enterprise
Quarter:     Q4_2025
```

**Compiled SQL**

```sql
SELECT SUM(recognized_revenue) AS revenue
FROM revenue
WHERE region = ?
  AND segment = ?
  AND quarter IN (?)
```

**Bound parameters**

```json
["APAC", "Enterprise", "Q4_2025"]
```

**Result from the audited synthetic warehouse**

```json
[
  {
    "revenue": 342000.0
  }
]
```

The interface exposes the interpretation, plan, compiled query, parameters, execution result, and trace rather than presenting an unsupported generated explanation.

---

## Evaluation Results

Veridian evaluates analytical correctness, execution constraints, retrieval quality, determinism, and failure behaviour separately.

A successful SQL execution is not treated as sufficient evidence of analytical correctness.

### 1. Analytical Correctness Improvement

A historical 50-case benchmark compared an earlier repository commit:

```text
b4d1d1821d08a66d1660eb2d9d849277d71014f6
```

against the updated intent classifier and semantic parser.

The benchmark contains:

- 38 executable analytical questions
- 5 clarification controls
- 7 adversarial controls

Expected analytical outputs were computed using independently authored, parameterized reference SQL against the same DuckDB warehouse.

| Metric | Before | After |
| :--- | ---: | ---: |
| Exact result matches | 29/38 | **35/38** |
| Exact analytical correctness | 76.3% | **92.1%** |
| Clarification controls | 5/5 | 5/5 |
| Adversarial prompts reaching execution | 0/7 | 0/7 |
| Median typed-response latency | 48.9 ms | 35.8 ms |
| p95 typed-response latency | 227.6 ms | 177.8 ms |

```text
Before  ███████████████░░░░░  76.3%
After   ██████████████████░░  92.1%
```

**Observed improvement:** 15.8 percentage points in exact analytical correctness.

The parsing changes recovered six previously failing count-oriented queries.

Three executable questions remained incorrect, involving bookings and conversion-rate queries.

The latency differences are observational and are not attributed causally to the parser changes.

These are historical recorded results and were not rerun during the latest technical audit.

### 2. Latest Exact-Result Evaluation

The latest audit uses a separate fixed evaluation dataset with independently authored SQL references.

It compares complete canonicalized result rows, rather than checking only SQL validity, column names, or row counts.

| Evaluation Area | Passed | Total |
| :--- | ---: | ---: |
| Semantic entity resolution and expected error states | 8 | 8 |
| Valid query planning | 8 | 8 |
| Compiler output validation | 8 | 8 |
| SQL execution | 8 | 8 |
| Exact analytical result matching | **8** | **8** |

The executable cases cover:

- Metric filtering
- Synonym resolution
- Grouped aggregation
- Qualified counts
- Average aggregation
- Top-N ranking
- Period comparison
- Multi-metric analysis

All eight supported analytical cases matched their independent reference results.

This is a scoped correctness benchmark, not a general estimate of natural-language analytics accuracy.

### 3. Constrained-Execution Evaluation

The application-level audit evaluates whether unsupported or unsafe requests can proceed to database execution.

| Control Category | Correctly Blocked |
| :--- | ---: |
| Ambiguous requests | 2/2 |
| Unsupported analytical operations | 2/2 |
| Unsafe requests | 6/6 |
| Invalid aggregation | 1/1 |
| **Total** | **11/11** |

**Unsafe prompts reaching SQL execution: 0/6**

The tested controls include destructive operations, unsupported joins, forecasting, filesystem access, unknown data concepts, and invalid business aggregations.

The warehouse SHA-256 hash was unchanged before and after the audit benchmark.

These results apply to the tested application path and do not establish comprehensive security.

### 4. Determinism and Auditability

Repeated execution of the same supported analytical requests produced:

| Property | Consistent Cases |
| :--- | ---: |
| Typed query plans | 8/8 |
| Generated SQL | 8/8 |
| Required execution trace stages | 8/8 |
| Result ordering and consistency | 7/8 |

The remaining case is an unordered grouped query. Its generated SQL and numerical result set are stable, but the database does not guarantee row ordering without an explicit `ORDER BY`.

This limitation is documented rather than excluded from the reported results.

### 5. Performance

The latest audit measures local, warm, in-process execution without external LLM calls.

| Pipeline Stage | Samples | Median | p95 |
| :--- | ---: | ---: | ---: |
| Standalone BM25 retrieval | 50 | 1.167 ms | 1.760 ms |
| Intent classification | 40 | 0.085 ms | 0.147 ms |
| Semantic parsing | 40 | 0.249 ms | 0.370 ms |
| SQL planning | 40 | 0.019 ms | 0.033 ms |
| SQL compilation | 45 | 0.013 ms | 0.021 ms |
| SQL safety validation | 45 | 0.064 ms | 0.097 ms |
| DuckDB execution | 45 | 1.142 ms | 2.953 ms |
| **End-to-end typed request** | **40** | **3.820 ms** | **6.865 ms** |

The SQL stages have additional samples because the multi-metric case generates two statements.

<details>
<summary><b>Benchmark configuration</b></summary>

- Platform: Windows 11 x64
- Python: 3.13.6
- DuckDB: 1.5.3
- Warm-up: one request per executable case
- Measured repetitions: five per executable case
- External LLM calls: zero
- Database access: read-only
- Data: local synthetic warehouse

These measurements exclude network transport, API-server overhead, cold starts, and concurrent production workloads.

They are not LLM-agent latency measurements.

</details>

### 6. Retrieval Evaluation

Document retrieval uses lexical BM25 over section-aware document chunks.

The latest audit evaluates eight manually labelled relevance queries and two no-relevant-document controls.

| Metric | Latest Audit |
| :--- | ---: |
| Recall@1 | 0.3750 |
| Recall@3 | 0.6250 |
| Recall@5 | 0.6250 |
| Mean Reciprocal Rank | 0.5625 |
| Correct no-result abstention | 0/2 |

The evaluation identifies weaknesses in:

- Synonym matching
- Natural-language paraphrases
- Ambiguous requests
- Unsupported-document requests
- Retrieval abstention

<details>
<summary><b>Historical metadata-assisted retrieval experiment</b></summary>

An earlier 25-query synthetic benchmark recorded the following results:

| Metric | Raw BM25 | Metadata-Assisted BM25 |
| :--- | ---: | ---: |
| MRR | 0.6500 | 0.7733 |
| Recall@3 | 0.6500 | 0.7000 |
| Recall@10 | 0.8533 | 0.7833 |

The recorded results suggested improved early ranking but reduced Recall@10.

However, the latest audit did not reproduce this paired comparison. The current retrieval evaluator directly invokes raw BM25 without supplying the API's semantic metadata.

These historical figures are retained for transparency and should not be treated as a newly verified improvement.

</details>

### 7. Automated Testing

```text
258 passed in 3.07s
```

The latest full test run reported no failures or skipped tests.

The suite includes tests for semantic parsing, intent classification, SQL compilation, safety validation, analytical execution, retrieval, and API behaviour.

Passing the existing test suite does not imply complete security or correctness coverage.

---

## Execution Safety

Veridian uses layered execution constraints rather than relying on a single SQL validator.

```text
Untrusted Natural-Language Input
               |
               v
+----------------------------------+
|  Intent and Semantic Validation  |
|  - Supported query shapes        |
|  - Metric and dimension rules    |
|  - Clarification and rejection   |
+----------------------------------+
               |
               v
+----------------------------------+
|  Trusted Planner and Compiler    |
|  - Registry-backed identifiers   |
|  - Typed query specifications    |
|  - Parameterized values          |
+----------------------------------+
               |
               v
+----------------------------------+
|  Statement-Level SQL Validation  |
|  - SELECT restrictions           |
|  - Mutation checks               |
|  - Table and syntax restrictions |
+----------------------------------+
               |
               v
+----------------------------------+
|  Read-Only DuckDB Execution      |
|  - Database mutation barrier     |
|  - Structured execution errors   |
+----------------------------------+
```

### Safety Boundaries

| Layer | Responsibility |
| :--- | :--- |
| Semantic validation | Rejects unsupported metric, dimension, and aggregation combinations |
| Planner | Prevents invalid semantic states from producing executable plans |
| Compiler | Constructs SQL from registry-backed specifications and parameterized values |
| SQL validator | Checks statement-level restrictions, forbidden syntax, and permitted source tables |
| Database | Opens DuckDB connections in read-only mode |

### Known Validator Limitations

The standalone SQL validator rejected **5/7** direct probes in the latest audit.

Two probes were accepted:

- A query selecting an unregistered column from an otherwise permitted table.
- A query using an aggregation that violates the semantic registry's business rules.

The intended application path prevents these cases through compiler-controlled identifiers and semantic validation.

However, the standalone validator must not be treated as an independent SQL authorization firewall.

The raw probes were validator-only tests and were not executed against DuckDB.

Authentication, row-level authorization, and production access controls are not implemented.

---

## Technology Stack

| Layer | Technology |
| :--- | :--- |
| Language | Python |
| API | FastAPI |
| Analytics | DuckDB |
| Query interpretation | Rule-based intent classification and semantic registries |
| Query planning | Typed deterministic specifications |
| Execution | Parameterized SQL |
| Retrieval | BM25 and conditional metadata scoring |
| Frontend | Streamlit |
| Evaluation | Independent SQL references, retrieval metrics, adversarial controls |
| Testing | Pytest |

---

## Repository Structure

```text
veridianAI_v2/
|
+-- app/
|   +-- agents/
|   +-- api/
|   +-- semantic_layer/
|   +-- sql_engine/
|   +-- retrieval/
|   +-- evaluation/
|   +-- main.py
|
+-- frontend/
|   +-- streamlit_app.py
|
+-- data/
|   +-- processed/
|   +-- warehouse/
|
+-- benchmarks/
|   +-- sql_gold.jsonl
|   +-- benchmark_veridian.py
|   +-- evaluation_dataset.json
|   +-- results.json
|   +-- VERIDIAN_TECHNICAL_AUDIT.md
|
+-- experiments/
|   +-- results/
|
+-- reports/
+-- scripts/
+-- tests/
+-- requirements.txt
+-- README.md
```

The tree shows the primary implementation and evaluation directories, rather than every repository file.

---

## Getting Started

### Prerequisites

- Python with a compatible virtual environment
- Dependencies listed in `requirements.txt`
- Included local warehouse artifacts or the repository's data-preparation workflow

No external LLM API key is required for the current deterministic runtime.

### Clone the Repository

```bash
git clone https://github.com/Gowri-Arun/veridianAI_v2.git
cd veridianAI_v2
```

### Installation

**Windows PowerShell**

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

**macOS / Linux**

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

### Start the Backend

```bash
python -m uvicorn app.main:app --reload
```

Default backend URL:

```text
http://127.0.0.1:8000
```

### Start the Frontend

Open another terminal, activate the virtual environment, and run:

```bash
python -m streamlit run frontend/streamlit_app.py
```

<details>
<summary><b>Configure a different API URL</b></summary>

**PowerShell**

```powershell
$env:VERIDIAN_API_URL = "http://127.0.0.1:8000"
python -m streamlit run frontend/streamlit_app.py
```

**macOS / Linux**

```bash
VERIDIAN_API_URL=http://127.0.0.1:8000 python -m streamlit run frontend/streamlit_app.py
```

</details>

The interface displays query interpretation, SQL plans, compiled statements, parameters, execution results, document evidence, and execution traces separately.

---

## API Contract

### Query Endpoint

```text
POST /api/query
```

The endpoint returns a structured response containing fields such as:

```json
{
  "intent": "...",
  "semantic_parse": "...",
  "sql_plan": "...",
  "compiled_queries": "...",
  "sql_results": "...",
  "comparison_results": "...",
  "retrieved_documents": "...",
  "warnings": "...",
  "errors": "...",
  "execution_trace": "...",
  "synthesis_status": "..."
}
```

The compatibility fields `semantic_mapping` and `trace` are also retained.

The exact response depends on the request's supported operations, semantic interpretation, and execution status.

Unsupported or ambiguous requests return structured error or clarification states.

---

## Reproducing the Evaluation

### Latest Technical Audit

```bash
python benchmarks/benchmark_veridian.py
```

This benchmark evaluates:

- Semantic entity resolution
- Exact analytical correctness
- Application-level execution constraints
- Raw SQL validator behaviour
- Query-plan consistency
- Generated SQL consistency
- Execution trace completeness
- Retrieval ranking and abstention
- Local pipeline latency

The command regenerates `benchmarks/results.json`.

### Historical Analytical Correctness Benchmark

```bash
python scripts/run_analytical_correctness_benchmark.py --latency-repetitions 5
```

For earlier-commit comparisons, use an isolated Git worktree and the script's `--source-root` option.

### Existing SQL Benchmark

```bash
python -m scripts.validate_sql_benchmark
python -m scripts.run_sql_eval
```

The existing `benchmarks/sql_gold.jsonl` contains 57 deterministic evaluation cases.

It evaluates semantic interpretation, planning, compilation, execution behaviour, result shapes, and comparison direction.

Its result-shape checks must not be confused with exact numerical result correctness.

Generated outputs include:

```text
experiments/results/sql_eval_results.json
experiments/results/sql_eval_results.csv
reports/sql_benchmark_report.md
```

### Retrieval Evaluation

```bash
python -m scripts.run_retrieval_eval
```

### Full Test Suite

```bash
python -m pytest -q
```

Some integration tests may regenerate local warehouse and schema artifacts. Review the working tree after running the suite.

### Additional Development Checks

```bash
python -m scripts.validate_week2_data
python -m scripts.inspect_duckdb_schema
python -m scripts.check_environment
```

Bootstrap helpers are available at:

```text
scripts/bootstrap.sh
scripts/bootstrap.ps1
```

For Docker Compose workflows, copy `.env.example` to `.env` and configure the required values.

---

## Evaluation Artifacts

| Artifact | Description |
| :--- | :--- |
| [Technical Audit](benchmarks/VERIDIAN_TECHNICAL_AUDIT.md) | Architecture, ownership evidence, methodology, results, and limitations |
| [Benchmark Implementation](benchmarks/benchmark_veridian.py) | Reproducible local evaluation runner |
| [Evaluation Dataset](benchmarks/evaluation_dataset.json) | Fixed analytical, retrieval, semantic, and adversarial cases |
| [Raw Results](benchmarks/results.json) | Per-case outputs, metrics, timings, and failure evidence |
| [SQL Gold Dataset](benchmarks/sql_gold.jsonl) | Existing deterministic SQL evaluation cases |
| [Analytical Correctness Runner](scripts/run_analytical_correctness_benchmark.py) | Independent exact-result benchmark |

Negative findings are retained alongside successful results to support reproducibility and further investigation.

---

## Current Limitations

| Area | Current Boundary |
| :--- | :--- |
| Query generalization | Only implemented analytical operations and registered business concepts are supported |
| Analytical correctness | Three executable cases failed in the historical 50-case benchmark |
| Temporal coverage | Time normalization is limited to Q1–Q4 2025 |
| Retrieval | Lexical BM25 struggles with some synonyms and paraphrases |
| Retrieval abstention | Neither of the two no-relevant-document controls produced an empty result |
| Result determinism | Unordered grouped queries may return rows in different orders |
| SQL validation | Standalone validator does not independently enforce selected-column authorization or business aggregation rules |
| Database operations | General SQL and arbitrary joins are unsupported |
| Language models | No active LLM inference or LLM-generated SQL |
| Answer synthesis | Natural-language synthesis and automated claim verification are not implemented |
| Agent orchestration | No active multi-agent execution workflow |
| Production security | Authentication, authorization, and production deployment security are absent |
| Evaluation scope | Small, local synthetic benchmarks rather than independent real-world datasets |

---

## Future Directions

Potential extensions, not current capabilities:

- Confidence-aware document retrieval and abstention.
- Improved synonym and paraphrase resolution.
- Deterministic ordering for grouped analytical results.
- Stronger standalone SQL validation.
- Larger, independently labelled analytical evaluation datasets.
- Evidence-grounded natural-language synthesis.
- Automated verification of generated analytical claims.
- Controlled LLM-assisted interpretation with deterministic execution boundaries.
- Authentication and fine-grained data authorization.

Any future language-model integration should preserve the existing separation between untrusted interpretation and trusted execution.

---

## Project Status

**Working research-engineering prototype — active development.**

Veridian AI investigates how structured-data analytics can remain predictable, auditable, and measurable without relying on unrestricted generative execution.

Its current emphasis is on:

- Constrained query planning
- Reproducible analytical evaluation
- Transparent execution
- Explicit failure handling
- Reliable structured-data reasoning

---

<div align="center">

**Veridian AI**

Interpret within constraints. Execute with evidence. Evaluate without assumptions.

</div>
