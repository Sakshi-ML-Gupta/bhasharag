# main.py
from contextlib import asynccontextmanager
import logging
import re
import time
import traceback
import uuid
import uvicorn

from fastapi import FastAPI, Request, UploadFile, File, Form, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from config import settings
from services.vector_db import VectorStoreManager
from services.rag_pipeline import GroundedRAGEngine
from services.ocr_engine import DocumentProcessor
from services.indic_translator import IndicTranslator
from services.database import MongoStore

# ---------------- Logging ----------------
for noisy in ("pymongo", "pymongo.topology", "motor", "httpcore", "httpx", "urllib3"):
    logging.getLogger(noisy).setLevel(logging.WARNING)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("intellidocs")

# ---------------- Global state & lazy getters ----------------
vector_manager: VectorStoreManager = None
rag_engine: GroundedRAGEngine = None
translator: IndicTranslator = None
mongo: MongoStore = None


def get_vector_manager() -> VectorStoreManager:
    global vector_manager
    if vector_manager is None:
        vector_manager = VectorStoreManager()
    return vector_manager


def get_rag_engine() -> GroundedRAGEngine:
    global rag_engine
    if rag_engine is None:
        rag_engine = GroundedRAGEngine()
    return rag_engine


def get_translator() -> IndicTranslator:
    global translator
    if translator is None:
        translator = IndicTranslator()
    return translator


def get_mongo() -> MongoStore:
    global mongo
    if mongo is None:
        mongo = MongoStore(settings.MONGO_URI, settings.MONGO_DB)
    return mongo


@asynccontextmanager
async def lifespan(app: FastAPI):
    global vector_manager, rag_engine, translator, mongo
    logger.info("[IntelliDocs Core] Starting up...")
    vector_manager = get_vector_manager()
    rag_engine = get_rag_engine()
    translator = get_translator()
    mongo = get_mongo()
    try:
        await mongo.ensure_indexes()
    except Exception as e:
        logger.warning(f"[IntelliDocs Core] MongoDB unavailable at startup (degraded mode): {e}")
    logger.info(f"[IntelliDocs Core] LLM target: {settings.LLM_MODEL}")
    yield
    logger.info("[IntelliDocs Core] Shutdown complete.")


