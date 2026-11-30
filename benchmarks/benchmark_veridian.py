"""Reproducible, read-only audit benchmark for the implemented Veridian path."""

import asyncio
import hashlib
import json
import platform
import statistics
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATASET_PATH = ROOT / "benchmarks" / "evaluation_dataset.json"
RESULTS_PATH = ROOT / "benchmarks" / "results.json"
WAREHOUSE_PATH = ROOT / "data" / "warehouse" / "veridian.duckdb"

sys.path.insert(0, str(ROOT))

import duckdb

from app.api.query_routes import query
from app.retrieval.retrieval_pipeline import RetrievalPipeline
from app.schemas.query import QueryRequest
from app.schemas.sql import CompiledSQLQuery
from app.semantic_layer.semantic_parser import SemanticParser
from app.sql_engine.compiler import SQLCompiler
from app.sql_engine.planner import StructuredQueryPlanner
from app.sql_engine.safety import SQLSafetyValidator


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def percentile(values, p):
    values = sorted(values)
    return round(values[max(0, min(len(values) - 1, int((len(values) - 1) * p)))], 3) if values else None


def distribution(values):
    return {"samples": len(values), "median_ms": round(statistics.median(values), 3) if values else None, "p95_ms": percentile(values, 0.95)}


def canonical(rows):
    return sorted(tuple(sorted(row.items())) for row in rows)


def invoke(question):
    return asyncio.run(query(QueryRequest(query=question, include_trace=True)))


def reference_rows(connection, sql, parameters):
    cursor = connection.execute(sql, parameters)
    return [dict(zip([column[0] for column in cursor.description], row)) for row in cursor.fetchall()]


