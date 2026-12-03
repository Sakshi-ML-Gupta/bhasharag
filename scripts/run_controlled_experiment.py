"""
Controlled 3-Configuration Experiment & Statistical Validation Runner for BhashaRAG.

Configurations:
  - dense_only    (Config A): Pure Qdrant multilingual-e5-small cosine retrieval
  - hybrid        (Config B): Dense + BM25 + Section Anchors + RRF
  - english_pivot (Config C): Indic->En IndicTranslator + Hybrid + En LLM + En->Indic IndicTranslator

Outputs:
  - Run-level JSONL log in rag_test_results/
  - Summary JSON with Core-7 vs Exploratory splits, p50/p95 latency, token usage,
    paired bootstrap 95% CIs, and McNemar's test p-values.
"""

import argparse
import asyncio
import json
import math
import random
import statistics
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from config import settings
from services.indic_translator import IndicTranslator
from services.rag_pipeline import GroundedRAGEngine, LOCALIZED_REFUSALS, ROMANIZED_REFUSALS
from services.vector_db import VectorStoreManager

CORE_7_LANGUAGES = {"en", "hi", "mr", "bn", "ta", "te", "gu"}

REFUSAL_MARKERS = {
    "information not found", "not found in the uploaded", "not located",
    "তথ্য পাওয়া যায়নি", "जानकारी नहीं मिली", "माहिती आढळली नाही",
    "માહિતી મળી નથી", "ਜਾਣਕਾਰੀ ਨਹੀਂ ਮਿਲੀ", "ସୂଚନା ମିଳିଲା ନାହିଁ",
    "தகவல் காணப்படவில்லை", "సమాచారం కనుగొనబడలేదు", "ಮಾಹಿತಿ ಕಂಡುಬಂದಿಲ್ಲ",
    "വിവരങ്ങൾ ലഭ്യമല്ല", "معلومات نہیں مل سکیں", "मोनाखै", "लब्भी",
}
REFUSAL_MARKERS.update(v.lower() for v in LOCALIZED_REFUSALS.values())
REFUSAL_MARKERS.update(v.lower() for v in ROMANIZED_REFUSALS.values())


def percentile(vals: List[float], p: float) -> float:
    if not vals:
        return 0.0
    s = sorted(vals)
    k = (len(s) - 1) * (p / 100.0)
    f = int(k)
    c = min(f + 1, len(s) - 1)
    if f == c:
        return s[f]
    return s[f] + (s[c] - s[f]) * (k - f)


def paired_bootstrap_ci(
    a_vals: List[int], b_vals: List[int], n_boot: int = 1000, seed: int = 42
) -> Dict[str, Any]:
    """Compute 95% paired bootstrap CI for mean(b) - mean(a)."""
    if not a_vals or len(a_vals) != len(b_vals):
        return {"diff": 0.0, "ci_low": 0.0, "ci_high": 0.0, "n": 0}
    rng = random.Random(seed)
    n = len(a_vals)
    diffs = []
    for _ in range(n_boot):
        idxs = [rng.randrange(n) for _ in range(n)]
        ma = sum(a_vals[i] for i in idxs) / n
        mb = sum(b_vals[i] for i in idxs) / n
        diffs.append(mb - ma)
    diffs.sort()
    obs = (sum(b_vals) / n) - (sum(a_vals) / n)
    return {
        "n": n,
        "diff": round(obs, 4),
        "ci_low": round(diffs[int(0.025 * n_boot)], 4),
        "ci_high": round(diffs[int(0.975 * n_boot)], 4),
    }


def mcnemar_test(a_pass: List[int], b_pass: List[int]) -> Dict[str, Any]:
    """Compute continuity-corrected McNemar's chi-square and exact binomial p-value."""
    if not a_pass or len(a_pass) != len(b_pass):
        return {"b_only": 0, "a_only": 0, "chi2": 0.0, "p_value_exact": 1.0}
    a_only = sum(1 for a, b in zip(a_pass, b_pass) if a == 1 and b == 0)
    b_only = sum(1 for a, b in zip(a_pass, b_pass) if a == 0 and b == 1)
    disc = a_only + b_only
    if disc == 0:
        return {"a_only": a_only, "b_only": b_only, "chi2": 0.0, "p_value_exact": 1.0}
    chi2 = ((abs(a_only - b_only) - 1) ** 2) / disc if abs(a_only - b_only) >= 1 else 0.0
    # Exact two-sided binomial p-value under p=0.5
    k_min = min(a_only, b_only)
    p_exact = min(1.0, 2.0 * sum(math.comb(disc, k) * (0.5 ** disc) for k in range(k_min + 1)))
    return {
        "a_only": a_only,
        "b_only": b_only,
        "chi2": round(chi2, 4),
        "p_value_exact": round(p_exact, 4),
    }


