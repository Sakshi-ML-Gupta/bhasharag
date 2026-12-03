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
from config import settings

_QDRANT_DIR = Path(__file__).parent.parent / "qdrant_local_db"
_BM25_CACHE = _QDRANT_DIR.parent / "bm25_cache.pkl"


INDIC_DIGIT_MAP = str.maketrans({
    # Devanagari
    '०': '0', '१': '1', '२': '2', '३': '3', '४': '4', '५': '5', '६': '6', '७': '7', '८': '8', '९': '9',
    # Bengali / Assamese
    '০': '0', '১': '1', '২': '2', '৩': '3', '৪': '4', '৫': '5', '৬': '6', '৭': '7', '৮': '8', '৯': '9',
    # Gurmukhi
    '੦': '0', '੧': '1', '੨': '2', '੩': '3', '੪': '4', '੫': '5', '੬': '6', '੭': '7', '੮': '8', '੯': '9',
    # Gujarati
    '૦': '0', '૧': '1', '૨': '2', '૩': '3', '૪': '4', '૫': '5', '૬': '6', '૭': '7', '૮': '8', '૯': '9',
    # Odia
    '୦': '0', '୧': '1', '୨': '2', '୩': '3', '୪': '4', '୫': '5', '୬': '6', '୭': '7', '୮': '8', '୯': '9',
    # Tamil
    '௦': '0', '௧': '1', '௨': '2', '௩': '3', '௪': '4', '௫': '5', '௬': '6', '௭': '7', '௮': '8', '௯': '9',
    # Telugu
    '౦': '0', '౧': '1', '౨': '2', '౩': '3', '౪': '4', '౫': '5', '౬': '6', '౭': '7', '౮': '8', '౯': '9',
    # Kannada
    '೦': '0', '೧': '1', '೨': '2', '೩': '3', '೪': '4', '೫': '5', '೬': '6', '೭': '7', '೮': '8', '೯': '9',
    # Malayalam
    '൦': '0', '൧': '1', '൨': '2', '൩': '3', '൪': '4', '൫': '5', '൬': '6', '൭': '7', '൮': '8', '൯': '9',
    # Urdu/Arabic
    '۰': '0', '۱': '1', '۲': '2', '۳': '3', '۴': '4', '۵': '5', '۶': '6', '۷': '7', '۸': '8', '۹': '9',
})


