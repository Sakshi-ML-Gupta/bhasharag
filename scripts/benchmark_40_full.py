import asyncio
import json
import statistics
import sys
import time
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from config import settings
from services.indic_translator import IndicTranslator
from services.rag_pipeline import GroundedRAGEngine, LOCALIZED_REFUSALS, ROMANIZED_REFUSALS
from services.vector_db import VectorStoreManager


def percentile(vals, p):
    if not vals:
        return 0.0
    s = sorted(vals)
    k = (len(s) - 1) * (p / 100.0)
    f = int(k)
    c = min(f + 1, len(s) - 1)
    if f == c:
        return s[f]
    return s[f] + (s[c] - s[f]) * (k - f)


async def main():
    with open("d:/sakshi/bhasharag/rag_test_results/social_media_rag_results_20261120_032356.json", encoding="utf-8") as f:
        data = json.load(f)

    doc_id = data[0]["document_id"]
    trans = IndicTranslator()
    vm = VectorStoreManager()
    await vm._build_bm25_index()
    engine = GroundedRAGEngine()

    refusal_markers = {
        "information not found", "not found in the uploaded", "not located",
        "তথ্য পাওয়া যায়নি", "जानकारी नहीं मिली", "माहिती आढळली नाही",
        "માહિતી મળી નથી", "ਜਾਣਕਾਰੀ ਨਹੀਂ ਮਿਲੀ", "ସୂଚନା ମିଳିଲା ନାହିଁ",
        "தகவல் காணப்படவில்லை", "సమాచారం కనుగొనబడలేదు", "ಮಾಹಿತಿ ಕಂಡುಬಂದಿಲ್ಲ",
        "വിവരങ്ങൾ ലഭ്യമല്ല", "معلومات نہیں مل سکیں", "मोनाखै", "लब्भी",
    }
    refusal_markers.update(v.lower() for v in LOCALIZED_REFUSALS.values())
    refusal_markers.update(v.lower() for v in ROMANIZED_REFUSALS.values())

    records = []
    per_lang = defaultdict(list)

    for idx, item in enumerate(data, 1):
        qid = item["question_id"]
        req_lang = item["language_code"]
        query = item["query"]

        t0 = time.perf_counter()
        t_lid0 = time.perf_counter()
        lid = trans.detect_language_detailed(query)
        t_lid = time.perf_counter() - t_lid0

        t_ret0 = time.perf_counter()
        ctx = await vm.hybrid_search(query, limit=settings.SEARCH_LIMIT_ENUMERATIVE, doc_id=doc_id)
        t_ret = time.perf_counter() - t_ret0

        out = await engine.generate_answer(
            query=query,
            contexts=ctx,
            explicit_lang=req_lang,
            script="Native" if req_lang != "en" else "Latin",
            doc_id=doc_id,
            lid_detector=trans,
        )
        t_total = time.perf_counter() - t0

        ans = out.get("answer", "")
        cites = out.get("citations", [])
        is_abst = any(m in ans.lower() for m in refusal_markers)
        val_status = out.get("language_validation_status", "unknown")
        tok = out.get("token_usage", {})
        rec = {
            "qid": qid,
            "requested_lang": req_lang,
            "detected_input_lang": lid["language"],
            "actual_output_lang": out.get("actual_output_language", req_lang),
            "validation_status": val_status,
            "translation_status": out.get("translation_status", ""),
            "is_abstention": is_abst,
            "retrieved_pages": [c["page"] for c in ctx],
            "citations": cites,
            "t_total_s": round(t_total, 4),
            "t_lid_s": round(t_lid, 4),
            "t_ret_s": round(t_ret, 4),
            "t_llm_s": out.get("timings", {}).get("llm_s", 0.0),
            "t_val_s": out.get("timings", {}).get("validation_s", 0.0),
            "citation_support": out.get("citation_support", {}),
            "numerical_operator_verified": out.get("numerical_operator_check", {}).get("verified", True),
            "input_tokens": tok.get("input_tokens", 0),
            "output_tokens": tok.get("output_tokens", 0),
            "llm_calls": tok.get("llm_calls", 0),
            "answer": ans,
        }
        records.append(rec)
        per_lang[req_lang].append(rec)
        print(
            f"[{idx:02d}/40] {qid:7s} | in={lid['language']:3s} req={req_lang:3s} act={rec['actual_output_lang']:3s} | val={val_status:10s} | abst={str(is_abst):5s} | cites={cites} | {t_total:.2f}s | tok={rec['input_tokens']}+{rec['output_tokens']}",
            flush=True,
        )

    latencies = [r["t_total_s"] for r in records]
    in_toks = [r["input_tokens"] for r in records]
    out_toks = [r["output_tokens"] for r in records]
    llm_calls = [r["llm_calls"] for r in records]
    absts = sum(1 for r in records if r["is_abstention"])
    val_ok = sum(1 for r in records if r["validation_status"] in ("passed", "corrected"))
    lid_ok = sum(1 for r in records if r["detected_input_lang"] == r["requested_lang"])
    cited_ok = sum(1 for r in records if (not r["is_abstention"] and len(r["citations"]) > 0))
    core_7 = {"en", "hi", "mr", "bn", "ta", "te", "gu"}
    core_recs = [r for r in records if r["requested_lang"] in core_7]
    exp_recs = [r for r in records if r["requested_lang"] not in core_7]
    num_verified = sum(1 for r in records if r.get("numerical_operator_verified", True))

    summary = {
        "total": len(records),
        "lid_accuracy": f"{lid_ok}/{len(records)} ({100*lid_ok/len(records):.1f}%)",
        "validation_pass_rate": f"{val_ok}/{len(records)} ({100*val_ok/len(records):.1f}%)",
        "numerical_operator_verified": f"{num_verified}/{len(records)} ({100*num_verified/len(records):.1f}%)",
        "abstentions": f"{absts}/{len(records)} ({100*absts/len(records):.1f}%)",
        "non_abst_with_citations": f"{cited_ok}/{len(records)-absts}",
        "core_7_summary": {
            "languages": sorted(core_7),
            "count": len(core_recs),
            "lid_match": sum(1 for r in core_recs if r["detected_input_lang"] == r["requested_lang"]),
            "val_pass": sum(1 for r in core_recs if r["validation_status"] in ("passed", "corrected")),
            "abstentions": sum(1 for r in core_recs if r["is_abstention"]),
        },
        "exploratory_summary": {
            "count": len(exp_recs),
            "lid_match": sum(1 for r in exp_recs if r["detected_input_lang"] == r["requested_lang"]),
            "val_pass": sum(1 for r in exp_recs if r["validation_status"] in ("passed", "corrected")),
            "abstentions": sum(1 for r in exp_recs if r["is_abstention"]),
        },
        "latency_avg_s": round(statistics.mean(latencies), 3),
        "latency_p50_s": round(percentile(latencies, 50), 3),
        "latency_p95_s": round(percentile(latencies, 95), 3),
        "avg_input_tokens": round(statistics.mean(in_toks), 1),
        "avg_output_tokens": round(statistics.mean(out_toks), 1),
        "avg_llm_calls": round(statistics.mean(llm_calls), 2),
        "per_language": {
            lang: {
                "count": len(items),
                "lid_match": sum(1 for i in items if i["detected_input_lang"] == lang),
                "val_pass": sum(1 for i in items if i["validation_status"] in ("passed", "corrected")),
                "abstentions": sum(1 for i in items if i["is_abstention"]),
                "avg_latency_s": round(statistics.mean(i["t_total_s"] for i in items), 3),
            }
            for lang, items in per_lang.items()
        },
    }

    print("\n=== BENCHMARK SUMMARY ===")
    print(json.dumps(summary, indent=2, ensure_ascii=False))

    out_path = Path("d:/sakshi/bhasharag/rag_test_results/benchmark_40_post_hardening.json")
    out_path.write_text(json.dumps({"summary": summary, "records": records}, indent=2, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    asyncio.run(main())