async def run_single(
    config_name: str,
    item: Dict[str, Any],
    doc_id: str,
    vm: VectorStoreManager,
    engine: GroundedRAGEngine,
    trans: IndicTranslator,
    retrieval_only: bool = False,
) -> Dict[str, Any]:
    qid = item["question_id"]
    req_lang = item["language_code"]
    query = item["query"]
    group = "core_7" if req_lang in CORE_7_LANGUAGES else "exploratory"

    t0 = time.perf_counter()
    lid = trans.detect_language_detailed(query)
    search_query = query
    pivot_q_status = "not_needed"
    pivot_a_status = "not_needed"

    if config_name == "english_pivot" and req_lang != "en":
        q_tr = trans.translate_with_status(query, src_lang=req_lang, tgt_lang="en", protect_citations=False)
        pivot_q_status = q_tr["status"]
        if q_tr["status"] == "ok" and q_tr["translated_text"]:
            search_query = q_tr["translated_text"]

    t_ret0 = time.perf_counter()
    if config_name == "dense_only":
        ctx = await vm.dense_search(search_query, limit=settings.SEARCH_LIMIT_ENUMERATIVE, doc_id=doc_id)
    else:
        ctx = await vm.hybrid_search(search_query, limit=settings.SEARCH_LIMIT_ENUMERATIVE, doc_id=doc_id)
    t_ret = time.perf_counter() - t_ret0

    if retrieval_only:
        return {
            "question_id": qid,
            "language_code": req_lang,
            "group": group,
            "config": config_name,
            "detected_input_lang": lid["language"],
            "retrieved_pages": [c["page"] for c in ctx],
            "retrieved_sections": [c.get("section", "") for c in ctx],
            "top_score": round(max((c["score"] for c in ctx), default=0.0), 4),
            "t_retrieval_s": round(t_ret, 4),
            "t_total_s": round(time.perf_counter() - t0, 4),
        }

    if config_name == "english_pivot" and req_lang != "en":
        out = await engine.generate_answer(
            query=search_query,
            contexts=ctx,
            explicit_lang="en",
            script="Latin",
            doc_id=doc_id,
            lid_detector=trans,
        )
        ans_en = out.get("answer", "")
        a_tr = trans.translate_with_status(ans_en, src_lang="en", tgt_lang=req_lang, protect_citations=True)
        pivot_a_status = a_tr["status"]
        if a_tr["status"] == "ok" and a_tr["translated_text"]:
            ans = a_tr["translated_text"]
            val_res = engine._validate_response_language(ans, target_lang=req_lang, target_script="Native", lid_detector=trans)
            val_status = "passed" if val_res["valid"] else f"failed:{val_res['reason']}"
            actual_lang = val_res.get("detected_lang", req_lang)
        else:
            ans = ans_en
            val_status = f"pivot_failed:{a_tr['status']}"
            actual_lang = "en"
    else:
        out = await engine.generate_answer(
            query=query,
            contexts=ctx,
            explicit_lang=req_lang,
            script="Native" if req_lang != "en" else "Latin",
            doc_id=doc_id,
            lid_detector=trans,
        )
        ans = out.get("answer", "")
        val_status = out.get("language_validation_status", "unknown")
        actual_lang = out.get("actual_output_language", req_lang)

    t_total = time.perf_counter() - t0
    is_err = ans.startswith("LLM generation error:")
    is_abst = any(m in ans.lower() for m in REFUSAL_MARKERS)
    cites = out.get("citations", [])
    tok = out.get("token_usage", {})
    cit_sup = out.get("citation_support", {})

    return {
        "question_id": qid,
        "language_code": req_lang,
        "group": group,
        "config": config_name,
        "detected_input_lang": lid["language"],
        "actual_output_lang": actual_lang,
        "pivot_query_status": pivot_q_status,
        "pivot_answer_status": pivot_a_status,
        "language_validation_status": val_status,
        "is_error": is_err,
        "is_abstention": is_abst,
        "is_truncated": out.get("is_truncated", False),
        "retrieved_pages": [c["page"] for c in ctx],
        "retrieved_sections": [c.get("section", "") for c in ctx],
        "citations": cites,
        "citation_supported_count": len(cit_sup.get("supported_citations", [])),
        "citation_unsupported_count": len(cit_sup.get("unsupported_citations", [])),
        "numerical_operator_verified": out.get("numerical_operator_check", {}).get("verified", True),
        "t_retrieval_s": round(t_ret, 4),
        "t_total_s": round(t_total, 4),
        "input_tokens": tok.get("input_tokens", 0),
        "output_tokens": tok.get("output_tokens", 0),
        "llm_calls": tok.get("llm_calls", 0),
        "answer": ans,
    }


