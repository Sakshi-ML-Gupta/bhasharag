# services/vector_db.py
from qdrant_client import QdrantClient
from qdrant_client.http import models
from sentence_transformers import SentenceTransformer
import asyncio
import hashlib
import pickle
import re
import uuid
from functools import lru_cache
from pathlib import Path
from typing import List, Dict, Any, Optional
import os 

_QDRANT_DIR = Path(__file__).parent.parent / "qdrant_local_db"
_BM25_CACHE = _QDRANT_DIR.parent / "bm25_cache.pkl"


class VectorStoreManager:
    EMBED_MODEL = os.getenv("EMBED_MODEL", "intfloat/multilingual-e5-small")
    EMBED_DIM = int(os.getenv("EMBED_DIM", "384"))
    MAX_WORDS = 260
    OVERLAP_WORDS = 50
    QUERY_PREFIX = os.getenv("EMBED_QUERY_PREFIX", "query: ")
    DOC_PREFIX = os.getenv("EMBED_DOC_PREFIX", "passage: ")

    # Strict heading: number at line start, title is the whole rest of the line.
    # No plain integers (page numbers / list items). No matching inside sentences.
    HEADING_RE = re.compile(
        r"^(?P<num>"
        r"\d+\.\d+(?:\.\d+){0,2}"          # 6.8, 10.10, 1.2.3
        r"|T\d+"                            # T4
        r"|[A-Z]\.\d+"                      # A.1
        r"|Chapter\s+[0-9IVXLC]+"           # Chapter 3
        r"|Part\s+[0-9IVXLC]+"              # Part II
        r"|Appendix\s+[A-Z0-9]"             # Appendix A
        r")\.?"
        r"[ \t]+"
        r"(?P<title>[A-Z][^\n]{2,80})"
        r"[ \t]*$",
        re.MULTILINE,
    )
    def __init__(self):
        self.client = QdrantClient(path=str(_QDRANT_DIR))
        self.model = SentenceTransformer(self.EMBED_MODEL)
        self.collection_name = "intellidocs_chunks"
        self._ensure_collection()
        self._query_embed_cache = {}

        # BM25 state
        self._bm25 = None
        self._bm25_ids: List[str] = []
        self._bm25_payloads: List[Dict[str, Any]] = []
        self._chunk_by_index: Dict[tuple, Dict[str, Any]] = {}

        # Inverted anchor index: anchor -> set(point_id)
        self._anchor_index: Dict[str, set] = {}

    # ---------- collection ----------
    def _ensure_collection(self):
        try:
            self.client.get_collection(collection_name=self.collection_name)
        except Exception:
            self.client.create_collection(
                collection_name=self.collection_name,
                vectors_config=models.VectorParams(
                    size=self.EMBED_DIM,
                    distance=models.Distance.COSINE,
                ),
            )

    # ---------- embeddings ----------
    async def _embed_batch(self, texts: List[str], is_query: bool = False) -> List[List[float]]:
        prefix = self.QUERY_PREFIX if is_query else self.DOC_PREFIX
        prefixed = [prefix + t for t in texts]
        def _encode():
            embs = self.model.encode(
                prefixed, batch_size=32,
                convert_to_numpy=True, normalize_embeddings=True,
                show_progress_bar=False,
            )
            return embs.tolist()
        return await asyncio.to_thread(_encode)


    async def _embed_query(self, text: str) -> List[float]:
        key = hashlib.sha256(text.encode()).hexdigest()

        cached = self._query_embed_cache.get(key)
        if cached is not None:
            return cached

        result = await self._embed_batch([text], is_query=True)
        self._query_embed_cache[key] = result[0]

        return result[0]

    # ---------- chunking ----------
    @staticmethod
    def _split_sentences(text: str) -> List[str]:
        text = re.sub(r"[ \t]+", " ", text).strip()
        return [s.strip() for s in re.split(r"(?<=[.!?])\s+|\n{2,}", text) if s.strip()]

    def _semantic_chunk(self, text: str) -> List[str]:
        # Keep tagged atomic blocks intact
        block_re = re.compile(
            r"(\[TABLE\].*?\[/TABLE\]|\[IMAGE_OCR_TEXT\].*?\[/IMAGE_OCR_TEXT\]|```.*?```)",
            re.DOTALL,
        )
        segments = block_re.split(text)
        chunks: List[str] = []

        def _split_lines(seg: str, limit_words: int) -> List[str]:
            out, buf, wc = [], [], 0
            for ln in seg.splitlines():
                if not ln.strip():
                    continue
                lw = len(ln.split())
                if wc + lw > limit_words and buf:
                    out.append("\n".join(buf))
                    buf, wc = [ln], lw
                else:
                    buf.append(ln)
                    wc += lw
            if buf:
                out.append("\n".join(buf))
            return out

        for seg in segments:
            seg = seg.strip()
            if not seg:
                continue

            if seg.startswith(("[IMAGE_OCR_TEXT]", "```")):
                if len(seg.split()) <= 750:
                    chunks.append(seg)
                else:
                    chunks.extend(_split_lines(seg, 600))
                continue

            if seg.startswith("[TABLE]"):
                if len(seg.split()) <= 450:
                    chunks.append(seg)
                else:
                    chunks.extend(_split_lines(seg, 350))
                continue

            # Generic code heuristic: punctuation density or keyword hits
            code_signals = len(re.findall(
                r"[{};()=><]|\b(?:def|class|function|const|let|var|return|import|from|async|await|if|for|while|try|catch|public|private|static)\b",
                seg,
            ))
            word_count = len(seg.split())
            if word_count > 0 and code_signals / max(1, word_count) > 0.15 and word_count <= 500:
                chunks.append(seg)
                continue

            sentences = self._split_sentences(seg)
            current, cw = [], 0
            for sent in sentences:
                words = len(sent.split())
                if cw + words > self.MAX_WORDS and current:
                    chunks.append(" ".join(current))
                    overlap, ow = [], 0
                    for prev in reversed(current):
                        pw = len(prev.split())
                        if ow + pw <= self.OVERLAP_WORDS:
                            overlap.insert(0, prev)
                            ow += pw
                        else:
                            break
                    current, cw = overlap + [sent], ow + words
                else:
                    current.append(sent)
                    cw += words
            if current:
                chunks.append(" ".join(current))

        return [c for c in chunks if len(c.split()) >= 4]
        bridged = []
        for i, ch in enumerate(chunks):
            if i > 0 and self.HEADING_RE.search(ch[:120]):  # new heading detected
                prev_last = self._split_sentences(chunks[i - 1])[-1] if chunks[i - 1] else ""
                if prev_last and len(prev_last.split()) <= 30:
                    ch = f"… {prev_last}\n\n{ch}"
            bridged.append(ch)
        return bridged

    def _detect_heading_safe(self, chunk: str) -> Optional[str]:
        """Detect a heading at the top of a chunk, ignoring OCR/tables/code regions."""
        if not chunk:
            return None
        masked = re.sub(r"\[TABLE\].*?\[/TABLE\]", "", chunk, flags=re.DOTALL)
        masked = re.sub(r"\[IMAGE_OCR_TEXT\].*?\[/IMAGE_OCR_TEXT\]", "", masked, flags=re.DOTALL)
        masked = re.sub(r"```.*?```", "", masked, flags=re.DOTALL)
        matches = list(self.HEADING_RE.finditer(masked))
        if not matches:
            return None
        m = matches[-1]
        num = re.sub(r"\s+", " ", m.group("num")).strip()
        title = re.sub(r"\s+", " ", m.group("title")).strip()
        return f"{num} {title}"

    # ---------- indexing ----------
    async def index_document(self, doc_id: str, parsed_pages: List[Dict[str, Any]]):
        chunk_records: List[Dict[str, Any]] = []
        current_heading = ""

        for page in parsed_pages:
            raw = page.get("text_content", "")
            if not raw or raw == "[Empty]":
                continue
            page_num = page["page_number"]
            is_scanned = page.get("is_scanned", False)

            for chunk in self._semantic_chunk(raw):
                # Only update heading when it is a real standalone heading line
                detected = self._detect_heading_safe(chunk)
                if detected:
                    current_heading = detected

                # Compact header — deterministic, no LLM
                header = ""
                if current_heading:
                    parts = current_heading.split(" ", 1)
                    section_id = parts[0].rstrip(".")
                    if len(parts) == 2 and len(parts[1]) <= 40:
                        header = f"[§{section_id} | {parts[1]}]"
                    elif section_id:
                        header = f"[§{section_id}]"
                header = f"[p.{page_num}] {header}".strip()

                chunk_records.append({
                    "doc_id": doc_id,
                    "page_number": page_num,
                    "text_content": chunk,
                    "text_with_header": f"{header}\n{chunk}",
                    "header": header,
                    "is_scanned": is_scanned,
                    "section": current_heading,
                })

        if not chunk_records:
            return

        # Defensive embed: never fail the whole upload on one bad chunk
        embed_texts = [
            (r.get("text_with_header") or r.get("text_content") or "").strip() or "[Empty]"
            for r in chunk_records
        ]

        try:
            vectors = await self._embed_batch(embed_texts)
        except Exception:
            self._bm25 = None
            self._bm25_ids, self._bm25_payloads = [], []
            self._chunk_by_index = {}
            self._anchor_index = {}
            try:
                if _BM25_CACHE.exists():
                    _BM25_CACHE.unlink()
            except Exception:
                pass
            raise

        points = []
        for idx, (rec, vec) in enumerate(zip(chunk_records, vectors)):
            pid = str(uuid.uuid4())
            payload = {**rec, "chunk_index": idx + 1}
            points.append(models.PointStruct(id=pid, vector=vec, payload=payload))

            # Maintain neighbor map immediately (used for +1 expansion in search)
            self._chunk_by_index[(doc_id, idx + 1)] = {"id": pid, "payload": payload}

            # Anchor index from body + section
            anchor_src = f"{rec['section']}\n{rec['text_content']}"
            for anch in self._extract_exact_anchors(anchor_src):
                self._anchor_index.setdefault(anch, set()).add(pid)

            # Extra: numeric N.M anchors appearing anywhere in the body
            for num in re.findall(r"\b(\d+\.\d+(?:\.\d+)?)\b", rec["text_content"]):
                self._anchor_index.setdefault(num, set()).add(pid)

        for i in range(0, len(points), 64):
            self.client.upsert(collection_name=self.collection_name, points=points[i : i + 64])

        # Invalidate BM25 so next query rebuilds with new data
        self._bm25 = None
        self._bm25_ids, self._bm25_payloads = [], []
        try:
            if _BM25_CACHE.exists():
                _BM25_CACHE.unlink()
        except Exception:
            pass

    # ---------- BM25 (persisted) ----------
    async def _build_bm25_index(self):
        try:
            from rank_bm25 import BM25Okapi
        except ImportError:
            self._bm25 = None
            return

        # Try disk cache first
        try:
            if _BM25_CACHE.exists():
                with _BM25_CACHE.open("rb") as f:
                    data = pickle.load(f)
                self._bm25 = BM25Okapi(data["tokenized"])
                self._bm25_ids = data["ids"]
                self._bm25_payloads = data["payloads"]
                self._chunk_by_index = data["chunk_by_index"]
                self._anchor_index = data["anchor_index"]
                return
        except Exception as e:
            print(f"[bm25] cache load failed: {e}")

        all_docs, all_ids, all_payloads = [], [], []
        self._chunk_by_index = {}
        self._anchor_index = {}
        offset = None

        while True:
            pts, offset = self.client.scroll(
                collection_name=self.collection_name,
                limit=256,
                offset=offset,
                with_payload=True,
                with_vectors=False,
            )
            for p in pts:
                payload = p.payload
                all_ids.append(p.id)
                all_payloads.append(payload)
                all_docs.append(payload["text_content"])

                key = (payload.get("doc_id", ""), payload.get("chunk_index", -1))
                self._chunk_by_index[key] = {"id": p.id, "payload": payload}

                anchor_src = f"{payload.get('section', '')}\n{payload.get('text_content', '')}"
                for anch in self._extract_exact_anchors(anchor_src):
                    self._anchor_index.setdefault(anch, set()).add(p.id)
                for num in re.findall(r"\b(\d+\.\d+(?:\.\d+)?)\b", payload.get("text_content", "")):
                    self._anchor_index.setdefault(num, set()).add(p.id)

            if offset is None:
                break

        if not all_docs:
            self._bm25 = None
            return

        tokenized = [re.findall(r"\w+", d.lower()) for d in all_docs]
        self._bm25 = BM25Okapi(tokenized)
        self._bm25_ids = all_ids
        self._bm25_payloads = all_payloads

        try:
            with _BM25_CACHE.open("wb") as f:
                pickle.dump({
                    "tokenized": tokenized,
                    "ids": all_ids,
                    "payloads": all_payloads,
                    "chunk_by_index": self._chunk_by_index,
                    "anchor_index": self._anchor_index,
                }, f)
        except Exception as e:
            print(f"[bm25] cache save failed: {e}")

    # ---------- anchors (generalized) ----------
    @staticmethod
    @staticmethod
    def _extract_exact_anchors(query: str) -> List[str]:
        anchors: List[str] = []

        # §N / Section N / Sec N. / Table N / Fig N / QN / Chapter N / Part N / Appendix N
        for m in re.finditer(
            r"(?:(?:section|sec|§|table|fig|figure|q|chapter|part|appendix)\s*\.?\s*"
            r"([0-9]+(?:\.[0-9]+){0,3}|[IVXLC]+|[A-Z]))"
            r"|\b(\d+\.\d+(?:\.\d+)?)\b",
            query,
            re.IGNORECASE,
        ):
            val = m.group(1) or m.group(2)
            if val:
                v = val.lower().strip().rstrip(".")
                if v:
                    anchors.append(v)

        # Technical identifiers: routes, snake_case, camelCase, ALL-CAPS, long words
        stopwords = {
            "what", "where", "which", "when", "how", "does", "explain", "describe",
            "list", "section", "page", "document", "report", "file", "about",
            "the", "and", "for", "with", "from", "into", "that", "this", "are", "is",
            "code", "snippet", "steps", "show", "give", "example", "exact", "text",
            "now", "answer", "same", "changes", "why", "using", "rule", "based",
            "please", "could", "would", "tell", "let",
        }
        for m in re.finditer(r"(/[a-zA-Z0-9_/\-]+|[a-zA-Z_][a-zA-Z0-9_]{2,})", query):
            tok = m.group(1)
            tl = tok.lower()
            if tl in stopwords:
                continue
            is_technical = (
                tok.startswith("/")
                or "_" in tok
                or any(c.isupper() for c in tok[1:])
                or tok.isupper()
            )
            if is_technical or len(tl) >= 4:
                anchors.append(tl)

        return list(dict.fromkeys(anchors))

    def _payload_matches_doc(self, payload: Dict[str, Any], doc_id: Optional[str]) -> bool:
        """Return True if the payload belongs to the requested doc (or no doc filter)."""
        return (not doc_id) or (payload.get("doc_id") == doc_id)

    # ---------- hybrid search ----------
    async def hybrid_search(
        self, query: str, limit: int = 8, doc_id: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        if self._bm25 is None or not self._bm25_payloads:
            await self._build_bm25_index()

        # Defensive: empty index → return empty list (never None)
        try:
            total = self.client.count(collection_name=self.collection_name).count
            if total == 0:
                return []
        except Exception:
            pass

        q_vec = await self._embed_query(query)

        qfilter = models.Filter(
            must=[models.FieldCondition(key="doc_id", match=models.MatchValue(value=doc_id))]
        ) if doc_id else None

        dense = self.client.query_points(
            collection_name=self.collection_name,
            query=q_vec,
            limit=max(limit * 4, 25),
            query_filter=qfilter,
        ).points

        q_terms = re.findall(r"\w+", query.lower())
        q_set = set(q_terms)
        exact_anchors = self._extract_exact_anchors(query)
        section_refs = [a for a in exact_anchors if re.match(r"^\d+(?:\.\d+)*$", a)]

        rrf_k = 60
        candidates: Dict[str, Dict[str, Any]] = {}

        # ---- Dense RRF ----
        for rank, h in enumerate(dense):
            payload = h.payload
            if not self._payload_matches_doc(payload, doc_id):
                continue
            candidates[h.id] = {
                "payload": payload,
                "score": 1.0 / (rrf_k + rank + 1) + 0.35 * float(h.score),
            }

        # ---- BM25 fusion ----
        if self._bm25 is not None and self._bm25_ids:
            bm25_scores = self._bm25.get_scores(q_terms)
            top_idx = sorted(
                range(len(bm25_scores)), key=lambda i: bm25_scores[i], reverse=True
            )[:30]
            for rank, idx in enumerate(top_idx):
                if bm25_scores[idx] <= 0:
                    continue
                payload = self._bm25_payloads[idx]
                if not self._payload_matches_doc(payload, doc_id):
                    continue
                pid = self._bm25_ids[idx]
                add = 1.0 / (rrf_k + rank + 1)
                if pid in candidates:
                    candidates[pid]["score"] += add
                else:
                    candidates[pid] = {"payload": payload, "score": add}

        # ---- Anchor boost ----
        if exact_anchors:
            hit_ids: set[str] = set()
            for anch in exact_anchors:
                hit_ids |= self._anchor_index.get(anch, set())

            for pid in hit_ids:
                payload = None
                for i, p_id in enumerate(self._bm25_ids):
                    if p_id == pid:
                        payload = self._bm25_payloads[i]
                        break
                if payload is None:
                    continue
                if not self._payload_matches_doc(payload, doc_id):
                    continue

                text_l = payload.get("text_content", "").lower()
                sec_l = payload.get("section", "").lower()
                combined = f"{sec_l}\n{text_l}"

                hits = 0
                for anch in exact_anchors:
                    if re.search(rf"(?<![\d.]){re.escape(anch)}(?![\d.])", combined):
                        hits += 3 if anch in section_refs else 1
                if hits == 0:
                    continue
                boost = 0.25 * hits
                if pid in candidates:
                    candidates[pid]["score"] += boost
                else:
                    candidates[pid] = {"payload": payload, "score": boost}

                nkey = (payload.get("doc_id", ""), payload.get("chunk_index", -1) + 1)
                neighbor = self._chunk_by_index.get(nkey)
                if neighbor and self._payload_matches_doc(neighbor["payload"], doc_id):
                    npid = neighbor["id"]
                    if npid in candidates:
                        candidates[npid]["score"] += boost * 0.6
                    else:
                        candidates[npid] = {
                            "payload": neighbor["payload"],
                            "score": boost * 0.6,
                        }

        # ---- FORCE-INCLUDE anchor chunks ----
        forced_ids = set()
        if section_refs:
            for sec in section_refs:
                for pid in self._anchor_index.get(sec, set()):
                    forced_ids.add(pid)
                    if pid not in candidates:
                        payload = None
                        for i, p_id in enumerate(self._bm25_ids):
                            if p_id == pid:
                                payload = self._bm25_payloads[i]
                                break
                        if payload and self._payload_matches_doc(payload, doc_id):
                            candidates[pid] = {"payload": payload, "score": 100.0}
                    else:
                        candidates[pid]["score"] = 100.0 # Boost to top
        # ---- Score & overlap ----
        scored: List[Dict[str, Any]] = []
        for pid, c in candidates.items():
            text = c["payload"]["text_content"]
            text_terms = set(re.findall(r"\w+", text.lower()))
            overlap = len(q_set & text_terms) / max(1, len(q_set))
            scored.append({
                "text": text,
                "page": c["payload"]["page_number"],
                "score": c["score"] + 0.15 * overlap,
                "section": c["payload"].get("section", ""),
            })

        scored.sort(key=lambda x: x["score"], reverse=True)

        # ---- Dedupe ----
        seen: set[str] = set()
        deduped: List[Dict[str, Any]] = []
        for s in scored:
            key = re.sub(r"\s+", " ", s["text"]).strip().lower()
            if key in seen:
                continue
            seen.add(key)
            deduped.append(s)

        # ---- Guarantee one chunk per referenced section ----
        if section_refs:
            guaranteed: List[Dict[str, Any]] = []
            gkeys: set[str] = set()
            for sec in section_refs:
                sec_re = re.compile(rf"(?:^|\b|§){re.escape(sec)}(?:\b|\.)")
                for s in deduped:
                    if sec_re.search(s.get("section", "")) or sec_re.search(s["text"]):
                        k = re.sub(r"\s+", " ", s["text"]).strip().lower()
                        if k not in gkeys:
                            guaranteed.append(s)
                            gkeys.add(k)
                        break
            if guaranteed:
                remainder = [
                    s for s in deduped
                    if re.sub(r"\s+", " ", s["text"]).strip().lower() not in gkeys
                ]
                deduped = guaranteed + remainder

        # ---- Section diversity ----
        top_k = deduped[:limit]
        top_sections = {s.get("section", "") for s in top_k if s.get("section")}
        if len(top_sections) == 1 and len(deduped) > limit:
            sole_section = next(iter(top_sections))
            diversified: List[Dict[str, Any]] = []
            diversified_keys: set[str] = set()

            for s in top_k:
                if len(diversified) >= 2:
                    break
                k = re.sub(r"\s+", " ", s["text"]).strip().lower()
                diversified.append(s)
                diversified_keys.add(k)

            added_sections = {sole_section}
            for s in deduped:
                sec = s.get("section", "")
                if sec and sec not in added_sections:
                    k = re.sub(r"\s+", " ", s["text"]).strip().lower()
                    if k in diversified_keys:
                        continue
                    diversified.append(s)
                    diversified_keys.add(k)
                    added_sections.add(sec)
                if len(diversified) >= limit:
                    break

            for s in deduped:
                if len(diversified) >= limit:
                    break
                k = re.sub(r"\s+", " ", s["text"]).strip().lower()
                if k in diversified_keys:
                    continue
                diversified.append(s)
                diversified_keys.add(k)

            top_k = diversified[:limit]
        # Ensure forced anchors are ALWAYS in the top results, even if deduped or capped
        if section_refs:
            final_result = []
            seen_final = set()
            # First, add the forced anchor chunks
            for pid in forced_ids:
                for s in deduped:
                    # We can't match by pid directly in deduped, so match by text
                    if s["page"] in [c["payload"]["page_number"] for c in candidates.values() if c["payload"].get("page_number") == s["page"]]:
                         pass 
            # (Simplified approach below)
            
            # Actually, the easiest way is to just override the top_k with guaranteed chunks
            guaranteed_final = []
            for s in deduped:
                if any(re.search(rf"(?:^|\b|§){re.escape(sec)}(?:\b|\.)", s.get("section","") + " " + s["text"]) for sec in section_refs):
                    guaranteed_final.append(s)
            
            if guaranteed_final:
                # Put the guaranteed chunks first, then fill with the rest
                top_k = guaranteed_final + [x for x in top_k if x not in guaranteed_final]
                top_k = top_k[:limit]

        return top_k