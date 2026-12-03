# services/rag_pipeline.py
import ast
import asyncio
from collections import OrderedDict
import hashlib
import logging
import operator as op
import re
import time
from typing import List, Dict, Any, Optional

from groq import AsyncGroq, RateLimitError, APIConnectionError
from config import settings
from services.vector_db import normalize_indic_digits
from services.language_config import (
    EXPECTED_OUTPUT_SCRIPTS,
    inspect_scripts,
    resolve_language_alias,
)

logger = logging.getLogger(__name__)

LANGUAGE_NAMES = {
    "en": "English",
    "as": "Assamese",
    "bn": "Bengali",
    "brx": "Bodo",
    "doi": "Dogri",
    "gom": "Konkani",
    "kok": "Konkani",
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

LOCALIZED_REFUSALS = {
    "en": "Information not found in the uploaded document.",
    "hi": "अपलोड किए गए दस्तावेज़ में यह जानकारी नहीं मिली।",
    "mr": "अपलोड केलेल्या दस्तऐवजात ही माहिती आढळली नाही.",
    "bn": "আপলোড করা নথিতে এই তথ্য পাওয়া যায়নি।",
    "as": "আপলোড কৰা নথিপত্ৰত এই তথ্য পোৱা নগ'ল।",
    "gu": "અપલોડ કરેલા દસ્તાવેજમાં આ માહિતી મળી નથી.",
    "pa": "ਅੱਪਲੋਡ ਕੀਤੇ ਦਸਤਾਵੇਜ਼ ਵਿੱਚ ਇਹ ਜਾਣਕਾਰੀ ਨਹੀਂ ਮਿਲੀ।",
    "or": "ଅପଲୋଡ୍ ହୋଇଥିବା ଦସ୍ତାବିଜରେ ଏହି ସୂଚନା ମିଳିଲା ନାହିଁ।",
    "ta": "பதிவேற்றப்பட்ட ஆவணத்தில் இந்த தகவல் காணப்படவில்லை.",
    "te": "అప్‌లోడ్ చేసిన పత్రంలో ఈ సమాచారం కనుగొనబడలేదు.",
    "kn": "ಅಪ್‌ಲೋಡ್ ಮಾಡಿದ ಡಾಕ್ಯುಮೆಂಟ್‌ನಲ್ಲಿ ಈ ಮಾಹಿತಿ ಕಂಡುಬಂದಿಲ್ಲ.",
    "ml": "അപ്‌ലോഡ് ചെയ്ത പ്രമാണത്തിൽ ഈ വിവരങ്ങൾ ലഭ്യമല്ല.",
    "ur": "اپ لوڈ کردہ دستاویز میں یہ معلومات نہیں مل سکیں۔",
    "ks": "اپ لوڈ کٔرِتھ دستاویزس منٛز چھنہٕ یہِ معلوٗماتھ لبنہٕ آمٕژ۔",
    "ne": "अपलोड गरिएको कागजातमा यो जानकारी फेला परेन।",
    "sa": "अपलोडिते प्रलेखे एषा सूचना न प्राप्ता।",
    "mai": "अपलोड कएल गेल दस्तावेज मे ई जानकारी नहि भेटल।",
    "brx": "अपलोड खालामनाय दासुंआव बे खौरांआ मोनाखै।",
    "doi": "अपलोड कीते गेदे दस्तावेज च ए जानकारी नेईं लब्भी।",
    "gom": "अपलोड केल्ल्या दस्तऐवजांत ही म्हायती मेळूंक ना.",
    "sat": "ᱟᱯᱞᱳᱰ ᱟᱠᱟᱱ ᱫᱚᱞᱤᱞ ᱨᱮ ᱱᱚᱶᱟ ᱵᱟᱰᱟᱭ ᱵᱟᱹᱱᱩᱜᱼᱟ᱾",
    "sd": "اپ لوڊ ڪيل دستاويز ۾ هي معلومات نه ملي سگهي.",
    "mni": "অপলোড তৌখিবা দোক্যুমেন্ত অদুদা পাউ অসি ফংদে।",
}

ROMANIZED_REFUSALS = {
    "hi": "Uploaded document mein yeh information nahi mili.",
    "mr": "Uploaded document madhe hi mahiti aadhalli nahi.",
    "bn": "Uploaded document-e ei tothyo paowa jaayni.",
    "gu": "Uploaded document ma aa mahiti mali nathi.",
    "pa": "Uploaded document vich eh jankari nahi mili.",
    "ta": "Uploaded document-il indha thagaval kaanapadavillai.",
    "te": "Uploaded document lo ee samacharam ledu.",
    "kn": "Uploaded document nalli ee mahiti kandubandilla.",
    "ml": "Uploaded document-il ee vivaram labhyamalla.",
    "ur": "Uploaded document mein yeh maloomat nahi mil saki.",
}


def get_localized_refusal(lang: str = "en", script: str = "Native") -> str:
    lang = (lang or "en").strip().lower()
    if lang == "kok":
        lang = "gom"
    if script == "Latin" and lang != "en":
        return ROMANIZED_REFUSALS.get(lang, f"Uploaded document mein yeh information nahi mili ({lang}).")
    return LOCALIZED_REFUSALS.get(lang, LOCALIZED_REFUSALS["en"])


class GroundedRAGEngine:
    RESPONSE_CACHE_TTL_SEC = 3600

    def __init__(self):
        self.groq_client = AsyncGroq(api_key=settings.GROQ_API_KEY, timeout=30.0)
        self.active_model = settings.LLM_MODEL
        self._response_cache: OrderedDict[str, tuple[Dict[str, Any], float]] = OrderedDict()

    # ---------- LLM Execution ----------
    async def _call_llm(
        self,
        messages: List[Dict[str, str]],
        max_tokens: int = 450,
    ) -> tuple[str, Dict[str, int]]:
        delays = [1.0, 2.5]

        for attempt in range(len(delays) + 1):
            try:
                t0 = time.perf_counter()

                resp = await self.groq_client.chat.completions.create(
                    model=self.active_model,
                    messages=messages,
                    temperature=0.1,
                    frequency_penalty=0.3,
                    presence_penalty=0.2,
                    max_tokens=max_tokens,
                    reasoning_effort="low",
                )

                elapsed = time.perf_counter() - t0

                if not resp.choices:
                    raise RuntimeError("The LLM returned no completion choices.")

                choice = resp.choices[0]
                message = choice.message
                content = message.content
                refusal = getattr(message, "refusal", None)
                finish_reason = choice.finish_reason
                usage = getattr(resp, "usage", None)
                token_info = {
                    "input_tokens": int(getattr(usage, "prompt_tokens", 0) or 0),
                    "output_tokens": int(getattr(usage, "completion_tokens", 0) or 0),
                    "finish_reason": finish_reason or "stop",
                }

                logger.info(
                    "[rag] LLM response: model=%s elapsed=%.2fs finish_reason=%s len=%s in_tok=%d out_tok=%d",
                    self.active_model,
                    elapsed,
                    finish_reason,
                    len(content) if isinstance(content, str) else 0,
                    token_info["input_tokens"],
                    token_info["output_tokens"],
                )

                if refusal:
                    raise RuntimeError("The language model refused to generate an answer.")

                if not isinstance(content, str) or not content.strip():
                    raise RuntimeError(f"The language model returned empty content (finish_reason={finish_reason}).")

                return content.strip(), token_info

            except RateLimitError as e:
                err = str(e).lower()
                if "tokens per day" in err or "tpd" in err:
                    raise RuntimeError("Groq daily token quota exhausted.") from e

                if attempt == len(delays):
                    raise RuntimeError("Groq rate limit exceeded after retries.") from e

                wait = delays[attempt]
                logger.warning("[rag] Groq rate limited. Retrying in %ss...", wait)
                await asyncio.sleep(wait)

            except APIConnectionError as e:
                logger.exception("[rag] Groq connection failed.")
                raise RuntimeError("Groq API is unreachable. Please check connection.") from e

        raise RuntimeError("Groq request failed after all retry attempts.")

    # ---------- Helpers ----------
    @staticmethod
    def _jaccard(a: str, b: str) -> float:
        A, B = set(a.lower().split()), set(b.lower().split())
        return len(A & B) / max(1, len(A | B))

    @staticmethod
    def _truncate_at_sentence(text: str, cap: int) -> str:
        if len(text) <= cap:
            return text
        cut = text[:cap]
        best = -1
        for sep in (". ", "! ", "? ", "\n"):
            i = cut.rfind(sep)
            if i > best:
                best = i
        if best > cap * 0.55:
            return cut[: best + 1].rstrip() + " […truncated]"
        return cut.rstrip() + " […truncated]"

    @staticmethod
    def _clean_repetition_loops(text: str) -> str:
        """Detect and eliminate degenerate char, word, phrase, sentence, and line repetition loops."""
        if not text:
            return text
        # 1. Collapse intra-line character/syllable/phrase loops (e.g. ہٙنٛہٙنٛہٙنٛ...)
        text = re.sub(r"(.{2,15}?)\1{3,}", r"\1", text)
        # 2. Collapse consecutive repeated words (e.g. "word word word word")
        text = re.sub(r"\b([^\W\d_]{2,})\b(?:\s+\1){3,}", r"\1", text, flags=re.IGNORECASE)
        # 3. Deduplicate repeated sentences within a line (> 15 chars)
        dedup_lines = []
        for raw_ln in text.split("\n"):
            ln = raw_ln.strip()
            if not ln:
                continue
            parts = re.split(r"(?<=[.!?।])\s+", ln)
            if len(parts) > 2:
                seen_sents = {}
                kept_sents = []
                for s in parts:
                    sk = s.strip()
                    if len(sk) > 15:
                        cnt = seen_sents.get(sk, 0)
                        if cnt >= 1:
                            continue
                        seen_sents[sk] = cnt + 1
                    kept_sents.append(s)
                ln = " ".join(kept_sents)
            dedup_lines.append(ln)
        # 4. Collapse repeated lines
        if len(dedup_lines) < 3:
            return "\n".join(dedup_lines)
        seen = {}
        cleaned = []
        for ln in dedup_lines:
            if len(ln) > 12:
                count = seen.get(ln, 0)
                if count >= 2:
                    continue
                seen[ln] = count + 1
            cleaned.append(ln)
        return "\n".join(cleaned)

    @staticmethod
    def _dedupe_contexts(contexts: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        out: List[Dict[str, Any]] = []
        for c in contexts:
            text = c.get("text", "") or c.get("text_content", "")
            if all(GroundedRAGEngine._jaccard(text, d.get("text", "") or d.get("text_content", "")) < settings.DEDUPE_JACCARD for d in out):
                out.append(c)
        return out

    def _cache_get(self, key: str) -> Optional[Dict[str, Any]]:
        entry = self._response_cache.get(key)
        if entry is None:
            return None
        val, ts = entry
        if time.time() - ts > self.RESPONSE_CACHE_TTL_SEC:
            self._response_cache.pop(key, None)
            return None
        self._response_cache.move_to_end(key)
        return val

    def _cache_put(self, key: str, val: Dict[str, Any]):
        if len(self._response_cache) >= settings.CACHE_MAX:
            self._response_cache.popitem(last=False)
        self._response_cache[key] = (val, time.time())

    @staticmethod
    def _validate_response_language(
        text: str,
        target_lang: str,
        target_script: str = "Native",
        lid_detector: Any = None,
        raw_len: Optional[int] = None,
    ) -> Dict[str, Any]:
        """
        Validate output language, script compliance, repetition collapse, and emptiness.
        Combines deterministic Unicode script inspection with IndicLID when available.
        """
        if not text or len(text.strip()) < 10:
            return {"valid": False, "reason": "empty_or_too_short", "detected_lang": "unknown", "script_ratio": 0.0}

        # Check if repetition-loop pruning stripped >35% of the response
        if raw_len and raw_len > 60 and len(text) < raw_len * 0.65:
            return {"valid": False, "reason": "repetition_loop_collapse", "detected_lang": target_lang, "script_ratio": 0.0}

        canonical = resolve_language_alias(target_lang) or target_lang
        script_info = inspect_scripts(text)
        counts = script_info["counts"]
        total_alpha = script_info["total_alpha"]

        if total_alpha == 0:
            return {"valid": False, "reason": "no_alphabetic_content", "detected_lang": "unknown", "script_ratio": 0.0}

        if target_script == "Latin" or canonical == "en":
            latn_ratio = counts.get("Latn", 0) / total_alpha
            if latn_ratio < 0.45:
                return {"valid": False, "reason": f"expected_latin_got_{script_info['dominant_script']}", "detected_lang": "unknown", "script_ratio": round(latn_ratio, 3)}
            return {"valid": True, "reason": "ok", "detected_lang": canonical, "script_ratio": round(latn_ratio, 3)}

        expected_scripts = EXPECTED_OUTPUT_SCRIPTS.get(canonical, [])
        if expected_scripts:
            exp_chars = sum(counts.get(s, 0) for s in expected_scripts)
            exp_ratio = exp_chars / total_alpha
            if exp_ratio < 0.25:
                return {
                    "valid": False,
                    "reason": f"wrong_script_expected_{expected_scripts}_got_{script_info['dominant_script']}",
                    "detected_lang": "en" if script_info["dominant_script"] == "Latn" else "unknown",
                    "script_ratio": round(exp_ratio, 3),
                }
        else:
            exp_ratio = 1.0

        detected_lang = canonical
        if lid_detector is not None and hasattr(lid_detector, "detect_language_detailed"):
            lid_res = lid_detector.detect_language_detailed(text)
            detected_lang = lid_res.get("language", canonical)
            conf = float(lid_res.get("confidence", 0.0))
            # Catch high-confidence language substitution on shared scripts (e.g. hi/bn instead of brx)
            if detected_lang != canonical and conf >= 0.80 and not lid_res.get("ambiguous", False):
                # Allow closely related Devanagari/Arabic pairs only if target is low-resource and script matches
                strict_no_sub = {"brx", "ks", "mr", "as", "bn", "ur", "pa", "gu", "ta", "te", "kn", "ml", "or"}
                if canonical in strict_no_sub:
                    return {
                        "valid": False,
                        "reason": f"language_substitution_expected_{canonical}_detected_{detected_lang}",
                        "detected_lang": detected_lang,
                        "script_ratio": round(exp_ratio, 3),
                    }

        return {"valid": True, "reason": "ok", "detected_lang": detected_lang, "script_ratio": round(exp_ratio, 3)}

    @staticmethod
    def _safe_eval_arithmetic(expr: str) -> Optional[float]:
        """Safely evaluate basic arithmetic expressions via AST (no eval)."""
        ops = {
            ast.Add: op.add,
            ast.Sub: op.sub,
            ast.Mult: op.mul,
            ast.Div: op.truediv,
            ast.Pow: op.pow,
            ast.Mod: op.mod,
            ast.USub: op.neg,
            ast.UAdd: op.pos,
        }

        def _eval(node):
            if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
                return float(node.value)
            if isinstance(node, ast.UnaryOp) and type(node.op) in ops:
                return ops[type(node.op)](_eval(node.operand))
            if isinstance(node, ast.BinOp) and type(node.op) in ops:
                right = _eval(node.right)
                if isinstance(node.op, ast.Div) and right == 0:
                    raise ZeroDivisionError("division by zero")
                return ops[type(node.op)](_eval(node.left), right)
            raise ValueError("unsupported expression")

        try:
            tree = ast.parse(expr.strip(), mode="eval")
            return _eval(tree.body)
        except Exception:
            return None

    @classmethod
    def verify_numerical_and_operator_claims(
        cls, answer_text: str, contexts: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Deterministically verify arithmetic equalities and code comparison operators
        (e.g. '< 86400' vs '<= 86400') against retrieved context.
        """
        ctx_text = "\n".join((c.get("text") or c.get("text_content") or "") for c in contexts)
        unverified_ops: List[str] = []
        math_mismatches: List[str] = []

        # 1. Verify code comparison operators paired with numbers (e.g., "< 86400", "<= 86400")
        for cmp_op, num in re.findall(r"(<=|>=|!=|==|<|>)\s*(\d+(?:\.\d+)?)", answer_text):
            pat = rf"{re.escape(cmp_op)}\s*{re.escape(num)}"
            if not re.search(pat, ctx_text):
                unverified_ops.append(f"{cmp_op} {num}")

        # 2. Verify explicit "A op B = C" arithmetic equations if present
        for lhs, rhs in re.findall(r"(\d+(?:\.\d+)?(?:\s*[+\-*/]\s*\d+(?:\.\d+)?)+)\s*=\s*(\d+(?:\.\d+)?)", answer_text):
            calc = cls._safe_eval_arithmetic(lhs)
            if calc is not None:
                try:
                    if abs(calc - float(rhs)) > max(0.05, 0.01 * abs(calc)):
                        math_mismatches.append(f"{lhs}={rhs} (expected {calc:.4g})")
                except ValueError:
                    pass

        return {
            "verified": not unverified_ops and not math_mismatches,
            "unverified_operators": list(dict.fromkeys(unverified_ops)),
            "math_mismatches": math_mismatches,
        }

    @staticmethod
    def _verify_citation_support(
        norm_ans: str, contexts: List[Dict[str, Any]], valid_pages: set[int]
    ) -> Dict[str, Any]:
        """
        Check that cited pages with explicit Latin identifiers/numbers actually have
        matching identifiers/numbers in that page's retrieved context.
        """
        page_texts: Dict[int, str] = {}
        for c in contexts:
            p = c.get("page", c.get("page_number"))
            if p is not None:
                try:
                    pi = int(p)
                    txt = (c.get("text") or c.get("text_content") or "").lower()
                    page_texts[pi] = f"{page_texts.get(pi, '')}\n{txt}"
                except (ValueError, TypeError):
                    pass

        unsupported: List[int] = []
        supported: List[int] = []
        sentences = re.split(r"(?<=[.!?।\n])\s+", norm_ans)
        cit_re = re.compile(
            r"(?:Pages?|p\.|pp\.|पृष्ठे|पृष्ठम्|पृष्ठ|पेज|पन्ना|पान|પેજ|પૃષ્ઠ|"
            r"পৃষ্ঠা|பக்கம்|பேజీ|పుట|ಪುಟ|പേജ്|ਪੰਨਾ|ਪੇਜ|ପୃଷ୍ଠା|صفحہ)\s*[:#-]?\s*(\d+(?:\s*[,&]\s*\d+)*)",
            re.IGNORECASE,
        )

        for sent in sentences:
            cited_in_sent = []
            for grp in cit_re.findall(sent):
                for p in re.findall(r"\d+", grp):
                    if int(p) in valid_pages:
                        cited_in_sent.append(int(p))
            for p in re.findall(r"\[\s*(\d+)\s*\]", sent):
                if int(p) in valid_pages:
                    cited_in_sent.append(int(p))
            if not cited_in_sent:
                continue

            # Extract technical identifiers / numbers in this claim sentence (excluding page refs)
            sent_clean = cit_re.sub(" ", sent)
            sent_clean = re.sub(r"\[\s*\d+\s*\]", " ", sent_clean)
            anchors = set(re.findall(r"[a-zA-Z_][a-zA-Z0-9_.\-]{2,}|\b\d+(?:\.\d+)*\b", sent_clean.lower()))
            anchors -= {"the", "and", "for", "with", "that", "this", "from", "are", "was", "not", "page"}

            for pg in cited_in_sent:
                ptxt = page_texts.get(pg, "")
                if not anchors or any(a in ptxt for a in anchors):
                    supported.append(pg)
                else:
                    unsupported.append(pg)

        return {
            "supported_citations": sorted(set(supported)),
            "unsupported_citations": sorted(set(unsupported) - set(supported)),
        }

    # ---------- Answer Generation ----------
    async def generate_answer(
        self,
        query: str,
        contexts: List[Dict[str, Any]],
        explicit_lang: str = "en",
        script: str = "Native",
        doc_id: Optional[str] = None,
        lid_detector: Any = None,
    ) -> Dict[str, Any]:
        # Fast in-memory cache lookup (0ms latency & 0 LLM tokens on repeated queries)
        cache_key = hashlib.sha256(
            f"{query.strip().lower()}:{doc_id or ''}:{explicit_lang}:{script}".encode("utf-8")
        ).hexdigest()

        cached_response = self._cache_get(cache_key)
        if cached_response is not None:
            logger.info("[rag] Cache HIT for query (latency=0ms)")
            return cached_response

        refusal_text = get_localized_refusal(explicit_lang, script)
        not_found = {
            "answer": refusal_text,
            "citations": [],
            "detected_lang": explicit_lang,
        }

        inspected_sections = [
            {"page": c.get("page", c.get("page_number")), "section": c.get("section") or ""}
            for c in contexts
        ]

        if not contexts:
            return {
                **not_found,
                "actual_output_language": explicit_lang,
                "translation_status": "not_needed",
                "language_validation_status": "passed",
                "is_truncated": False,
                "inspected_sections": [],
                "token_usage": {"input_tokens": 0, "output_tokens": 0, "llm_calls": 0},
                "timings": {"llm_s": 0.0, "validation_s": 0.0},
            }

        # Gate on relevance score
        max_score = max(float(c.get("score", 0.0) or 0.0) for c in contexts)
        if max_score < settings.MIN_RELEVANCE_SCORE:
            logger.info("[rag] Max retrieval score %.3f < %.3f (not found)", max_score, settings.MIN_RELEVANCE_SCORE)
            return {
                **not_found,
                "actual_output_language": explicit_lang,
                "translation_status": "not_needed",
                "language_validation_status": "passed",
                "is_truncated": False,
                "inspected_sections": inspected_sections,
                "token_usage": {"input_tokens": 0, "output_tokens": 0, "llm_calls": 0},
                "timings": {"llm_s": 0.0, "validation_s": 0.0},
            }

        # Deduplicate retrieved contexts
        contexts = self._dedupe_contexts(contexts)

        # Budget document context to keep prompt lean and latency minimal
        per_cap = max(settings.MIN_CHUNK_CHARS, settings.CTX_CHAR_BUDGET // max(1, len(contexts)))
        blocks: List[str] = []
        total_chars = 0

        for c in contexts:
            page = c.get("page", c.get("page_number", "N/A"))
            section = c.get("section", "")
            raw_text = c.get("text", "") or c.get("text_content", "") or ""
            text = re.sub(r"[ \t]+", " ", raw_text).strip()
            text = re.sub(r"\n{2,}", "\n", text)

            remaining = settings.CTX_CHAR_BUDGET - total_chars
            if remaining <= 120:
                break

            is_ocr_chunk = "[IMAGE_OCR_TEXT]" in text
            chunk_cap = max(per_cap, 4000) if is_ocr_chunk else per_cap
            allowed = min(chunk_cap, remaining if not is_ocr_chunk else max(remaining, 4000))
            text = self._truncate_at_sentence(text, allowed)
            total_chars += len(text)
            header = f"[Page {page}" + (f" | Section: {section}]" if section else "]")
            blocks.append(f"{header}\n{text}")

        formatted_context = "\n---\n".join(blocks)

        # Resolve target language and script instructions
        lang_code = (explicit_lang or "en").strip().lower()
        if lang_code in ("auto", ""):
            lang_code = "en"

        answer_language = LANGUAGE_NAMES.get(lang_code, lang_code.capitalize())

        if lang_code == "en":
            script_instruction = "Write in standard English using Latin script."
        elif script == "Latin":
            script_instruction = (
                f"Write in {answer_language} using Latin/Roman script (Romanized {answer_language}). "
                f"The user queried in Romanized {answer_language}. Your answer MUST be Romanized {answer_language}. "
                "Do NOT write in native script. Do NOT translate into English. "
                "Use natural, phonetically accurate Romanized spelling."
            )
        else:
            if lang_code == "ml":
                script_instruction = (
                    "CRITICAL SCRIPT & LANGUAGE REQUIREMENT: You MUST answer ENTIRELY in Malayalam using MALAYALAM script (മലയാള ലിപി). "
                    "Do NOT switch to English. Do NOT use Latin script. Formulate the entire explanation in natural Malayalam."
                )
            elif lang_code == "ta":
                script_instruction = (
                    "CRITICAL SCRIPT RULE: Write in Tamil using TAMIL script (தமிழ் அரிச்சுவடி). "
                    "Do NOT switch to English or Latin script."
                )
            elif lang_code == "te":
                script_instruction = (
                    "CRITICAL SCRIPT RULE: Write in Telugu using TELUGU script (తెలుగు లిపి). "
                    "Do NOT switch to English or Latin script."
                )
            elif lang_code == "kn":
                script_instruction = (
                    "CRITICAL SCRIPT RULE: Write in Kannada using KANNADA script (ಕನ್ನಡ ಲಿಪಿ). "
                    "Do NOT switch to English or Latin script."
                )
            elif lang_code == "bn":
                script_instruction = (
                    "CRITICAL SCRIPT RULE: Write in Bengali using BENGALI script (বাংলা লিপি). "
                    "Do NOT switch to English or Latin script."
                )
            elif lang_code == "as":
                script_instruction = (
                    "CRITICAL SCRIPT RULE: Write in Assamese using ASSAMESE script (অসমীয়া লিপি). "
                    "Do NOT switch to English or Bengali substitution."
                )
            elif lang_code == "gu":
                script_instruction = (
                    "CRITICAL SCRIPT RULE: Write in Gujarati using GUJARATI script (ગુજરાતી લિપિ). "
                    "Do NOT switch to English or Latin script."
                )
            elif lang_code == "pa":
                script_instruction = (
                    "CRITICAL SCRIPT RULE: Write in Punjabi using GURMUKHI script (ਗੁਰਮੁਖੀ ਲਿਪੀ). "
                    "Do NOT switch to English or Shahmukhi script."
                )
            elif lang_code == "or":
                script_instruction = (
                    "CRITICAL SCRIPT RULE: Write in Odia using ODIA script (ଓଡ଼ିଆ ଲିପି). "
                    "Do NOT switch to English or Latin script."
                )
            elif lang_code == "mr":
                script_instruction = (
                    "CRITICAL SCRIPT RULE: Write in Marathi using DEVANAGARI script (मराठी देवनागरी). "
                    "Do NOT switch to standard Hindi or English."
                )
            elif lang_code == "hi":
                script_instruction = (
                    "CRITICAL SCRIPT RULE: Write in Hindi using DEVANAGARI script (हिन्दी देवनागरी). "
                    "Do NOT switch to English or Latin script."
                )
            elif lang_code == "brx":
                script_instruction = (
                    "CRITICAL SCRIPT RULE: Write in Bodo using DEVANAGARI script (बड़ो देवनागरी). "
                    "Do NOT use Bengali, Assamese, or Latin script under any circumstances."
                )
            elif lang_code == "doi":
                script_instruction = (
                    "CRITICAL SCRIPT RULE: Write in Dogri using DEVANAGARI script (डोगरी देवनागरी). "
                    "Do NOT substitute standard Hindi; use authentic Dogri vocabulary and verb endings."
                )
            elif lang_code in ("gom", "kok"):
                script_instruction = (
                    "CRITICAL SCRIPT RULE: Write in Konkani using DEVANAGARI script (कोंकणी देवनागरी). Use authentic Konkani vocabulary."
                )
            elif lang_code == "sa":
                script_instruction = (
                    "CRITICAL SCRIPT RULE: Write in Sanskrit using DEVANAGARI script (संस्कृत देवनागरी) with correct grammatical vibhakti and sandhi."
                )
            elif lang_code == "mai":
                script_instruction = (
                    "CRITICAL SCRIPT RULE: Write in Maithili using DEVANAGARI script (मैथिली देवनागरी). Use authentic Maithili expressions."
                )
            elif lang_code == "ne":
                script_instruction = (
                    "CRITICAL SCRIPT RULE: Write in Nepali using DEVANAGARI script (नेपाली देवनागरी). Do not switch to English."
                )
            elif lang_code == "sat":
                script_instruction = (
                    "CRITICAL SCRIPT RULE: Write the entire answer in Santali using OL CHIKI script (ᱚᱞ ᱪᱤᱠᱤ). "
                    "Use only valid Ol Chiki characters. Do not use Devanagari, Latin, or Bengali script."
                )
            elif lang_code == "mni":
                script_instruction = (
                    "CRITICAL SCRIPT RULE: Write the entire answer in Manipuri using MEITEI MAYEK script (ꯃꯤꯇꯩ ꯃꯌꯦꯛ). "
                    "Use only valid Meitei Mayek characters. Do not use Bengali or Latin script."
                )
            elif lang_code in ("ur", "ks", "sd"):
                script_instruction = (
                    f"CRITICAL SCRIPT RULE: Write in {answer_language} using PERSO-ARABIC (Nastaliq) script. "
                    "Do NOT use Devanagari or Latin script."
                )
            else:
                script_instruction = (
                    f"Write in {answer_language} using its official native writing script. "
                    "Do not switch to English or Romanized spelling."
                )

        # Grounded, token-efficient system prompt with precise reasoning rules
        system_prompt = (
            "You are a document-grounded multilingual QA assistant. Answer using ONLY <DOCUMENT_CONTEXT>.\n"
            "Do not invent facts, analogies, columns, or page numbers.\n"
            f"If the context is completely unrelated to the question, reply ONLY with: '{refusal_text}'\n"
            "Cite exact supporting pages inline as [Page X]. Preserve technical identifiers, code, numbers, and formulas.\n"
            f"Target Language: {answer_language} | Script: {script}.\n"
            f"{script_instruction}\n\n"
            "RULES:\n"
            "1. Multi-part/enumeration: address every item/option individually with all relevant details.\n"
            "2. Distinguish transliteration vs semantic translation, and architectural layers (client vs server runtime vs disk/DB).\n"
            "3. Distinguish complementary components vs contradictions; never claim 'no discrepancy' or 'exact match' unless both expressions/operators are literally visible in <DOCUMENT_CONTEXT>.\n"
            "4. Absence & False-Premise: if a queried section/page is in context and shows an item/example is absent or contradicts the question's premise (e.g. 'apart from dropdown', 'does Section 8.7 show Tamil example X?'), NEVER output the refusal above—describe what the retrieved section actually shows, state clearly that the queried example/claim is absent there, and cite [Page X].\n"
            "5. Table Row-Column Alignment: when reading [TABLE] data, match each row's exact code/label to its own column value; never swap codes across rows.\n"
            "6. Grounded Inventory: never invent aggregate categories (e.g. 'Other Indian languages') or claim a list is exhaustive from partial context; every enumerated item/category must carry a [Page X] pointer from <DOCUMENT_CONTEXT>, else state 'not specified in the report'.\n"
            "7. Be concise and factual; no preamble or filler."
        )

        user_prompt = f"<DOCUMENT_CONTEXT>\n{formatted_context}\n</DOCUMENT_CONTEXT>\n\nQUESTION: {query}"

        # Adjust max completion tokens based on script requirements and query complexity
        is_enumerative = bool(
            re.search(
                r"\b(?:list|steps|difference|compare|all|options|which|explain|फरक|अंतर|तुलना|सूची)\b",
                query,
                re.IGNORECASE,
            )
        )
        max_tokens = (
            settings.MAX_COMPLETION_TOKENS_EXPANDED
            if lang_code in ("sat", "kok", "gom", "mni", "brx", "doi", "sa", "ur", "ks") or is_enumerative
            else settings.MAX_COMPLETION_TOKENS
        )

        total_in_tok = 0
        total_out_tok = 0
        llm_calls = 0
        finish_reason = "stop"
        t_llm0 = time.perf_counter()

        try:
            raw, tok_info = await self._call_llm(
                [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                max_tokens=max_tokens,
            )
            llm_calls += 1
            total_in_tok += tok_info["input_tokens"]
            total_out_tok += tok_info["output_tokens"]
            finish_reason = tok_info.get("finish_reason", "stop")
        except Exception as e:
            logger.error("[rag] LLM call failed: %s", e)
            return {
                "answer": f"LLM generation error: {str(e)}",
                "citations": [],
                "detected_lang": lang_code,
                "actual_output_language": lang_code,
                "translation_status": "failed",
                "language_validation_status": "failed",
                "is_truncated": False,
                "inspected_sections": inspected_sections,
                "token_usage": {"input_tokens": total_in_tok, "output_tokens": total_out_tok, "llm_calls": llm_calls},
                "timings": {"llm_s": round(time.perf_counter() - t_llm0, 4), "validation_s": 0.0},
            }

        raw_len = len(raw.strip())
        answer_text = self._clean_repetition_loops(raw.strip())
        answer_text = re.sub(r"</?ANSWER>", "", answer_text, flags=re.IGNORECASE).strip()

        # R-04: Output-length guard & single retry when truncated (e.g. high-fertility low-resource scripts)
        if finish_reason == "length":
            logger.warning("[rag] Output truncated (finish_reason=length) for lang=%s; retrying once with higher token budget.", lang_code)
            expanded_cap = min(1600, max_tokens + 500)
            try:
                raw_t, tok_t = await self._call_llm(
                    [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt + "\n\n(Be concise so the complete answer fits cleanly within the token limit.)"},
                    ],
                    max_tokens=expanded_cap,
                )
                llm_calls += 1
                total_in_tok += tok_t["input_tokens"]
                total_out_tok += tok_t["output_tokens"]
                finish_reason = tok_t.get("finish_reason", "stop")
                cand_t = self._clean_repetition_loops(re.sub(r"</?ANSWER>", "", raw_t.strip(), flags=re.IGNORECASE).strip())
                if cand_t:
                    answer_text = cand_t
                    raw_len = len(raw_t.strip())
            except Exception as trunc_err:
                logger.warning("[rag] Truncation retry failed: %s", trunc_err)

        refusal_markers = {
            "information not found", "not found in the uploaded", "not located",
            "তথ্য পাওয়া যায়নি", "जानकारी नहीं मिली", "माहिती आढळली नाही",
            "માહિતી મળી નથી", "ਜਾਣਕਾਰੀ ਨਹੀਂ ਮਿਲੀ", "ସୂଚନା ମିଳିଲା ନାହିଁ",
            "தகவல் காணப்படவில்லை", "సమాచారం కనుగొనబడలేదు", "ಮಾಹಿತಿ ಕಂಡುಬಂದಿಲ್ಲ",
            "വിവരങ്ങൾ ലഭ്യമല്ല", "معلومات نہیں مل سکیں", "मोनाखै", "लब्भी",
        }
        refusal_markers.update(v.lower() for v in LOCALIZED_REFUSALS.values())
        refusal_markers.update(v.lower() for v in ROMANIZED_REFUSALS.values())

        def _is_refusal(txt: str) -> bool:
            tl = txt.lower()
            return any(m in tl for m in refusal_markers)

        t_val0 = time.perf_counter()
        translation_status = "native_llm"
        validation_status = "passed"
        actual_output_lang = lang_code

        if not _is_refusal(answer_text):
            val_res = self._validate_response_language(
                answer_text,
                target_lang=lang_code,
                target_script=script,
                lid_detector=lid_detector,
                raw_len=raw_len,
            )
            actual_output_lang = val_res.get("detected_lang", lang_code)
            if not val_res["valid"]:
                logger.warning(
                    "[rag] Language validation failed (%s) for target=%s/%s; attempting single controlled retry.",
                    val_res["reason"], lang_code, script,
                )
                retry_msg = (
                    f"CORRECTION REQUIRED: Your previous output failed validation ({val_res['reason']}). "
                    f"Rewrite the grounded answer STRICTLY in {answer_language} ({script} script) without repetition loops, "
                    "preserving [Page X] citations. Do NOT introduce any new facts, sections, or page numbers outside <DOCUMENT_CONTEXT>."
                )
                try:
                    raw2, tok2 = await self._call_llm(
                        [
                            {"role": "system", "content": system_prompt},
                            {"role": "user", "content": user_prompt},
                            {"role": "assistant", "content": answer_text[:300]},
                            {"role": "user", "content": retry_msg},
                        ],
                        max_tokens=max_tokens,
                    )
                    llm_calls += 1
                    total_in_tok += tok2["input_tokens"]
                    total_out_tok += tok2["output_tokens"]
                    cand2 = self._clean_repetition_loops(re.sub(r"</?ANSWER>", "", raw2.strip(), flags=re.IGNORECASE).strip())
                    val2 = self._validate_response_language(
                        cand2, target_lang=lang_code, target_script=script, lid_detector=lid_detector, raw_len=len(raw2.strip())
                    )
                    if val2["valid"]:
                        answer_text = cand2
                        actual_output_lang = val2.get("detected_lang", lang_code)
                        translation_status = "corrected_retry"
                        validation_status = "corrected"
                    else:
                        if cand2 and len(cand2) > len(answer_text):
                            answer_text = cand2
                        actual_output_lang = val2.get("detected_lang", actual_output_lang)
                        translation_status = "validation_failed"
                        validation_status = f"failed:{val2['reason']}"
                except Exception as retry_err:
                    logger.warning("[rag] Controlled retry failed: %s", retry_err)
                    translation_status = "validation_failed"
                    validation_status = f"failed:{val_res['reason']}"

        validation_s = round(time.perf_counter() - t_val0, 4)
        llm_s = round(time.perf_counter() - t_llm0 - validation_s, 4)

        is_truncated = finish_reason == "length"

        if _is_refusal(answer_text):
            if "information not found" in answer_text.lower() and lang_code != "en":
                answer_text = refusal_text

            result = {
                "answer": answer_text,
                "citations": [],
                "detected_lang": lang_code,
                "actual_output_language": lang_code,
                "translation_status": translation_status,
                "language_validation_status": validation_status,
                "is_truncated": is_truncated,
                "inspected_sections": inspected_sections,
                "token_usage": {"input_tokens": total_in_tok, "output_tokens": total_out_tok, "llm_calls": llm_calls},
                "timings": {"llm_s": max(0.0, llm_s), "validation_s": validation_s},
            }
            self._cache_put(cache_key, result)
            return result

        # Identify valid pages from the retrieved context
        valid_pages = set()
        for c in contexts:
            p = c.get("page", c.get("page_number"))
            if p is not None:
                try:
                    valid_pages.add(int(p))
                except (ValueError, TypeError):
                    pass

        # Normalize Indic digits in answer text before regex matching
        norm_ans = normalize_indic_digits(answer_text)

        # Extract and verify citations present in the answer
        inline_citations = set()
        # 1. Match [Page X], [Pages X, Y], (Page X), [p. X], [पृष्ठ X], [પેજ X], [पृष्ठे X], etc.
        citation_pattern = (
            r"(?:Pages?|p\.|pp\.|पृष्ठे|पृष्ठम्|पृष्ठ|पेज|पन्ना|पान|પેજ|પૃષ્ઠ|"
            r"পৃষ্ঠা|பக்கம்|பேజీ|పుట|ಪುಟ|പേജ്|ਪੰਨਾ|ਪੇਜ|ପୃଷ୍ଠା|صفحہ)\s*[:#-]?\s*(\d+(?:\s*[,&]\s*\d+)*)"
        )
        for match_group in re.findall(citation_pattern, norm_ans, re.IGNORECASE):
            for p in re.findall(r"\d+", match_group):
                try:
                    page_num = int(p)
                    if page_num in valid_pages:
                        inline_citations.add(page_num)
                except ValueError:
                    pass

        # 2. Match bracketed numbers [X] if they match a valid page
        for p in re.findall(r"\[\s*(\d+)\s*\]", norm_ans):
            try:
                page_num = int(p)
                if page_num in valid_pages:
                    inline_citations.add(page_num)
            except ValueError:
                pass

        # Precise citation fallback: if model did not emit inline citation, only cite top-1 context page (never dump all valid pages)
        if inline_citations:
            final_citations = sorted(list(inline_citations))
        elif contexts:
            top_p = contexts[0].get("page", contexts[0].get("page_number"))
            try:
                final_citations = [int(top_p)] if int(top_p) in valid_pages else sorted(list(valid_pages))[:1]
            except (ValueError, TypeError):
                final_citations = sorted(list(valid_pages))[:1]
        else:
            final_citations = []

        citation_support = self._verify_citation_support(norm_ans, contexts, valid_pages)
        if citation_support["unsupported_citations"]:
            if citation_support["supported_citations"]:
                # Drop unsupported pointers when verified supporting pointers exist (D-05)
                final_citations = [p for p in final_citations if p not in set(citation_support["unsupported_citations"])]
                if not final_citations:
                    final_citations = list(citation_support["supported_citations"])
            elif inline_citations and llm_calls == 1:
                # All inline citations were unsupported: trigger one citation-regeneration retry
                logger.warning("[rag] All inline citations unsupported (%s); attempting single citation retry.", citation_support["unsupported_citations"])
                cite_retry_msg = (
                    f"CITATION CORRECTION: Your previous citations ({citation_support['unsupported_citations']}) did not match the claims on those pages. "
                    f"Rewrite the answer strictly in {answer_language} ({script} script) and cite ONLY the exact [Page X] in <DOCUMENT_CONTEXT> that holds each claim."
                )
                try:
                    raw_c, tok_c = await self._call_llm(
                        [
                            {"role": "system", "content": system_prompt},
                            {"role": "user", "content": user_prompt},
                            {"role": "assistant", "content": answer_text[:300]},
                            {"role": "user", "content": cite_retry_msg},
                        ],
                        max_tokens=max_tokens,
                    )
                    llm_calls += 1
                    total_in_tok += tok_c["input_tokens"]
                    total_out_tok += tok_c["output_tokens"]
                    cand_c = self._clean_repetition_loops(re.sub(r"</?ANSWER>", "", raw_c.strip(), flags=re.IGNORECASE).strip())
                    if cand_c and not _is_refusal(cand_c):
                        norm_c = normalize_indic_digits(cand_c)
                        re_cites = set()
                        for mg in re.findall(citation_pattern, norm_c, re.IGNORECASE):
                            for p in re.findall(r"\d+", mg):
                                if int(p) in valid_pages:
                                    re_cites.add(int(p))
                        for p in re.findall(r"\[\s*(\d+)\s*\]", norm_c):
                            if int(p) in valid_pages:
                                re_cites.add(int(p))
                        re_sup = self._verify_citation_support(norm_c, contexts, valid_pages)
                        answer_text = cand_c
                        norm_ans = norm_c
                        citation_support = re_sup
                        if re_sup["supported_citations"]:
                            final_citations = list(re_sup["supported_citations"])
                        elif re_cites and not re_sup["unsupported_citations"]:
                            final_citations = sorted(re_cites)
                        else:
                            final_citations = []
                    else:
                        final_citations = []
                except Exception as cite_err:
                    logger.warning("[rag] Citation retry failed: %s", cite_err)
                    final_citations = []
            else:
                final_citations = []

        num_op_check = self.verify_numerical_and_operator_claims(norm_ans, contexts)

        result = {
            "answer": answer_text,
            "citations": final_citations,
            "detected_lang": lang_code,
            "actual_output_language": actual_output_lang,
            "translation_status": translation_status,
            "language_validation_status": validation_status,
            "is_truncated": is_truncated,
            "inspected_sections": inspected_sections,
            "citation_support": citation_support,
            "numerical_operator_check": num_op_check,
            "token_usage": {"input_tokens": total_in_tok, "output_tokens": total_out_tok, "llm_calls": llm_calls},
            "timings": {"llm_s": max(0.0, llm_s), "validation_s": validation_s},
        }

        self._cache_put(cache_key, result)
        return result