def summarize_config(recs: List[Dict[str, Any]], retrieval_only: bool) -> Dict[str, Any]:
    n = len(recs)
    ret_lats = [r["t_retrieval_s"] for r in recs]
    tot_lats = [r["t_total_s"] for r in recs]
    if retrieval_only:
        non_empty = sum(1 for r in recs if r["retrieved_pages"])
        return {
            "runs": n,
            "non_empty_retrieval": f"{non_empty}/{n}",
            "retrieval_p50_s": round(percentile(ret_lats, 50), 4),
            "retrieval_p95_s": round(percentile(ret_lats, 95), 4),
            "avg_top_score": round(statistics.mean(r["top_score"] for r in recs), 4),
        }

    ok_runs = [r for r in recs if not r["is_error"]]
    absts = sum(1 for r in ok_runs if r["is_abstention"])
    answered = [r for r in ok_runs if not r["is_abstention"]]
    val_ok = sum(1 for r in ok_runs if r["language_validation_status"] in ("passed", "corrected"))
    truncs = sum(1 for r in ok_runs if r["is_truncated"])
    cited = sum(1 for r in answered if len(r["citations"]) > 0)
    return {
        "runs": n,
        "completed_no_error": len(ok_runs),
        "errors": n - len(ok_runs),
        "abstentions": absts,
        "answered": len(answered),
        "answered_with_citations": f"{cited}/{len(answered)}" if answered else "0/0",
        "validation_pass": f"{val_ok}/{len(ok_runs)}" if ok_runs else "0/0",
        "truncated": truncs,
        "latency_p50_s": round(percentile(tot_lats, 50), 3),
        "latency_p95_s": round(percentile(tot_lats, 95), 3),
        "avg_input_tokens": round(statistics.mean(r["input_tokens"] for r in recs), 1),
        "avg_output_tokens": round(statistics.mean(r["output_tokens"] for r in recs), 1),
        "avg_llm_calls": round(statistics.mean(r["llm_calls"] for r in recs), 2),
    }


async def main():
    parser = argparse.ArgumentParser(description="BhashaRAG Controlled 3-Config Experiment Runner")
    parser.add_argument("--configs", nargs="+", default=["dense_only", "hybrid", "english_pivot"], choices=["dense_only", "hybrid", "english_pivot"])
    parser.add_argument("--core-only", action="store_true", help="Run only the 7 core languages (14 questions)")
    parser.add_argument("--retrieval-only", action="store_true", help="Compare retrieval only (0 LLM tokens)")
    args = parser.parse_args()

    with open("d:/sakshi/bhasharag/rag_test_results/social_media_rag_results_20261120_032356.json", encoding="utf-8") as f:
        dataset = json.load(f)

    if args.core_only:
        dataset = [x for x in dataset if x["language_code"] in CORE_7_LANGUAGES]

    doc_id = dataset[0]["document_id"]
    trans = IndicTranslator()
    vm = VectorStoreManager()
    await vm._build_bm25_index()
    engine = GroundedRAGEngine()

    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    out_dir = Path("d:/sakshi/bhasharag/rag_test_results")
    out_dir.mkdir(parents=True, exist_ok=True)
    jsonl_path = out_dir / f"controlled_experiment_{ts}.jsonl"
    summary_path = out_dir / f"controlled_experiment_{ts}_summary.json"

    all_records: Dict[str, List[Dict[str, Any]]] = {c: [] for c in args.configs}
    with jsonl_path.open("w", encoding="utf-8") as log_f:
        for cfg in args.configs:
            print(f"\n=== Running Config: {cfg} ({len(dataset)} questions) ===", flush=True)
            for idx, item in enumerate(dataset, 1):
                rec = await run_single(cfg, item, doc_id, vm, engine, trans, retrieval_only=args.retrieval_only)
                all_records[cfg].append(rec)
                log_f.write(json.dumps(rec, ensure_ascii=False) + "\n")
                log_f.flush()
                print(f"[{cfg}] [{idx:02d}/{len(dataset)}] {rec['question_id']} pages={rec['retrieved_pages'][:4]} t={rec['t_total_s']}s", flush=True)

    summary: Dict[str, Any] = {
        "timestamp": ts,
        "dataset_size": len(dataset),
        "core_only": args.core_only,
        "retrieval_only": args.retrieval_only,
        "configs": {cfg: summarize_config(recs, args.retrieval_only) for cfg, recs in all_records.items()},
        "statistical_comparisons": {},
    }

    if not args.retrieval_only and "dense_only" in all_records and "hybrid" in all_records:
        a_ans = [1 if (not r["is_error"] and not r["is_abstention"]) else 0 for r in all_records["dense_only"]]
        b_ans = [1 if (not r["is_error"] and not r["is_abstention"]) else 0 for r in all_records["hybrid"]]
        summary["statistical_comparisons"]["dense_vs_hybrid_answered"] = {
            "bootstrap_95_ci": paired_bootstrap_ci(a_ans, b_ans),
            "mcnemar": mcnemar_test(a_ans, b_ans),
        }

    summary_path.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    print("\n=== EXPERIMENT SUMMARY ===")
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    print(f"\nRun-level log: {jsonl_path}")
    print(f"Summary JSON:  {summary_path}")


if __name__ == "__main__":
    asyncio.run(main())
