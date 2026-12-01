# services/rag_pipeline.py
import asyncio
import hashlib
import logging
import re
import time
from typing import List, Dict, Any, Optional

from groq import AsyncGroq, RateLimitError, APIConnectionError
from config import settings
from services.vector_db import normalize_indic_digits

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
    def __init__(self):
        self.groq_client = AsyncGroq(api_key=settings.GROQ_API_KEY)
        self.active_model = settings.LLM_MODEL
        self._response_cache: Dict[str, Dict[str, Any]] = {}

    # ---------- LLM Execution ----------
    async def _call_llm(
        self,
        messages: List[Dict[str, str]],
        max_tokens: int = 450,
    ) -> str:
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

                logger.info(
                    "[rag] LLM response: model=%s elapsed=%.2fs finish_reason=%s len=%s",
                    self.active_model,
                    elapsed,
                    finish_reason,
                    len(content) if isinstance(content, str) else 0,
                )

                if refusal:
                    raise RuntimeError("The language model refused to generate an answer.")

                if not isinstance(content, str) or not content.strip():
                    raise RuntimeError(f"The language model returned empty content (finish_reason={finish_reason}).")

                return content.strip()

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
        """Detect and eliminate degenerate line and intra-line repetition loops from LLM output."""
        if not text:
            return text
        # 1. Collapse intra-line character/syllable/phrase loops (e.g. ہٙنٛہٙنٛہٙنٛ...)
        text = re.sub(r"(.{2,15}?)\1{3,}", r"\1", text)
        # 2. Collapse repeated lines
        lines = [ln.strip() for ln in text.split("\n") if ln.strip()]
        if len(lines) < 3:
            return text
        seen = {}
        cleaned = []
        for ln in lines:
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
        return self._response_cache.get(key)

    def _cache_put(self, key: str, val: Dict[str, Any]):
        if len(self._response_cache) >= settings.CACHE_MAX:
            # Evict oldest entry
            self._response_cache.pop(next(iter(self._response_cache)))
        self._response_cache[key] = val

    # ---------- Answer Generation ----------
    async def generate_answer(
        self,
        query: str,
        contexts: List[Dict[str, Any]],
        explicit_lang: str = "en",
        script: str = "Native",
        doc_id: Optional[str] = None,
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

        if not contexts:
            return not_found

        # Gate on relevance score
        max_score = max(float(c.get("score", 0.0) or 0.0) for c in contexts)
        if max_score < settings.MIN_RELEVANCE_SCORE:
            logger.info("[rag] Max retrieval score %.3f < %.3f (not found)", max_score, settings.MIN_RELEVANCE_SCORE)
            return not_found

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

            allowed = min(per_cap, remaining)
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
            "You are a document-grounded multilingual question-answering assistant.\n"
            "Answer the user's question using ONLY the supplied document context.\n"
            "Do not assume or invent facts outside the provided context.\n"
            f"If the answer cannot be answered from the context, respond clearly with: '{refusal_text}'\n"
            "For comparison or enumeration questions, include all relevant details from the context.\n"
            "Preserve technical terms, names, numbers, identifiers, and formulas accurately.\n"
            "Mention the source page number as [Page X] for every important factual claim. Cite ONLY the exact page where that claim appears in the context.\n"
            "Do not invent page numbers.\n"
            f"Target Language: {answer_language}.\n"
            f"Writing Script: {script}.\n"
            f"{script_instruction}\n\n"
            "FACTUAL RIGOR & REASONING RULES:\n"
            "1. When multiple items or options are asked (e.g. (a), (b), (c)...), systematically analyze EACH item individually against the document context.\n"
            "2. Distinguish phonetic transliteration (script adaptation of loanwords or names) from semantic translation.\n"
            "3. Distinguish architectural layers described in the document (e.g. client/browser vs. server runtime vs. disk/database persistence).\n"
            "4. When technical algorithms, protocols, or data structures are mentioned in the context, cite their specific documented names and identifiers.\n"
            "5. Analyze whether components are described as complementary or integrated before assuming or stating contradictions.\n"
            "6. Answer every part of multi-part questions thoroughly using the provided context.\n"
            "7. Strict Negative Grounding & Anti-Hallucination Rule: Rely ONLY on stated facts in the context. Do NOT invent analogies, metaphors, real-world examples, or unmentioned technical fields/platforms (e.g., do not invent newspaper analogies or extra database columns). If an attribute is not documented, state that it is not documented.\n"
            f"8. Absence & Verification Questions: When a question asks about a specific section or whether a language, feature, or example appears in the document (e.g. 'apart from the dropdown', 'does Section X show Y?'), and the relevant section/page IS present in the context, NEVER output '{refusal_text}'. Instead, describe what the retrieved section/page actually contains and state clearly if the requested item/example is not documented there, citing [Page X]. Only output '{refusal_text}' if the retrieved context is completely unrelated to the question.\n\n"
            "QUALITY REQUIREMENTS:\n"
            "- Be concise, direct, and factual. Avoid conversational preamble or repetitive filler.\n"
            "- If you cannot reliably formulate the answer in the requested language/script, "
            "do not fabricate gibberish text; report that a reliable answer could not be generated."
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

        try:
            raw = await self._call_llm(
                [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                max_tokens=max_tokens,
            )
        except Exception as e:
            logger.error("[rag] LLM call failed: %s", e)
            return {
                "answer": f"LLM generation error: {str(e)}",
                "citations": [],
                "detected_lang": lang_code,
            }

        answer_text = raw.strip()
        answer_text = self._clean_repetition_loops(answer_text)
        # Clean any stray XML tags
        answer_text = re.sub(r"</?ANSWER>", "", answer_text, flags=re.IGNORECASE).strip()

        refusal_markers = {
            "information not found", "not found in the uploaded", "not located",
            "তথ্য পাওয়া যায়নি", "जानकारी नहीं मिली", "माहिती आढळली नाही",
            "માહિતી મળી નથી", "ਜਾਣਕਾਰੀ ਨਹੀਂ ਮਿਲੀ", "ସୂଚନା ମିଳିଲା ନାହିଁ",
            "தகவல் காணப்படவில்லை", "సమాచారం కనుగొనబడలేదు", "ಮಾಹಿತಿ ಕಂಡುಬಂದಿಲ್ಲ",
            "വിവരങ്ങൾ ലഭ്യമല്ല", "معلومات نہیں مل سکیں", "मोनाखै", "लब्भी",
        }
        refusal_markers.update(v.lower() for v in LOCALIZED_REFUSALS.values())
        refusal_markers.update(v.lower() for v in ROMANIZED_REFUSALS.values())
        if any(m in answer_text.lower() for m in refusal_markers):
            # If the LLM returned English refusal for a non-English query, replace with authentic native refusal
            if "information not found" in answer_text.lower() and lang_code != "en":
                answer_text = refusal_text

            result = {
                "answer": answer_text,
                "citations": [],
                "detected_lang": lang_code,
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

        result = {
            "answer": answer_text,
            "citations": final_citations,
            "detected_lang": lang_code,
        }

        self._cache_put(cache_key, result)
        return result
