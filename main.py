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

# ---------------- Global state ----------------
vector_manager: VectorStoreManager = None
rag_engine: GroundedRAGEngine = None
translator: IndicTranslator = None
mongo: MongoStore = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    global vector_manager, rag_engine, translator, mongo
    logger.info("[IntelliDocs Core] Starting up...")
    vector_manager = VectorStoreManager()
    rag_engine = GroundedRAGEngine()
    translator = IndicTranslator()
    mongo = MongoStore(settings.MONGO_URI, settings.MONGO_DB)
    await mongo.ensure_indexes()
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

        await mongo.save_upload(
            document_id=doc_id,
            filename=file.filename,
            pages_processed=len(parsed),
            size_bytes=len(file_bytes),
        )
        return {"status": "success", "document_id": doc_id, "pages_processed": len(parsed)}
    except HTTPException:
        raise
    except Exception as e:
        logger.exception("[UPLOAD FAILED]")
        raise HTTPException(500, f"Upload failed: {e}")


@app.get("/api/v1/uploads")
async def list_uploads():
    return {"uploads": await mongo.list_uploads()}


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
    await mongo.create_session(sid)
    return {"session_id": sid}


@app.get("/api/v1/sessions")
async def list_sessions():
    return {"sessions": await mongo.list_sessions()}


@app.get("/api/v1/sessions/{session_id}/messages")
async def get_session_messages(session_id: str):
    return {"messages": await mongo.get_history(session_id)}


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

    query = (query or "").strip()
    if not query:
        raise HTTPException(status_code=400, detail="Query cannot be empty.")

    # 1. Create a session if the frontend did not provide one.
    if not session_id:
        session_id = str(uuid.uuid4())
        await mongo.create_session(session_id)

    # 2. Detect the user's language automatically unless explicitly supplied.
    requested_lang = (lang or "auto").strip().lower()

    if requested_lang in ("", "auto"):
        try:
            query_lang = translator.detect_language(query)
        except Exception:
            logger.exception("[CHAT] Language detection failed.")
            query_lang = "en"
    else:
        query_lang = requested_lang

    if not query_lang:
        query_lang = "en"
        # Detect the writing script independently from the language.
    query_script = (
        "Latin"
        if translator._has_latin_script(query)
        else "Native"
    )

    logger.info(
        "[CHAT] detected_language=%s detected_script=%s",
        query_lang,
        query_script,
    )

    logger.info(
        "[CHAT] detected_language=%s document_id=%s session_id=%s",
        query_lang,
        document_id,
        session_id,
    )

    # 3. Save the original user query. Never replace it with a translation.
    try:
        await mongo.save_message(session_id, "user", query)
    except Exception:
        logger.exception("[CHAT] Could not save user message.")

    # 4. Retrieve relevant chunks only.
    # The original query is retained for multilingual dense retrieval.
    # document_id restricts retrieval to the selected uploaded document.
    try:
        retrieved = await vector_manager.hybrid_search(
            query=query,
            limit=6,
            doc_id=document_id,
        )
    except Exception as e:
        logger.exception("[CHAT] Retrieval failed.")
        raise HTTPException(
            status_code=500,
            detail=f"Document retrieval failed: {str(e)}",
        )

    if not retrieved:
        answer = (
            "I could not find relevant information for this question "
            "in the selected uploaded document."
        )

        try:
            await mongo.save_message(session_id, "assistant", answer)
        except Exception:
            logger.exception("[CHAT] Could not save assistant message.")

        return {
            "answer": answer,
            "citations": [],
            "retrieved_sources": [],
            "session_id": session_id,
            "detected_language": query_lang,
        }

    # 5. Build context from retrieved chunks, preserving page and section data.

    context_parts = []
    citations = []
    retrieved_sources = []
    seen_citations = set()

    for item in retrieved:
        content = (
            item.get("text")
            or item.get("text_content")
            or item.get("content")
            or ""
        ).strip()
        # Combine retrieved chunks into the document context.

        if not content:
            continue

        page = item.get("page", item.get("page_number", "Unknown"))
        section = item.get("section") or "Not specified"

    # Preserve the actual retrieved chunk for frontend evidence cards.
        raw_score = item.get(
            "score",
            item.get("retrieval_score", item.get("similarity"))
        )

        try:
            source_score = float(raw_score) if raw_score is not None else None
        except (TypeError, ValueError):
            source_score = None

        retrieved_sources.append({
            "page": page,
            "section": section,
            "text": content,
            "score": source_score,
        })

        context_parts.append(
            f"[Page: {page}]\n"
            f"[Section: {section}]\n"
            f"{content[:3500]}"
        )

        citation_key = (page, section)

        if citation_key not in seen_citations:
            citations.append({
                "page": page,
                "section": section,
            })
            seen_citations.add(citation_key)
            # Combine retrieved chunks into one context string.
    context = "\n\n".join(context_parts)
    

    # 6. Generate an answer in the detected query language.
    # Do not pass the literal value 'auto' to the LLM.
    language_names = {
        "en": "English",
        "as": "Assamese",
        "bn": "Bengali",
        "brx": "Bodo",
        "doi": "Dogri",
        "gom": "Konkani",
        "gu": "Gujarati",
        "hi": "Hindi",
        "kn": "Kannada",
        "ks": "Kashmiri",
        "mai": "Maithili",
        "ml": "Malayalam",
        "mr": "Marathi",
        "mni": "Manipuri",
        "ne": "Nepali",
        "or": "Odia",
        "pa": "Punjabi",
        "sa": "Sanskrit",
        "sat": "Santali",
        "sd": "Sindhi",
        "ta": "Tamil",
        "te": "Telugu",
        "ur": "Urdu",
    }

    
    answer_language = language_names.get(query_lang, query_lang)

    if query_lang == "en":
        script_instruction = (
            "Write in standard English using Latin script."
        )
    elif query_script == "Latin":
        script_instruction = (
            f"Write in {answer_language} using Latin/Roman script. "
            f"The user wrote in Romanized {answer_language}, so your "
            f"answer MUST also be Romanized {answer_language}. "
            "Do not write the answer in the native script. "
            "Do not translate the answer into English. "
            "Use natural, readable Romanized spelling."
        )
    else:
        if query_lang == "sat":
            script_instruction = (
                "Write the entire answer in Santali using Ol Chiki script. "
            "Use only valid Ol Chiki characters for Santali text. "
            "Do not use Devanagari, Latin, Lao, Thai, or other scripts. "
            "Write meaningful, natural Santali sentences. "
            "Never repeat words or characters to fill the response."
            )

        elif query_lang == "mni":
            script_instruction = (
            "Write the entire answer in Manipuri (Meitei language) "
            "using Meitei Mayek script. "
            "Use only valid Meitei Mayek characters for Manipuri text. "
            "Do not use Bengali, Devanagari, Latin, Lao, Thai, "
            "or other scripts. "
            "Write meaningful, natural Manipuri sentences. "
            "Never repeat words or characters to fill the response."
            )

        else:
            script_instruction = (
            f"Write in {answer_language} using its appropriate "
            "native writing script. Do not switch to English "
            "or Romanized spelling."
            )

    system_prompt = (
        "You are a document-grounded multilingual question-answering assistant.\n"
        "Answer the user's question using ONLY the supplied document context.\n"
        "Do not use outside knowledge or invent facts.\n"
        "If the answer is not supported by the context, clearly state that "
        "the information was not found in the uploaded document.\n"
        "For comparison questions, compare all relevant supplied sections.\n"
        "Preserve technical terms, names, numbers, and factual meaning.\n"
        "Mention the source page number for every important factual claim.\n"
        "Do not invent page numbers.\n"
        f"Answer language: {answer_language}.\n"
        f"Writing script: {query_script}.\n"
        f"{script_instruction}\n"
                "QUALITY REQUIREMENTS:\n"
        "Write a concise, complete, meaningful answer.\n"
        "Do not repeat words, phrases, sentences, or characters.\n"
        "Do not generate filler text or meaningless characters.\n"
        "If you cannot reliably answer in the requested language "
        "and script, do not fabricate an answer.\n"
    )


    
    user_prompt = (    
    "<DOCUMENT_CONTEXT>\n"
    f"{context}\n"
    "</DOCUMENT_CONTEXT>\n\n"
    f"USER QUESTION:\n{query}"
    )