INDIC_TECHNICAL_EXPANSIONS = {
    # Password & Hashing (Phonetic cross-script transliteration)
    "पासवर्ड": ["password"], "पासवर्डा": ["password"], "পাসওয়ার্ড": ["password"], "પાસવર્ડ": ["password"], "ਪਾਸਵਰਡ": ["password"], "ಪಾಸ್‌ವರ್ಡ್": ["password"], "పాస్‌వర్డ్": ["password"], "பாஸ்வேர்ட்": ["password"],
    "हॅशिंग": ["hashing", "hash"], "हैशिंग": ["hashing", "hash"], "হ্যাশিং": ["hashing", "hash"], "હૅશિંગ": ["hashing", "hash"], "ਹਿਸ਼ਿੰਗ": ["hashing", "hash"],
    "अल्गोरिदम": ["algorithm"], "अल्गोरिथ्म": ["algorithm"], "অ্যালগরিদম": ["algorithm"], "અલ્ગોરિધમ": ["algorithm"], "ਐਲਗੋਰਿਦਮ": ["algorithm"], "ಅಲ್ಗಾರಿದಮ್": ["algorithm"], "అల్గోరిథం": ["algorithm"],
    # Server / Process / Restart
    "सर्वर": ["server"], "સર્વર": ["server"], "সার্ভার": ["server"], "ਸਰਵਰ": ["server"], "సర్వర్": ["server"], "సర్వర్": ["server"], "ಸರ್ವರ್": ["server"],
    "रीस्टार्ट": ["restart"], "રીસ્ટાર્ટ": ["restart"], "রিস্টার্ট": ["restart"], "ਰੀਸਟਾਰਟ": ["restart"],
    # Storage / Collections / Database
    "स्टोरेज": ["storage"], "સ્ટોરેજ": ["storage"], "স্টোরেজ": ["storage"], "ਸਟੋਰੇਜ": ["storage"],
    "डेटाबेस": ["database"], "ડેટાબેઝ": ["database"], "ডাটাবেস": ["database"],
    "कैश": ["cache"], "કેશ": ["cache"], "ক্যাশ": ["cache"], "ਕੈਸ਼": ["cache"], "கேச்": ["cache"],
    # Entities
    "लाइक्स": ["likes", "like"], "लाईक्स": ["likes", "like"], "લાઇક્સ": ["likes", "like"], "লাইক": ["likes", "like"], "ਲਾਈਕ": ["likes", "like"],
    "पोस्ट्स": ["posts", "post"], "પોસ્ટ્સ": ["posts", "post"], "পোস্ট": ["posts", "post"], "ਪੋਸਟ": ["posts", "post"],
    "स्टोरीज": ["stories", "story"], "સ્ટોરીઝ": ["stories", "story"], "স্টোরিজ": ["stories", "story"], "ਸਟੋਰੀਜ਼": ["stories", "story"], "స్టోరీస్": ["stories", "story"],
    "यूजर्स": ["users", "user"], "वापरकर्त्या": ["users", "user"], "ব্যবহারকারী": ["users", "user"], "વપરાશકર્તા": ["users", "user"],
    # Actions & Concepts
    "ऑप्टिमिस्टिक": ["optimistic"], "ઓપ્ટિમિસ્ટિક": ["optimistic"],
    "रोलबैक": ["rollback"], "રોલબેક": ["rollback"], "রোলব্যাক": ["rollback"], "रोलबॅक": ["rollback"], "రోల్‌బ్యాక్": ["rollback"],
    "অনুবাদ": ["translation", "translate"], "અનુવાદ": ["translation", "translate"], "अनुवाद": ["translation", "translate"],
    "लिप्यंतरण": ["transliteration"], "लिप्यन्तरण": ["transliteration"], "অনুলিপি": ["transliteration"],
    # Frameworks, Persistence, Indexing & Common Technical Loanwords
    "फ्लास्क": ["flask"], "ફ્લાસ્ક": ["flask"], "ফ্লাস্ক": ["flask"], "فلاسک": ["flask"], "ஃபிளாஸ்க்": ["flask"], "ఫ్లాస్క్": ["flask"], "फ्लॅस्क": ["flask"],
    "टिनीdb": ["tinydb"], "ટિનીdb": ["tinydb"], "টিনিdb": ["tinydb"],
    "सेशन": ["session"], "સેશન": ["session"], "সেশন": ["session"], "سیشن": ["session"], "செஷன்": ["session"], "సెషన్": ["session"],
    "मेमोरी": ["memory", "in-memory"], "મેમરી": ["memory", "in-memory"], "মেমোরি": ["memory", "in-memory"], "మెమరీ": ["memory", "in-memory"],
    "इंडेक्स": ["index", "indexes"], "इन्डेक्स": ["index", "indexes"], "ઇન્ડેક્સ": ["index", "indexes"], "ইনডেক্স": ["index", "indexes"], "ഇൻഡെക്സ്": ["index", "indexes"], "انڈیکس": ["index", "indexes"],
    "सीमा": ["limitations", "limitation"], "मर्यादा": ["limitations", "limitation"], "મર્યાદા": ["limitations", "limitation"], "সীমাবদ্ধতা": ["limitations", "limitation"], "வரம்புகள்": ["limitations", "limitation"],
    "ड्रॉपडाउन": ["dropdown"], "ड्रापडाउन": ["dropdown"], "ડ્રોપડાઉન": ["dropdown"], "ড্রপডাউন": ["dropdown"], "డ్రాప్‌డাউন": ["dropdown"], "ಡ್ರಾಪ್‌ಡೌನ್": ["dropdown"], "ഡ്രോപ്പ്ഡൗൺ": ["dropdown"], "ڈراپ ڈاؤن": ["dropdown"],
    "रस्म": ["script", "rtl"], "लिपि": ["script"], "लिपी": ["script"], "లిపి": ["script"],
    "खोवाय": ["lost"], "ખોવાય": ["lost"], "खोया": ["lost"], "हरवते": ["lost"], "नष्ट": ["lost"],
    "महाराष्ट्र": ["maharashtra"], "মহারাष्ट्र": ["maharashtra"],
    "तमिलनाडु": ["tamil nadu"], "தமிழ்நாடு": ["tamil nadu"],
    "पश्चिम बंगाल": ["west bengal"], "পশ্চিমবঙ্গ": ["west bengal"],
    # General academic & system report vocabulary (cross-lingual BM25 recall)
    "पद्धति": ["methodology"], "प्रणाली": ["methodology", "system"], "पद्धती": ["methodology"],
    "मूल्यांकन": ["evaluation"], "मूल्यमापन": ["evaluation"], "মূল্যায়ন": ["evaluation"],
    "सटीकता": ["accuracy"], "अचूकता": ["accuracy"], "নির্ভুলता": ["accuracy"],
    "निष्कर्ष": ["conclusion"], "উপসংহার": ["conclusion"],
    "परिचय": ["introduction"], "प्रस्तावना": ["introduction"], "পরিচিতি": ["introduction"],
    "वास्तुकला": ["architecture"], "रचना": ["architecture"], "স্থাপত্য": ["architecture"],
    "सर्वेक्षण": ["survey"], "জরিপ": ["survey"],
    "भ्रम": ["hallucination"], "उद्धरण": ["citation", "citations"],
    "प्रतिक्रिया": ["response"], "विलंबता": ["latency"],
}