app = FastAPI(title="BhashaRAG Engine Core", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def catch_exceptions_middleware(request: Request, call_next):
    try:
        return await call_next(request)
    except Exception as e:
        logger.error(f"UNHANDLED on {request.method} {request.url.path}")
        logger.error(traceback.format_exc())
        return JSONResponse(
            status_code=500,
            content={
                "error": type(e).__name__,
                "detail": str(e),
                "trace": traceback.format_exc().splitlines()[-10:],
            },
        )


# Word-boundary matcher (avoids "what" matching "somewhat")
ENUMERATIVE_RE = re.compile(
    r"\b(how|where|which|list|all|enumerate|explain|describe|name|what\s+are)\b",
    re.IGNORECASE,
)


def _is_enumerative(query: str) -> bool:
    return bool(ENUMERATIVE_RE.search(query))


# ---------------- Endpoints ----------------

ALLOWED_EXTENSIONS = (".pdf", ".png", ".jpg", ".jpeg")
ALLOWED_CONTENT_TYPES = (
    "application/pdf",
    "image/png",
    "image/jpeg",
    "application/octet-stream",
)


@app.post("/api/v1/upload", status_code=status.HTTP_202_ACCEPTED)
async def upload_document(file: UploadFile = File(...)):
    t0 = time.perf_counter()
    logger.info(f"[/upload] filename={file.filename!r} content_type={file.content_type!r}")

    fname = (file.filename or "").strip().lower()
    if not (fname.endswith(ALLOWED_EXTENSIONS) or file.content_type in ALLOWED_CONTENT_TYPES):
        raise HTTPException(400, f"Invalid file type: {file.filename!r}")

    try:
        file_bytes = await file.read()
        doc_id = str(uuid.uuid4())

        parsed = await DocumentProcessor.extract_layout_and_text(file_bytes, file.filename)
        logger.info(f"[/upload] parsed {len(parsed)} pages in {time.perf_counter()-t0:.2f}s")

        await vector_manager.index_document(doc_id, parsed)
        logger.info(f"[/upload] indexed doc {doc_id} total {time.perf_counter()-t0:.2f}s")

        db_persisted = True
        try:
            await mongo.save_upload(
                document_id=doc_id,
                filename=file.filename,
                pages_processed=len(parsed),
                size_bytes=len(file_bytes),
            )
        except Exception as db_err:
            db_persisted = False
            logger.warning(f"[/upload] MongoDB unavailable; upload indexed in Qdrant without DB record: {db_err}")

        return {
            "status": "success",
            "document_id": doc_id,
            "pages_processed": len(parsed),
            "db_persisted": db_persisted,
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.exception("[UPLOAD FAILED]")
        raise HTTPException(500, f"Upload failed: {e}")


@app.get("/api/v1/uploads")
async def list_uploads():
    try:
        return {"uploads": await mongo.list_uploads()}
    except Exception as e:
        logger.warning(f"[/uploads] MongoDB unavailable: {e}")
        raise HTTPException(status_code=503, detail="Database unavailable (degraded mode).")


@app.delete("/api/v1/documents/{document_id}")
async def delete_document(document_id: str):
    """Remove a document's vectors from the index."""
    try:
        from qdrant_client.http import models as qm
        vector_manager.client.delete(
            collection_name=vector_manager.collection_name,
            points_selector=qm.FilterSelector(filter=qm.Filter(
                must=[qm.FieldCondition(
                    key="doc_id",
                    match=qm.MatchValue(value=document_id),
                )]
            )),
        )
        if hasattr(mongo, "delete_upload"):
            try:
                await mongo.delete_upload(document_id)
            except Exception:
                pass
        # Invalidate BM25 cache
        from services.vector_db import _BM25_CACHE
        try:
            if _BM25_CACHE.exists():
                _BM25_CACHE.unlink()
        except Exception:
            pass
        vector_manager._bm25 = None
        vector_manager._bm25_ids, vector_manager._bm25_payloads = [], []
        return {"status": "deleted", "document_id": document_id}
    except Exception as e:
        raise HTTPException(500, f"Delete failed: {e}")


@app.post("/api/v1/sessions")
async def create_session():
    sid = str(uuid.uuid4())
    try:
        await mongo.create_session(sid)
    except Exception as e:
        logger.warning(f"[/sessions] MongoDB unavailable: {e}")
        raise HTTPException(status_code=503, detail="Database unavailable (degraded mode).")
    return {"session_id": sid}


@app.get("/api/v1/sessions")
async def list_sessions():
    try:
        return {"sessions": await mongo.list_sessions()}
    except Exception as e:
        logger.warning(f"[/sessions] MongoDB unavailable: {e}")
        raise HTTPException(status_code=503, detail="Database unavailable (degraded mode).")


@app.get("/api/v1/sessions/{session_id}/messages")
async def get_session_messages(session_id: str):
    try:
        return {"messages": await mongo.get_history(session_id)}
    except Exception as e:
        logger.warning(f"[/sessions/{session_id}/messages] MongoDB unavailable: {e}")
        raise HTTPException(status_code=503, detail="Database unavailable (degraded mode).")


@app.delete("/api/v1/sessions/{session_id}/messages")
async def clear_session_messages(session_id: str):
    deleted = await mongo.clear_history(session_id)
    return {"status": "cleared", "deleted_count": deleted}


@app.delete("/api/v1/sessions/{session_id}")
async def delete_session(session_id: str):
    await mongo.delete_session(session_id)
    return {"status": "deleted"}



@app.post("/api/v1/chat")
async def process_grounded_query(
    query: str = Form(...),
    lang: str = Form("auto"),
    session_id: str = Form(None),
    document_id: str = Form(None),
):
    t0 = time.perf_counter()
    request_id = str(uuid.uuid4())[:8]

    query = (query or "").strip()
    if not query:
        raise HTTPException(status_code=400, detail="Query cannot be empty.")
    if len(query) > 4000:
        raise HTTPException(status_code=400, detail="Query exceeds maximum length of 4000 characters.")

    trans = get_translator()
    vm = get_vector_manager()
    engine = get_rag_engine()
    db = get_mongo()

    # 1. Create a session if the frontend did not provide one (degrade gracefully if Mongo is offline).
    if not session_id:
        session_id = str(uuid.uuid4())
        try:
            await db.create_session(session_id)
        except Exception as e:
            logger.warning("[%s] Could not persist new session: %s", request_id, e)

    # 2. Detect actual input language independently from requested response language.
    t_lid0 = time.perf_counter()
    try:
        lid_info = trans.detect_language_detailed(query)
        input_language = lid_info["language"]
        input_script = lid_info["script"]
    except Exception:
        logger.exception("[%s] Language detection failed.", request_id)
        lid_info = {"language": "en", "script": "Latin", "confidence": 0.0, "ambiguous": True}
        input_language = "en"
        input_script = "Latin"
    t_lid = round(time.perf_counter() - t_lid0, 4)

    from services.language_config import resolve_language_alias
    raw_req = (lang or "auto").strip().lower()
    if raw_req in ("", "auto"):
        requested_response_language = input_language
        response_script = input_script
    else:
        requested_response_language = resolve_language_alias(raw_req) or raw_req
        # If user explicitly requested a language, use Native script unless they wrote Romanized in that same language
        response_script = input_script if (requested_response_language == input_language and input_script == "Latin" and requested_response_language != "en") else ("Latin" if requested_response_language == "en" else "Native")

    logger.info(
        "[%s] [CHAT] input_lang=%s(%s, conf=%.2f) requested_lang=%s(%s) doc=%s qlen=%d",
        request_id,
        input_language,
        input_script,
        lid_info.get("confidence", 0.0),
        requested_response_language,
        response_script,
        document_id,
        len(query),
    )

    # 3. Save the original user query. Never replace it with a translation.
    try:
        await db.save_message(session_id, "user", query)
    except Exception as e:
        logger.warning("[%s] Could not save user message: %s", request_id, e)

    # 4. Retrieve relevant chunks with adaptive token limit.
    search_limit = (
        settings.SEARCH_LIMIT_ENUMERATIVE
        if _is_enumerative(query)
        else settings.SEARCH_LIMIT_BASE
    )

    t_ret0 = time.perf_counter()
    try:
        retrieved = await vm.hybrid_search(
            query=query,
            limit=search_limit,
            doc_id=document_id,
        )
    except Exception as e:
        logger.exception("[%s] Retrieval failed.", request_id)
        raise HTTPException(
            status_code=500,
            detail=f"Document retrieval failed: {str(e)}",
        )
    t_ret = round(time.perf_counter() - t_ret0, 4)

    # 5. Format sources for frontend evidence inspection
    retrieved_sources = [
        {
            "page": item.get("page", item.get("page_number", "Unknown")),
            "section": item.get("section") or "Not specified",
            "text": (item.get("text") or item.get("text_content") or "").strip()[:800],
            "score": round(float(item.get("score", 0.0)), 4) if item.get("score") is not None else None,
        }
        for item in retrieved
    ]

    # 6. Generate grounded, validated answer via RAG engine
    try:
        rag_result = await engine.generate_answer(
            query=query,
            contexts=retrieved,
            explicit_lang=requested_response_language,
            script=response_script,
            doc_id=document_id,
            lid_detector=trans,
        )
    except Exception as e:
        logger.exception("[%s] Answer generation failed.", request_id)
        raise HTTPException(
            status_code=502,
            detail=f"Answer generation failed: {str(e)}",
        )

    final_answer = rag_result["answer"]
    citations = rag_result["citations"]
    actual_output_language = rag_result.get("actual_output_language", requested_response_language)
    translation_status = rag_result.get("translation_status", "native_llm")
    language_validation_status = rag_result.get("language_validation_status", "passed")

    if actual_output_language != requested_response_language:
        logger.warning(
            "[%s] [LANG-MISMATCH] requested=%s actual=%s validation=%s",
            request_id,
            requested_response_language,
            actual_output_language,
            language_validation_status,
        )

    # 7. Save the generated answer in the existing session.
    try:
        await db.save_message(session_id, "assistant", final_answer)
    except Exception as e:
        logger.warning("[%s] Could not save assistant message: %s", request_id, e)

    total_s = round(time.perf_counter() - t0, 4)
    logger.info(
        "[%s] [CHAT] completed in %.2fs; retrieved=%d; req=%s actual=%s val=%s",
        request_id,
        total_s,
        len(retrieved),
        requested_response_language,
        actual_output_language,
        language_validation_status,
    )

    return {
        "request_id": request_id,
        "answer": final_answer,
        "citations": citations,
        "retrieved_sources": retrieved_sources,
        "session_id": session_id,
        "detected_language": requested_response_language,
        "input_language": input_language,
        "requested_response_language": requested_response_language,
        "actual_output_language": actual_output_language,
        "translation_status": translation_status,
        "language_validation_status": language_validation_status,
        "is_truncated": rag_result.get("is_truncated", False),
        "inspected_sections": rag_result.get("inspected_sections", []),
        "token_usage": rag_result.get("token_usage", {}),
        "timings": {
            "total_s": total_s,
            "lid_s": t_lid,
            "retrieval_s": t_ret,
            **rag_result.get("timings", {}),
        },
    }


@app.get("/health")
async def health_check():
    vm = get_vector_manager()
    db = get_mongo()
    qdrant_ok = False
    qdrant_points = 0
    try:
        qdrant_points = vm.client.count(collection_name=vm.collection_name).count
        qdrant_ok = True
    except Exception:
        pass
    mongo_ok = await db.ping()
    return {
        "status": "healthy" if qdrant_ok else "degraded",
        "dependencies": {
            "qdrant": {"ok": qdrant_ok, "points": qdrant_points},
            "mongodb": {"ok": mongo_ok},
            "llm_configured": bool(settings.GROQ_API_KEY),
        },
    }
# ---------------- Debug ----------------

@app.get("/api/v1/debug/index-stats")
async def index_stats():
    vm = get_vector_manager()
    try:
        info = vm.client.get_collection(
            collection_name=vm.collection_name
        )
        return {
            "collection": vm.collection_name,
            "points_count": info.points_count,
            "config": str(info.config.params.vectors),
        }
    except Exception as e:
        return {"error": str(e), "collection": vm.collection_name}


@app.get("/api/v1/debug/search")
async def debug_search(q: str, limit: int = 5):
    vm = get_vector_manager()
    try:
        results = await vm.hybrid_search(q, limit=limit)
        return {
            "query": q,
            "count": len(results),
            "results": [
                {"page": r["page"], "score": r["score"],
                 "section": r.get("section", ""),
                 "text": r["text"][:500]}
                for r in results
            ],
        }
    except Exception as e:
        return {"error": str(e)}


@app.get("/api/v1/debug/list-sections")
async def list_sections():
    vm = get_vector_manager()
    try:
        sections = set()
        offset = None
        while True:
            pts, offset = vm.client.scroll(
                collection_name=vm.collection_name,
                limit=100, offset=offset,
                with_payload=True, with_vectors=False,
            )
            for p in pts:
                s = p.payload.get("section", "")
                if s:
                    sections.add(s)
            if offset is None:
                break
        return {"sections": sorted(sections), "count": len(sections)}
    except Exception as e:
        return {"error": str(e)}


@app.post("/api/v1/debug/reindex")
async def debug_reindex(file: UploadFile = File(...)):
    """Reindex from an uploaded PDF (no hardcoded paths)."""
    vm = get_vector_manager()
    try:
        vm.client.delete_collection(
            collection_name=vm.collection_name
        )
    except Exception as e:
        logger.warning(f"[reindex] delete_collection: {e}")

    vm._ensure_collection()
    vm._bm25 = None
    vm._bm25_ids, vm._bm25_payloads = [], []
    vm._chunk_by_index = {}
    vm._anchor_index = {}

    from services.vector_db import _BM25_CACHE
    try:
        if _BM25_CACHE.exists():
            _BM25_CACHE.unlink()
    except Exception:
        pass

    file_bytes = await file.read()
    parsed = await DocumentProcessor.extract_layout_and_text(file_bytes, file.filename)
    await vm.index_document("debug-reindex", parsed)
    return {"status": "ok", "pages": len(parsed)}


if __name__ == "__main__":
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=False)