# Prepare messages for the LLM.
    messages = [
        {
            "role": "system",
            "content": system_prompt
        },
        {
            "role": "user",
            "content": user_prompt
        }
    ]

    try:    
        # Allow a larger output budget for Santali because
# Ol Chiki text may consume more tokens per character.
        output_token_limit = (
            4000 if query_lang == "sat" else 2000
        )

        raw_answer = await rag_engine._call_llm(
            messages,
            max_tokens=output_token_limit
        )
        final_answer = (raw_answer or "").strip()

        if not final_answer:
            raise ValueError("The language model returned an empty answer.")


    except Exception as e:
        logger.exception("[CHAT] Answer generation failed.")
        raise HTTPException(
            status_code=502,
            detail=f"Answer generation failed: {str(e)}",
        )

    # 7. Save the generated answer in the existing session.
    try:
        await mongo.save_message(session_id, "assistant", final_answer)
    except Exception:
        logger.exception("[CHAT] Could not save assistant message.")

    logger.info(
        "[CHAT] completed in %.2fs; retrieved=%d; language=%s",
        time.perf_counter() - t0,
        len(retrieved),
        query_lang,
    )

    return {
        "answer": final_answer,
        "citations": citations,
        "retrieved_sources": retrieved_sources,
        "session_id": session_id,
        "detected_language": query_lang,
    }
# ---------------- Debug ----------------

@app.get("/api/v1/debug/index-stats")
async def index_stats():
    try:
        info = vector_manager.client.get_collection(
            collection_name=vector_manager.collection_name
        )
        return {
            "collection": vector_manager.collection_name,
            "points_count": info.points_count,
            "config": str(info.config.params.vectors),
        }
    except Exception as e:
        return {"error": str(e), "collection": vector_manager.collection_name}


@app.get("/api/v1/debug/search")
async def debug_search(q: str, limit: int = 5):
    try:
        results = await vector_manager.hybrid_search(q, limit=limit)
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
    try:
        sections = set()
        offset = None
        while True:
            pts, offset = vector_manager.client.scroll(
                collection_name=vector_manager.collection_name,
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
    try:
        vector_manager.client.delete_collection(
            collection_name=vector_manager.collection_name
        )
    except Exception as e:
        logger.warning(f"[reindex] delete_collection: {e}")

    vector_manager._ensure_collection()
    vector_manager._bm25 = None
    vector_manager._bm25_ids, vector_manager._bm25_payloads = [], []
    vector_manager._chunk_by_index = {}
    vector_manager._anchor_index = {}

    from services.vector_db import _BM25_CACHE
    try:
        if _BM25_CACHE.exists():
            _BM25_CACHE.unlink()
    except Exception:
        pass

    file_bytes = await file.read()
    parsed = await DocumentProcessor.extract_layout_and_text(file_bytes, file.filename)
    await vector_manager.index_document("debug-reindex", parsed)
    return {"status": "ok", "pages": len(parsed)}


if __name__ == "__main__":
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=False)