def _stem(word: str) -> str:
    """Generic suffix stripping to match inflected word forms without hardcoding."""
    w = word.lower()
    for suf in ("ing", "tions", "tion", "ies", "es", "ed", "ment", "s"):
        if w.endswith(suf) and len(w) - len(suf) >= 3:
            return w[:-len(suf)]
    return w

def normalize_indic_digits(text: str) -> str:
    return text.translate(INDIC_DIGIT_MAP) if text else ""


def expand_indic_technical_terms(text: str) -> List[str]:
    expanded: List[str] = []
    if not text:
        return expanded
    text_lower = text.lower()
    for term, english_words in INDIC_TECHNICAL_EXPANSIONS.items():
        if term in text or term.lower() in text_lower:
            expanded.extend(english_words)
    return list(dict.fromkeys(expanded))


class VectorStoreManager:
    EMBED_MODEL = settings.EMBEDDING_MODEL
    EMBED_DIM = settings.EMBED_DIM
    MAX_WORDS = settings.CHUNK_MAX_WORDS
    OVERLAP_WORDS = settings.CHUNK_OVERLAP_WORDS
    QUERY_PREFIX = os.getenv("EMBED_QUERY_PREFIX", "query: ")
    DOC_PREFIX = os.getenv("EMBED_DOC_PREFIX", "passage: ")

    # Strict heading: subsections (6.8, 10.4) or guarded top-level headings (17. Future Scope)
    # Top-level numbered headings require a dot, short title (<=6 words, <=60 chars), no em-dash, and no trailing punctuation
    # so numbered list items inside sections are not promoted to headings.
    HEADING_RE = re.compile(
        r"^[ \t]*(?P<num>"
        r"\d{1,2}\.\d{1,2}(?:\.\d{1,2}){0,2}"  # 6.8, 10.4, 1.2.3
        r"|\d{1,2}\."                            # 17. (top-level section with period)
        r"|T\d+"                                 # T4
        r"|[A-Z]\.\d+"                           # A.1
        r"|Chapter\s+[0-9IVXLC]+"                # Chapter 3
        r"|Part\s+[0-9IVXLC]+"                   # Part II
        r"|Appendix\s+[A-Z0-9]"                  # Appendix A
        r")\.?"
        r"[ \t]+"
        r"(?P<title>[A-Z][^\n—–]{1,58}?(?<![.,:;!?\s]))"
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

        filtered_chunks = [c for c in chunks if len(c.split()) >= settings.MIN_CHUNK_WORDS]
        bridged = []
        for i, ch in enumerate(filtered_chunks):
            if i > 0 and self.HEADING_RE.search(ch[:120]):  # new heading detected
                prev_last = self._split_sentences(filtered_chunks[i - 1])[-1] if filtered_chunks[i - 1] else ""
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
    def _extract_exact_anchors(query: str) -> List[str]:
        anchors: List[str] = []
        norm_query = normalize_indic_digits(query or "")

        # Multilingual section identifiers (English + 22 Indic variants)
        section_prefix = (
            r"(?:section|sec|§|table|fig|figure|q|chapter|part|appendix|"
            r"अनुभाग|विभाग|खण्ड|भाग|अध्याय|धारा|"
            r"বিভাগ|অনুচ্ছেদ|অধ্যায়|ਧਾਰਾ|ਭਾਗ|"
            r"વિભાગ|કલમ|பிரிவு|విభాగం|ವಿಭಾಗ|വിഭാഗം|ଧାରା|ଅଂଶ|سیکشن|حصہ)"
        )

        for m in re.finditer(
            rf"(?:{section_prefix}\s*\.?\s*"
            r"([0-9]+(?:\.[0-9]+){0,3}|[IVXLC]+|[A-Z]))"
            r"|\b(\d+\.\d+(?:\.\d+)?)\b",
            norm_query,
            re.IGNORECASE,
        ):
            val = m.group(1) or m.group(2)
            if val:
                v = val.lower().strip().rstrip(".")
                if v:
                    anchors.append(v)

        # Technical identifiers: routes, snake_case, camelCase, ALL-CAPS, technical keywords
        stopwords = {
            "what", "where", "which", "when", "how", "does", "explain", "describe",
            "list", "section", "page", "document", "report", "file", "about",
            "the", "and", "for", "with", "from", "into", "that", "this", "are", "is",
            "code", "snippet", "steps", "show", "give", "example", "exact", "text",
            "now", "answer", "same", "changes", "why", "using", "rule", "based",
            "please", "could", "would", "tell", "let", "call", "used", "make",
        }
        for m in re.finditer(r"(/[a-zA-Z0-9_/\-]+|[a-zA-Z_][a-zA-Z0-9_\-]{1,})", norm_query):
            tok = m.group(1)
            tl = tok.lower()
            if tl in stopwords:
                continue
            is_technical = (
                tok.startswith("/")
                or "_" in tok
                or any(c.isupper() for c in tok[1:])
                or (tok.isupper() and 2 <= len(tok) <= 8)
            )
            # Only index true technical/structural identifiers (not ordinary English words)
            if is_technical:
                anchors.append(tl)

        return list(dict.fromkeys(anchors))

    def _payload_matches_doc(self, payload: Dict[str, Any], doc_id: Optional[str]) -> bool:
        """Return True if the payload belongs to the requested doc (or no doc filter)."""
        return (not doc_id) or (payload.get("doc_id") == doc_id)

    # ---------- dense-only baseline (for controlled Config A experiments) ----------
    async def dense_search(
        self, query: str, limit: int = 4, doc_id: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """Pure dense cosine retrieval without BM25 or section-anchor boosting."""
        limit = min(limit, settings.SEARCH_LIMIT_MAX)
        try:
            if self.client.count(collection_name=self.collection_name).count == 0:
                return []
        except Exception:
            pass

        norm_query = normalize_indic_digits(query)
        q_vec = await self._embed_query(norm_query)
        qfilter = models.Filter(
            must=[models.FieldCondition(key="doc_id", match=models.MatchValue(value=doc_id))]
        ) if doc_id else None

        dense_limit = max(limit * settings.DENSE_POOL_FACTOR, settings.DENSE_POOL_MIN)
        pts = self.client.query_points(
            collection_name=self.collection_name,
            query=q_vec,
            limit=dense_limit,
            query_filter=qfilter,
        ).points

        seen_keys: set[str] = set()
        seen_pages: Dict[Any, int] = {}
        results: List[Dict[str, Any]] = []
        for h in pts:
            payload = h.payload
            if not self._payload_matches_doc(payload, doc_id):
                continue
            text = payload.get("text_content", "")
            key = re.sub(r"\s+", " ", text).strip().lower()
            if key in seen_keys:
                continue
            pg = payload.get("page_number")
            if pg is not None and seen_pages.get(pg, 0) >= settings.SEARCH_LIMIT_PER_SECTION:
                continue
            seen_keys.add(key)
            seen_pages[pg] = seen_pages.get(pg, 0) + 1
            results.append({
                "text": text,
                "page": pg,
                "score": max(0.0, float(getattr(h, "score", 0.0) or 0.0)),
                "section": payload.get("section", ""),
            })
            if len(results) >= limit:
                break
        return results

    # ---------- hybrid search ----------
    async def hybrid_search(
        self, query: str, limit: int = 4, doc_id: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        limit = min(limit, settings.SEARCH_LIMIT_MAX)

        if self._bm25 is None or not self._bm25_payloads:
            await self._build_bm25_index()

        # Defensive: empty index → return empty list (never None)
        try:
            total = self.client.count(collection_name=self.collection_name).count
            if total == 0:
                return []
        except Exception:
            pass

        norm_query = normalize_indic_digits(query)
        q_vec = await self._embed_query(norm_query)

        qfilter = models.Filter(
            must=[models.FieldCondition(key="doc_id", match=models.MatchValue(value=doc_id))]
        ) if doc_id else None

        dense_limit = max(limit * settings.DENSE_POOL_FACTOR, settings.DENSE_POOL_MIN)
        dense = self.client.query_points(
            collection_name=self.collection_name,
            query=q_vec,
            limit=dense_limit,
            query_filter=qfilter,
        ).points

        exact_anchors = self._extract_exact_anchors(norm_query)
        expanded_terms = expand_indic_technical_terms(norm_query)
        exact_anchors = list(dict.fromkeys(exact_anchors + expanded_terms))
        section_refs = [a for a in exact_anchors if re.match(r"^\d+(?:\.\d+)*$", a)]

        # Multilingual BM25 query expansion: prioritize English technical tokens, loanwords and section numbers
        latin_terms = re.findall(r"[a-zA-Z0-9_\.]+", norm_query.lower())
        all_terms = re.findall(r"\w+", norm_query.lower())
        raw_terms = list(dict.fromkeys(exact_anchors + expanded_terms + latin_terms + all_terms))
        
        ENGLISH_STOPWORDS = {
            "what", "where", "which", "when", "how", "does", "do", "did", "is", "are",
            "was", "were", "be", "been", "being", "the", "a", "an", "and", "or", "but",
            "if", "because", "as", "until", "while", "of", "at", "by", "for", "with",
            "about", "against", "between", "into", "through", "during", "before",
            "after", "above", "below", "to", "from", "up", "down", "in", "out", "on",
            "off", "over", "under", "again", "further", "then", "once", "vs", "versus",
            "difference", "tell", "show", "explain", "give", "list", "describe"
        }
        filtered_terms = [t for t in raw_terms if t not in ENGLISH_STOPWORDS and len(t) > 1]
        stemmed_terms = [_stem(t) for t in filtered_terms if len(_stem(t)) > 2]
        q_terms = list(dict.fromkeys(filtered_terms + stemmed_terms))
        q_set = set(q_terms)

        rrf_k = settings.RRF_K
        candidates: Dict[str, Dict[str, Any]] = {}

        # ---- Dense RRF (deduplicating duplicate chunk points) ----
        dense_added = 0
        seen_dense_keys: set[str] = set()
        for rank, h in enumerate(dense):
            payload = h.payload
            if not self._payload_matches_doc(payload, doc_id):
                continue
            text_snippet = payload.get("text_content", "")[:120].strip().lower()
            if text_snippet in seen_dense_keys:
                continue
            seen_dense_keys.add(text_snippet)
            dense_added += 1

            h_sim = max(0.0, float(getattr(h, "score", 0.0) or 0.0))
            dense_rank_bonus = rrf_k / (rrf_k + dense_added)
            candidates[h.id] = {
                "payload": payload,
                "score": settings.DENSE_WEIGHT * h_sim + 0.15 * dense_rank_bonus,
            }

        # ---- BM25 fusion (deduplicating duplicate chunk points) ----
        if self._bm25 is not None and self._bm25_ids:
            bm25_scores = self._bm25.get_scores(q_terms)
            top_idx = sorted(
                range(len(bm25_scores)), key=lambda i: bm25_scores[i], reverse=True
            )
            max_bm25 = max([bm25_scores[i] for i in top_idx] + [1.0])
            bm25_weight = 1.0 - settings.DENSE_WEIGHT
            bm25_added = 0
            seen_bm25_keys: set[str] = set()

            for rank, idx in enumerate(top_idx):
                if bm25_scores[idx] <= 0:
                    continue
                payload = self._bm25_payloads[idx]
                if not self._payload_matches_doc(payload, doc_id):
                    continue

                text_snippet = payload.get("text_content", "")[:120].strip().lower()
                if text_snippet in seen_bm25_keys:
                    continue
                seen_bm25_keys.add(text_snippet)

                pid = self._bm25_ids[idx]
                norm_bm25 = float(bm25_scores[idx]) / max_bm25
                bm25_rank_bonus = rrf_k / (rrf_k + bm25_added + 1)
                add = bm25_weight * norm_bm25 + 0.15 * bm25_rank_bonus
                bm25_added += 1

                if pid in candidates:
                    candidates[pid]["score"] += add
                else:
                    candidates[pid] = {"payload": payload, "score": add}

                if bm25_added >= settings.BM25_TOP_N:
                    break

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
                boost = 0.25 * min(hits, 3)
                if pid in candidates:
                    candidates[pid]["score"] += boost
                else:
                    candidates[pid] = {"payload": payload, "score": boost}

                # Only boost neighbor if on the SAME page to prevent cross-page citation leakage
                nkey = (payload.get("doc_id", ""), payload.get("chunk_index", -1) + 1)
                neighbor = self._chunk_by_index.get(nkey)
                if neighbor and self._payload_matches_doc(neighbor["payload"], doc_id):
                    if neighbor["payload"].get("page_number") == payload.get("page_number"):
                        npid = neighbor["id"]
                        n_add = boost * settings.NEIGHBOR_BOOST
                        if npid in candidates:
                            candidates[npid]["score"] += n_add
                        else:
                            candidates[npid] = {
                                "payload": neighbor["payload"],
                                "score": n_add,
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
                            candidates[pid] = {"payload": payload, "score": 2.0}
                    else:
                        candidates[pid]["score"] += 2.0 # Proportional section boost
        # ---- Score & overlap ----
        scored: List[Dict[str, Any]] = []
        for pid, c in candidates.items():
            text = c["payload"]["text_content"]
            raw_terms = re.findall(r"\w+", text.lower())
            text_terms = set(raw_terms) | {_stem(w) for w in raw_terms if len(_stem(w)) > 2}
            overlap = len(q_set & text_terms) / max(1, len(q_set))
            scored.append({
                "text": text,
                "page": c["payload"]["page_number"],
                "score": c["score"] + settings.OVERLAP_WEIGHT * overlap,
                "section": c["payload"].get("section", ""),
            })

        scored.sort(key=lambda x: x["score"], reverse=True)

        # ---- Dedupe by text and limit chunks per page ----
        seen: set[str] = set()
        seen_pages: Dict[Any, int] = {}
        deduped: List[Dict[str, Any]] = []
        for s in scored:
            key = re.sub(r"\s+", " ", s["text"]).strip().lower()
            if key in seen:
                continue
            pg = s.get("page")
            if pg is not None and seen_pages.get(pg, 0) >= settings.SEARCH_LIMIT_PER_SECTION:
                continue
            seen.add(key)
            seen_pages[pg] = seen_pages.get(pg, 0) + 1
            deduped.append(s)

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

        # ---- Guarantee representation for referenced sections ----
        if section_refs:
            guaranteed_final: List[Dict[str, Any]] = []
            seen_sec_names: set[str] = set()
            for sec in section_refs:
                sec_re = re.compile(rf"(?:^|\b|§){re.escape(sec)}(?:\b|\.)")
                for s in deduped:
                    cand_sec = s.get("section", "")
                    cand_txt = s.get("text", "")
                    if sec_re.search(cand_sec) or sec_re.search(cand_txt):
                        if s not in guaranteed_final and cand_sec not in seen_sec_names:
                            guaranteed_final.append(s)
                            if cand_sec:
                                seen_sec_names.add(cand_sec)
                            break

            if guaranteed_final:
                top_k = guaranteed_final + [x for x in top_k if x not in guaranteed_final]
                top_k = top_k[:limit]

        return top_k