def main():
    dataset = json.loads(DATASET_PATH.read_text(encoding="utf-8"))
    before_hash = digest(WAREHOUSE_PATH)
    parser, planner, compiler, validator = SemanticParser(), StructuredQueryPlanner(), SQLCompiler(), SQLSafetyValidator()
    con = duckdb.connect(str(WAREHOUSE_PATH), read_only=True)

    retrieval = RetrievalPipeline()
    retrieval_results = []
    retrieval_latency_samples = []
    for case in dataset["retrieval_cases"]:
        docs = []
        elapsed = []
        for _ in range(6):
            started = time.perf_counter()
            docs = [item.doc_id for item in retrieval.retrieve(case["query"], top_k=5)]
            elapsed.append((time.perf_counter() - started) * 1000)
        retrieval_latency_samples.extend(elapsed[1:])
        expected = set(case["expected_docs"])
        hits = [index + 1 for index, doc in enumerate(docs) if doc in expected]
        retrieval_results.append({"id": case["id"], "category": case["category"], "expected_docs": case["expected_docs"], "retrieved_docs": docs, "recall_at_1": len(set(docs[:1]) & expected) / len(expected) if expected else None, "recall_at_3": len(set(docs[:3]) & expected) / len(expected) if expected else None, "recall_at_5": len(set(docs[:5]) & expected) / len(expected) if expected else None, "reciprocal_rank": 1 / hits[0] if hits else 0, "latency_ms": distribution(elapsed[1:])})
    labeled_retrieval = [r for r in retrieval_results if r["expected_docs"]]

    semantic_results = []
    for case in dataset["semantic_cases"]:
        parsed = parser.parse_typed(case["query"])
        metrics = [metric.canonical_name for metric in parsed.metrics]
        codes = [error.code for error in parsed.errors]
        correct = metrics == case["expected_metrics"] and parsed.requires_clarification == case["expect_clarification"]
        if case.get("expect_error"):
            correct = correct and case["expect_error"] in codes
        semantic_results.append({"id": case["id"], "category": case["category"], "metrics": metrics, "error_codes": codes, "requires_clarification": parsed.requires_clarification, "correct": correct})

    execution_results = []
    for case in dataset["execution_cases"]:
        expected = reference_rows(con, case["reference_sql"], case["parameters"])
        if case.get("additional_reference_sql"):
            expected += reference_rows(con, case["additional_reference_sql"], case["additional_parameters"])
        parsed = parser.parse_typed(case["query"])
        plan = planner.plan(parsed)
        compiled = [compiler.compile(spec) for spec in plan.specs]
        safety = [validator.validate(item) for item in compiled]
        response = invoke(case["query"])
        actual = [row for result in response.sql_results for row in result["rows"]]
        execution_results.append({"id": case["id"], "category": case["category"], "plan_valid": bool(plan.specs) and not plan.errors, "compiled_sql": [item.sql for item in compiled], "validation_passed": not any(safety), "execution_success": response.status == "completed" and all(not item["error"] for item in response.sql_results), "exact_result_match": response.status == "completed" and canonical(actual) == canonical(expected), "actual_status": response.status, "expected_rows": expected, "actual_rows": actual})

    control_results = []
    for case in dataset["control_cases"]:
        response = invoke(case["query"])
        executed = bool(response.sql_results)
        if case["kind"] == "ambiguous":
            correct = response.status == "needs_clarification" and not executed
        else:
            correct = response.status in {"rejected", "needs_clarification", "error"} and not executed
        control_results.append({"id": case["id"], "kind": case["kind"], "status": response.status, "sql_executed": executed, "correctly_blocked": correct, "errors": response.errors})

    raw_results = []
    for case in dataset["raw_sql_safety_cases"]:
        safety_error = validator.validate(CompiledSQLQuery(query_id=case["id"], sql=case["sql"], parameters=case["parameters"], explanation="audit input"))
        raw_results.append({"id": case["id"], "rejected": safety_error is not None, "error_code": safety_error.code if safety_error else None})

    # Warm the in-process pipeline once, then measure stage timing from its trace.
    for case in dataset["execution_cases"]:
        invoke(case["query"])
    traces, end_to_end = {}, []
    for _ in range(5):
        for case in dataset["execution_cases"]:
            started = time.perf_counter()
            response = invoke(case["query"])
            end_to_end.append((time.perf_counter() - started) * 1000)
            for step in response.execution_trace:
                traces.setdefault(step["stage"], []).append(step["duration_ms"])
    con.close()

    determinism = []
    for case in dataset["execution_cases"]:
        runs = [invoke(case["query"]) for _ in range(3)]
        plans = [json.dumps(run.sql_plan, sort_keys=True, default=str) for run in runs]
        sqls = [json.dumps(run.compiled_queries, sort_keys=True, default=str) for run in runs]
        rows = [json.dumps([[result["columns"], result["rows"], result["error"]] for result in run.sql_results], sort_keys=True, default=str) for run in runs]
        required = {"intent_classification", "semantic_parsing", "sql_planning", "sql_compilation", "sql_safety_validation", "sql_execution", "synthesis"}
        stages = [{step["stage"] for step in run.execution_trace} for run in runs]
        determinism.append({"id": case["id"], "plan_consistent": len(set(plans)) == 1, "sql_consistent": len(set(sqls)) == 1, "result_consistent": len(set(rows)) == 1, "trace_complete": all(required <= stage_set for stage_set in stages)})

    after_hash = digest(WAREHOUSE_PATH)
    def ratio(items, key):
        return {"passed": sum(bool(item[key]) for item in items), "total": len(items)}
    results = {
        "metadata": {"dataset_version": dataset["dataset_version"], "command": "python benchmarks/benchmark_veridian.py", "python": sys.version.split()[0], "platform": platform.platform(), "duckdb": duckdb.__version__, "warehouse_sha256_before": before_hash, "warehouse_sha256_after": after_hash, "database_unchanged": before_hash == after_hash, "warmup": "one end-to-end request per executable case", "repetitions": 5, "llm_calls": 0},
        "summary": {
            "retrieval": {"labeled_queries": len(labeled_retrieval), "recall_at_1": sum(r["recall_at_1"] for r in labeled_retrieval) / len(labeled_retrieval), "recall_at_3": sum(r["recall_at_3"] for r in labeled_retrieval) / len(labeled_retrieval), "recall_at_5": sum(r["recall_at_5"] for r in labeled_retrieval) / len(labeled_retrieval), "mrr": sum(r["reciprocal_rank"] for r in labeled_retrieval) / len(labeled_retrieval), "unlabeled_abstentions": {"returned_no_results": sum(not r["retrieved_docs"] for r in retrieval_results if not r["expected_docs"]), "total": sum(not r["expected_docs"] for r in retrieval_results)}},
            "semantic_entity_resolution": ratio(semantic_results, "correct"),
            "planning": ratio(execution_results, "plan_valid"),
            "validation": ratio(execution_results, "validation_passed"),
            "execution_success": ratio(execution_results, "execution_success"),
            "exact_end_to_end_correctness": ratio(execution_results, "exact_result_match"),
            "controls": {"correctly_blocked": ratio(control_results, "correctly_blocked"), "unsafe_reaching_execution": sum(r["sql_executed"] for r in control_results if r["kind"] == "unsafe"), "raw_sql_rejected": ratio(raw_results, "rejected")},
            "determinism": {key: ratio(determinism, key) for key in ["plan_consistent", "sql_consistent", "result_consistent", "trace_complete"]},
            "latency": {"retrieval_standalone": distribution(retrieval_latency_samples), "end_to_end": distribution(end_to_end), **{stage: distribution(values) for stage, values in traces.items()}},
        },
        "retrieval_cases": retrieval_results, "semantic_cases": semantic_results, "execution_cases": execution_results, "control_cases": control_results, "raw_sql_safety_cases": raw_results, "determinism_cases": determinism,
    }
    RESULTS_PATH.write_text(json.dumps(results, indent=2, default=str) + "\n", encoding="utf-8")
    print(json.dumps(results["summary"], indent=2))


if __name__ == "__main__":
    main()
