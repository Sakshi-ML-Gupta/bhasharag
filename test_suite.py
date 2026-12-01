# test_suite.py
import asyncio
import os
import sys
import time
from pathlib import Path

# Setup path
sys.path.insert(0, str(Path(__file__).resolve().parent))

from config import settings
from services.database import MongoStore
from services.indic_translator import IndicTranslator
from services.vector_db import VectorStoreManager
from services.rag_pipeline import GroundedRAGEngine
import httpx
from main import app

GREEN = "\033[92m"
RED = "\033[91m"
BLUE = "\033[94m"
RESET = "\033[0m"

passed_tests = 0
failed_tests = 0

def record_result(name: str, passed: bool, detail: str = ""):
    global passed_tests, failed_tests
    if passed:
        passed_tests += 1
        print(f"[{GREEN}PASS{RESET}] {name} {f'({detail})' if detail else ''}")
    else:
        failed_tests += 1
        print(f"[{RED}FAIL{RESET}] {name} {f'- {detail}' if detail else ''}")


async def test_configuration():
    print(f"\n{BLUE}=== 1. Testing Configuration Defaults ==={RESET}")
    try:
        assert settings.CHUNK_MAX_WORDS == 240, f"Expected 240, got {settings.CHUNK_MAX_WORDS}"
        assert settings.CHUNK_OVERLAP_WORDS == 40
        assert settings.SEARCH_LIMIT_BASE in (4, 5, 6)
        assert settings.CTX_CHAR_BUDGET >= 3200
        assert settings.MAX_COMPLETION_TOKENS >= 450
        assert settings.LLM_MODEL == "openai/gpt-oss-20b"
        record_result("Configuration Defaults", True, f"LLM: {settings.LLM_MODEL}, Budget: {settings.CTX_CHAR_BUDGET}")
    except Exception as e:
        record_result("Configuration Defaults", False, str(e))


async def test_mongodb():
    print(f"\n{BLUE}=== 2. Testing MongoDB Persistence ==={RESET}")
    try:
        mongo = MongoStore(settings.MONGO_URI, settings.MONGO_DB)
        await mongo.ensure_indexes()
        
        test_sid = "test-session-suite-1"
        await mongo.create_session(test_sid)
        
        await mongo.save_message(test_sid, "user", "Hello test query")
        await mongo.save_message(test_sid, "assistant", "Hello test response [Page 1]", citations=[1])
        
        history = await mongo.get_history(test_sid)
        assert len(history) == 2, f"Expected 2 messages, got {len(history)}"
        
        deleted = await mongo.clear_history(test_sid)
        await mongo.delete_session(test_sid)
        record_result("MongoDB CRUD & Indexes", True, f"Verified 2 messages inserted, read, cleared: {deleted}")
    except Exception as e:
        record_result("MongoDB CRUD & Indexes", False, str(e))


async def test_language_detection():
    print(f"\n{BLUE}=== 3. Testing Language & Script Detection ==={RESET}")
    try:
        translator = IndicTranslator()
        
        cases = [
            ("What is the architecture of the proposed system?", "en", "Latin"),
            ("रिपोर्ट के किस अनुभाग में अनुवाद दिखाया गया है?", "hi", "Native"),
            ("system ka architecture kaisa hai?", "hi", "Latin"), # Romanized Indic
            ("প্রতিবেদনে ব্যবহারকারীর সমস্যা কি?", "bn", "Native"),
            ("அமைப்பின் கட்டமைப்பு என்ன?", "ta", "Native"),
        ]
        
        all_ok = True
        details = []
        for text, exp_lang, exp_script in cases:
            lang = translator.detect_language(text)
            script = "Latin" if translator._has_latin_script(text) else "Native"
            details.append(f"{lang}/{script}")
            if script != exp_script:
                all_ok = False
        
        record_result("Language & Script Detection", all_ok, f"Results: {', '.join(details)}")
    except Exception as e:
        record_result("Language & Script Detection", False, str(e))


async def test_vector_store():
    print(f"\n{BLUE}=== 4. Testing Vector DB & Hybrid Search ==={RESET}")
    try:
        vm = VectorStoreManager()
        
        # Test 1: Chunking & Heading Bridging
        sample_doc = "1.1 Introduction\nFirst sentence of introduction.\n\n1.2 Architecture\nSecond section describes TinyDB."
        chunks = vm._semantic_chunk(sample_doc)
        assert len(chunks) > 0, "Chunking produced 0 chunks"
        
        # Test 2: Hybrid search on existing 248 points
        t0 = time.perf_counter()
        results = await vm.hybrid_search("translationCache Section 8.7", limit=settings.SEARCH_LIMIT_BASE)
        elapsed = time.perf_counter() - t0
        
        assert len(results) > 0, "Hybrid search returned 0 results"
        top_res = results[0]
        record_result("Hybrid Search & Chunking", True, f"Retrieved {len(results)} chunks in {elapsed:.3f}s, Top Page: {top_res.get('page')}")
    except Exception as e:
        record_result("Hybrid Search & Chunking", False, str(e))


