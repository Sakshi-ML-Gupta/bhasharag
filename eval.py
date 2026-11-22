# eval.py — end-to-end RAG evaluation
import asyncio
import json
import time
import traceback

TEST_QUERIES = [
    ("§6.8 username denormalized onto posts and stories, what problem if user changes username, does §10.10 update_profile fix it, what orphan data does §13.2 delete_user leave", "te"),
    ("§9.2 requests library vs provider-agnostic claim, explain contradiction", "ks"),
    ("Kashmiri language mention in report, where is it, except dropdown lists", "ks"),
    ("§10.8 jsonify posts reverse insertion order TinyDB delete recreate, does [::-1] guarantee newest-first, §6.2 integer keys", "pa"),
    ("§10.3 and §10.4 signup vs login difference, which password hashing algorithm", "kok"),
]


async def main():
    from services.vector_db import VectorStoreManager
    from services.rag_pipeline import GroundedRAGEngine

    print("[eval] initializing vector store...", flush=True)
    t0 = time.perf_counter()
    vm = VectorStoreManager()
    print(f"[eval] VectorStoreManager ready in {time.perf_counter()-t0:.2f}s", flush=True)

    print("[eval] initializing RAG engine...", flush=True)
    t0 = time.perf_counter()
    engine = GroundedRAGEngine()
    print(f"[eval] RAG engine ready in {time.perf_counter()-t0:.2f}s", flush=True)

    print(f"[eval] running {len(TEST_QUERIES)} queries...\n", flush=True)

    results = []
    for i, (q, lang) in enumerate(TEST_QUERIES, 1):
        print(f"\n{'='*70}", flush=True)
        print(f"Q{i} [{lang}] {q[:90]}{'…' if len(q) > 90 else ''}", flush=True)
        print(f"{'='*70}", flush=True)

        # Retrieval
        t0 = time.perf_counter()
        try:
            ctx = await vm.hybrid_search(q, limit=5)
            t_ret = time.perf_counter() - t0
        except Exception as e:
            print(f"  RETRIEVAL ERROR: {e}", flush=True)
            traceback.print_exc()
            results.append({"q": q, "error": f"retrieval: {e}"})
            continue

        print(f"  retrieved {len(ctx)} chunks in {t_ret*1000:.0f}ms", flush=True)
        for j, c in enumerate(ctx[:5]):
            sec = (c.get("section") or "")[:50]
            pg = c.get("page")
            sc = c.get("score", 0.0)
            print(f"    [{j+1}] p.{pg:>3} | {sc:.3f} | {sec!r}", flush=True)

        top_score = max((c.get("score", 0.0) for c in ctx), default=0.0)
        print(f"  top_score = {top_score:.3f}", flush=True)

        # Generation
        t0 = time.perf_counter()
        try:
            out = await engine.generate_answer(q, ctx, explicit_lang=lang)
            t_gen = time.perf_counter() - t0
        except Exception as e:
            print(f"  GENERATION ERROR: {e}", flush=True)
            traceback.print_exc()
            results.append({"q": q, "retrieval_ctx": ctx, "error": f"generation: {e}"})
            continue

        print(f"  generated in {t_gen*1000:.0f}ms", flush=True)
        print(f"  lang: {out.get('detected_lang','?')}", flush=True)
        print(f"  citations: {out.get('citations', [])}", flush=True)
        print(f"  answer: {out.get('answer', '')[:400]}", flush=True)

        results.append({
            "query": q,
            "lang": lang,
            "retrieved_pages": [c.get("page") for c in ctx],
            "retrieved_sections": [c.get("section", "") for c in ctx],
            "top_score": round(top_score, 3),
            "answer_chars": len(out.get("answer", "")),
            "citations": out.get("citations", []),
            "t_retrieval_s": round(t_ret, 3),
            "t_gen_s": round(t_gen, 3),
        })

    # Summary
    print(f"\n\n{'='*70}", flush=True)
    print("SUMMARY", flush=True)
    print(f"{'='*70}", flush=True)
    for i, r in enumerate(results, 1):
        if "error" in r:
            print(f"Q{i} ERROR: {r['error']}", flush=True)
            continue
        print(
            f"Q{i} [{r['lang']}]: "
            f"top_score={r['top_score']:.2f} "
            f"pages={r['retrieved_pages']} "
            f"citations={r['citations']} "
            f"answer_chars={r['answer_chars']} "
            f"t_ret={r['t_retrieval_s']}s "
            f"t_gen={r['t_gen_s']}s",
            flush=True,
        )

    # Save to disk
    with open("eval_results.json", "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    print(f"\n[eval] full results saved to eval_results.json", flush=True)


if __name__ == "__main__":
    print("[eval] starting...", flush=True)
    asyncio.run(main())
    print("[eval] done.", flush=True)