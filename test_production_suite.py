import asyncio
import sys
import time
from pathlib import Path
from unittest.mock import patch

import httpx

sys.path.insert(0, str(Path(__file__).resolve().parent))

from config import settings
from main import app
from services.indic_translator import IndicTranslator
from services.language_config import LANGUAGE_REGISTRY, resolve_language_alias
from services.rag_pipeline import GroundedRAGEngine
from services.vector_db import VectorStoreManager

passed = 0
failed = 0


def check(name: str, cond: bool, detail: str = ""):
    global passed, failed
    if cond:
        passed += 1
        print(f"[PASS] {name}" + (f" ({detail})" if detail else ""))
    else:
        failed += 1
        print(f"[FAIL] {name}" + (f" - {detail}" if detail else ""))


async def run_tests():
    # 1. Registry & Aliases
    print("\n=== 1. Centralized Language Registry ===")
    check("Registry covers >= 23 languages (en + 22 Indic)", len(LANGUAGE_REGISTRY) >= 23, f"count={len(LANGUAGE_REGISTRY)}")
    check("Alias kok -> gom", resolve_language_alias("kok") == "gom")
    check("Alias Hindi -> hi", resolve_language_alias("Hindi") == "hi")

    # 2. Language Detection (20 languages + Romanized + Code-Mixed + Technical)
    print("\n=== 2. Language Detection Suite ===")
    trans = IndicTranslator()
    lid_cases = [
        ("en", "What is the PBKDF2-SHA256 algorithm in Section 10.3?"),
        ("hi", "रिपोर्ट के किस अनुभाग में अनुवाद दिखाया गया है?"),
        ("mr", "अहवालात ग्रामीण महाराष्ट्र मधील वापरकर्त्याचा उल्लेख कोणत्या विभागात आहे?"),
        ("bn", "প্রতিবেদনে পশ্চিমবঙ্গের গ্রামীণ ব্যবহারকারীকে কোন বিভাগে উল্লেখ করা হয়েছে?"),
        ("gu", "રિપોર્ટની કઈ કલમમાં ગુજરાતી ભાષાનો ઉલ્લેખ છે?"),
        ("ta", "அறிக்கையின் எந்தப் பகுதியில் தமிழ்நாடு பற்றி குறிப்பிடப்பட்டுள்ளது?"),
        ("te", "నివేదికలో తెలుగు భాష ఎక్కడ ప్రస్తావించబడింది?"),
        ("kn", "ವರದಿಯ ಭಾಷಾ ಡ್ರಾಪ್‌ಡೌನ್‌ನಲ್ಲಿ ಕನ್ನಡವಿದೆ."),
        ("ml", "വിഭാഗം 6.7 പ്രകാരം ലൈക്കുകൾ TinyDB-യിൽ സൂക്ഷിക്കുന്നില്ല."),
        ("pa", "ਰਿਪੋਰਟ ਦੇ ਕਿਸ ਹਿੱਸੇ ਵਿੱਚ ਪੰਜਾਬੀ ਭਾਸ਼ਾ ਦਾ ਜ਼ਿਕਰ ਹੈ?"),
        ("ur", "رپورٹ کے کس حصے میں اردو زبان کا ذکر ہے؟"),
        ("as", "প্ৰতিবেদনত ড্ৰপডাউন তালিকাত অসমীয়া ভাষা আছে নেকি?"),
        ("or", "ରିପୋର୍ଟରେ ଓଡ଼ିଆ ଭାષା କେଉଁ ଅଂଶରେ ଉଲ୍ଲେଖ ଅଛି?"),
        ("sa", "रिपोर्टे संस्कृतभाषायाः उल्लेखः कस्मिन् भागे अस्ति?"),
        ("ne", "प्रतिवेदनमा नेपाली भाषा कुन खण्डमा उल्लेख गरिएको छ?"),
        ("brx", "रिपोर्टआव बड़ो भाषानि उल्लेख बबे बागाय दं?"),
        ("doi", "रिपोर्ट च डोगरी भाशा दा जिक्र कुस हिस्से च ऐ?"),
        ("gom", "रिपोर्टांत कोंकणी भाशेचो उल्लेख खंय आसा?"),
        ("ks", "رپورٹس منز کٲشُر زبانہ ہُنٛد ذکر کُس حصہ منز چھُ؟"),
        ("mai", "रिपोर्टमे मैथिली भाषाक उल्लेख कोन भागमे अछि?"),
    ]
    for exp, txt in lid_cases:
        det = trans.detect_language_detailed(txt)
        check(f"LID native [{exp}]", det["language"] == exp, f"got={det['language']} conf={det['confidence']} via={det['method']}")

    # Edge cases: Romanized, code-mixed, technical English, short ambiguous
    det_r_hi = trans.detect_language_detailed("system ka architecture kaisa hai aur TinyDB kaise kaam karta hai?")
    check("LID Romanized/Mixed Hindi", det_r_hi["language"] == "hi" and det_r_hi["script"] == "Latin", str(det_r_hi))

    det_r_mr = trans.detect_language_detailed("TinyDB madhe _id field kasa tayar hota ani localStorage madhe kay ahe?")
    check("LID Romanized/Mixed Marathi", det_r_mr["language"] == "mr" and det_r_mr["script"] == "Latin", str(det_r_mr))

    det_tech_en = trans.detect_language_detailed("How does `translationCache` in `localStorage` handle `ig_user` and `PBKDF2-SHA256`?")
    check("LID Technical English not misclassified as Indic", det_tech_en["language"] == "en", str(det_tech_en))

    det_short = trans.detect_language_detailed("ok")
    check("LID Short ambiguous input flagged", det_short["language"] == "en" and det_short["ambiguous"] is True, str(det_short))

    # 3. Translation Safety, Caching, Protection & Failure Status
    print("\n=== 3. Translation Safety & Caching ===")
    res_unsup = trans.translate_with_status("Hello", src_lang="en", tgt_lang="xx_invalid")
    check("Unsupported language pair returns explicit error", res_unsup["status"] == "unsupported_pair" and res_unsup["translated_text"] is None, str(res_unsup))

    res_same = trans.translate_with_status("Hello", src_lang="en", tgt_lang="en")
    check("Same language skipped cleanly", res_same["status"] == "skipped_same_lang", str(res_same))

    res_empty = trans.translate_with_status("   ", src_lang="en", tgt_lang="hi")
    check("Empty text skipped cleanly", res_empty["status"] == "skipped_empty", str(res_empty))

    protected, ph = trans._protect_citations("Check `secrets.token_hex(12)` in §10.3 [Page 27].", protect_code=True)
    restored = trans._restore_citations(protected, ph)
    check("Code, section ref, and citation protection round-trip", restored == "Check `secrets.token_hex(12)` in §10.3 [Page 27].", protected)

    with patch.object(trans, "_translate_batch", side_effect=RuntimeError("Model offline")):
        res_fail = trans.translate_with_status("Hello world", src_lang="en", tgt_lang="hi")
        check("Translation failure observable (never fakes ok)", res_fail["status"] == "failed" and res_fail["translated_text"] is None, str(res_fail))

    with patch.object(trans, "_translate_batch", return_value=["नमस्ते दुनिया"]) as mock_batch:
        r1 = trans.translate_with_status("Hello cache world", src_lang="en", tgt_lang="hi")
        r2 = trans.translate_with_status("Hello cache world", src_lang="en", tgt_lang="hi")
        check("Translation cache miss then hit", r1["cached"] is False and r2["cached"] is True and mock_batch.call_count == 1)

    # 4. Response Language Validation & Citation Grounding
    print("\n=== 4. Response Validation & Citation Grounding ===")
    rag = GroundedRAGEngine()
    v_ml_wrong = rag._validate_response_language("The likes are stored in memory.", target_lang="ml", target_script="Native", lid_detector=trans)
    check("Validator catches English output for Malayalam", v_ml_wrong["valid"] is False, str(v_ml_wrong))

    v_loop = rag._clean_repetition_loops("ہٙنٛ" * 30)
    v_loop_chk = rag._validate_response_language(v_loop, target_lang="ks", target_script="Native", raw_len=120)
    check("Validator catches repetition loop collapse", v_loop_chk["valid"] is False, str(v_loop_chk))

    v_brx_sub = rag._validate_response_language("यह जानकारी रिपोर्ट के पृष्ठ 3 पर दी गई है और इसमें कोई समस्या नहीं है।", target_lang="brx", target_script="Native", lid_detector=trans)
    check("Validator catches Hindi substitution for Bodo", v_brx_sub["valid"] is False, str(v_brx_sub))

    # Refusal never gets citations
    ref_out = await rag.generate_answer("Unrelated quantum physics question?", [{"page": 1, "text": "TinyDB is a database.", "score": 0.01}], explicit_lang="hi")
    check("Low relevance abstention has empty citations", ref_out["citations"] == [], str(ref_out))

    # 5. FastAPI Endpoints, Input Validation, Health & Concurrent Requests
    print("\n=== 5. FastAPI Reliability & Concurrency ===")
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        h = await client.get("/health")
        check("GET /health reports Qdrant ok", h.status_code == 200 and h.json()["dependencies"]["qdrant"]["ok"] is True, str(h.json()))

        bad_empty = await client.post("/api/v1/chat", data={"query": "   "})
        check("POST /api/v1/chat rejects empty query (400)", bad_empty.status_code == 400)

        bad_long = await client.post("/api/v1/chat", data={"query": "a" * 4001})
        check("POST /api/v1/chat rejects oversized query (400)", bad_long.status_code == 400)

        # Concurrent requests (2 parallel grounded queries)
        doc_id = "52ffba45-6450-4268-addb-bda4fb4a6a75"
        q_a = client.post("/api/v1/chat", data={"query": "What is the exact expiry rule in Section 6.5?", "lang": "en", "document_id": doc_id})
        q_b = client.post("/api/v1/chat", data={"query": "अहवालात ग्रामीण महाराष्ट्र मधील वापरकर्त्याचा उल्लेख कोणत्या विभागात आहे?", "lang": "auto", "document_id": doc_id})
        res_a, res_b = await asyncio.gather(q_a, q_b)
        ja, jb = res_a.json(), res_b.json()
        check("Concurrent chat req A ok + telemetry", res_a.status_code == 200 and 12 in ja.get("citations", []) and "token_usage" in ja, str(ja.get("citations")))
        check("Concurrent chat req B ok + input/output lang", res_b.status_code == 200 and jb.get("input_language") == "mr" and 1 in jb.get("citations", []), str(jb.get("input_language")))

    print(f"\nSUMMARY: passed={passed}, failed={failed}, total={passed + failed}")
    if failed > 0:
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(run_tests())