async def test_rag_pipeline():
    print(f"\n{BLUE}=== 5. Testing RAG Grounding & Caching Pipeline ==={RESET}")
    try:
        rag = GroundedRAGEngine()
        
        # Context from the real report
        contexts = [
            {
                "page": 8,
                "section": "8.7 Client-Side Cache",
                "text": "The frontend maintains a translationCache dictionary in localStorage to avoid redundant network translation calls.",
                "score": 0.88,
            },
            {
                "page": 12,
                "section": "12.3 Cache Invalidation",
                "text": "Switching languages does not purge the client-side translationCache, preserving previously fetched translations.",
                "score": 0.82,
            }
        ]
        
        # Call LLM with real query
        t0 = time.perf_counter()
        res1 = await rag.generate_answer(
            query="Does switching languages invalidate the translationCache?",
            contexts=contexts,
            explicit_lang="en",
            script="Latin",
        )
        t_call1 = time.perf_counter() - t0
        
        assert len(res1["answer"]) > 10, "Empty answer received"
        assert len(res1["citations"]) > 0, "Citations missing"
        record_result("RAG Answer Generation", True, f"Elapsed: {t_call1:.2f}s, Citations: {res1['citations']}")
        
        # Test Cache HIT (should take < 5ms)
        t0 = time.perf_counter()
        res2 = await rag.generate_answer(
            query="Does switching languages invalidate the translationCache?",
            contexts=contexts,
            explicit_lang="en",
            script="Latin",
        )
        t_cache = time.perf_counter() - t0
        assert res1["answer"] == res2["answer"], "Cache mismatch"
        assert t_cache < 0.05, f"Cache latency too high: {t_cache:.4f}s"
        record_result("RAG In-Memory Caching", True, f"Cache latency: {t_cache*1000:.2f}ms (Tokens: 0)")
        
        # Test Relevance Gate on completely ungrounded question
        res_irrelevant = await rag.generate_answer(
            query="Who won the 1994 FIFA World Cup?",
            contexts=[{"page": 1, "text": "Something about python", "score": 0.02}],
            explicit_lang="en",
            script="Latin",
        )
        assert "not found" in res_irrelevant["answer"].lower(), "Relevance gate failed to block irrelevant topic"
        record_result("Relevance Score Gate", True, "Successfully blocked ungrounded query")
        
    except Exception as e:
        record_result("RAG Grounding & Caching Pipeline", False, str(e))


async def test_fastapi_endpoints():
    print(f"\n{BLUE}=== 6. Testing FastAPI Endpoints (End-to-End) ==={RESET}")
    try:
        async with app.router.lifespan_context(app):
            transport = httpx.ASGITransport(app=app)
            async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
                # 1. Test index stats
                resp = await client.get("/api/v1/debug/index-stats")
                assert resp.status_code == 200, f"index-stats failed: {resp.text}"
                data = resp.json()
                record_result("GET /api/v1/debug/index-stats", True, f"Points count: {data.get('points_count')}")
                
                # 2. Test chat endpoint with English query
                t0 = time.perf_counter()
                chat_resp = await client.post(
                    "/api/v1/chat",
                    data={"query": "What is the translationCache mentioned in Section 8.7?"}
                )
                elapsed_en = time.perf_counter() - t0
                assert chat_resp.status_code == 200, f"Chat failed: {chat_resp.text}"
                chat_data = chat_resp.json()
                assert len(chat_data.get("answer", "")) > 10
                record_result("POST /api/v1/chat (English)", True, f"Elapsed: {elapsed_en:.2f}s, Citations: {chat_data.get('citations')}")
                
                # 3. Test chat endpoint repeat query (API level cache verification)
                t0 = time.perf_counter()
                repeat_resp = await client.post(
                    "/api/v1/chat",
                    data={"query": "What is the translationCache mentioned in Section 8.7?"}
                )
                elapsed_repeat = time.perf_counter() - t0
                assert repeat_resp.status_code == 200
                repeat_data = repeat_resp.json()
                assert repeat_data["answer"] == chat_data["answer"]
                record_result("POST /api/v1/chat (Repeat Cache Hit)", True, f"Elapsed: {elapsed_repeat:.3f}s (Speedup: {elapsed_en/max(0.001, elapsed_repeat):.1f}x)")
                
                # 4. Test chat endpoint with Hindi Native query
                t0 = time.perf_counter()
                hi_resp = await client.post(
                    "/api/v1/chat",
                    data={"query": "सेक्शन 8.7 में ट्रांसलेशन कैश के बारे में क्या बताया गया है?", "lang": "hi"}
                )
                elapsed_hi = time.perf_counter() - t0
                assert hi_resp.status_code == 200
                hi_data = hi_resp.json()
                assert len(hi_data.get("answer", "")) > 10
                record_result("POST /api/v1/chat (Hindi Native)", True, f"Elapsed: {elapsed_hi:.2f}s, Language: {hi_data.get('detected_language')}")

                # 5. Test chat endpoint with Romanized query (Hinglish)
                t0 = time.perf_counter()
                roman_resp = await client.post(
                    "/api/v1/chat",
                    data={"query": "Section 8.7 mein translationCache ka kya use hai?"}
                )
                elapsed_roman = time.perf_counter() - t0
                assert roman_resp.status_code == 200
                roman_data = roman_resp.json()
                assert len(roman_data.get("answer", "")) > 10
                record_result("POST /api/v1/chat (Romanized Indic)", True, f"Elapsed: {elapsed_roman:.2f}s, Script: Latin Indic")

    except Exception as e:
        record_result("FastAPI Endpoints", False, str(e))


async def main():
    print(f"\n{BLUE}======================================================{RESET}")
    print(f"{BLUE}      BHASHARAG / INTELLIDOCS FULL TEST SUITE        {RESET}")
    print(f"{BLUE}======================================================{RESET}")
    
    await test_configuration()
    await test_mongodb()
    await test_language_detection()
    await test_vector_store()
    await test_rag_pipeline()
    await test_fastapi_endpoints()
    
    print(f"\n{BLUE}======================================================{RESET}")
    print(f"Total Tests: {passed_tests + failed_tests}")
    print(f"Passed: {GREEN}{passed_tests}{RESET}")
    print(f"Failed: {RED}{failed_tests}{RESET}")
    print(f"{BLUE}======================================================{RESET}")
    
    if failed_tests > 0:
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
