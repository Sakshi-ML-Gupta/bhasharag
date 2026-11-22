# services/rag_pipeline.py
from openai import AsyncOpenAI
from groq import AsyncGroq, RateLimitError
from config import settings
from typing import List, Dict, Any, Optional
import asyncio
import hashlib
import re
from groq import APIConnectionError
import time
import logging

logger = logging.getLogger(__name__)

# ---- Tunables ----
CTX_CHAR_BUDGET       = 4400
MIN_PER_CHUNK_CHARS   = 650
MIN_RELEVANCE_SCORE   = 0.30      # below this, refuse to call LLM
DEDUPE_JACCARD        = 0.85
CACHE_MAX             = 512


class GroundedRAGEngine:
    from openai import AsyncOpenAI

class GroundedRAGEngine:
    def __init__(self):
        # Point to local Ollama service (compatible with OpenAI API format)
        self.groq_client = AsyncGroq(api_key=settings.GROQ_API_KEY)

        self.active_model = settings.LLM_MODEL

        self._response_cache = {}
    # ---------- LLM ----------
    async def _call_llm(
        self,
        messages: List[Dict[str, str]],
        max_tokens: int = 700
    ) -> str:

        delays = [1.0, 2.5]

        for attempt in range(len(delays) + 1):
            try:
                t0 = time.perf_counter()

                resp = await self.groq_client.chat.completions.create(
                    model=self.active_model,
                    messages=messages,
                    temperature=0.0,
                    max_tokens=max_tokens,
                    reasoning_effort="low",
                )               

                elapsed = time.perf_counter() - t0

                if not resp.choices:
                    raise RuntimeError(
                        "The LLM returned no completion choices."
                    )

                choice = resp.choices[0]
                message = choice.message

                content = message.content
                refusal = getattr(message, "refusal", None)
                finish_reason = choice.finish_reason

                completion_tokens = (
                    resp.usage.completion_tokens
                    if resp.usage else None
                )
                usage_details = (
                    resp.usage.model_dump()
                    if resp.usage and hasattr(resp.usage, "model_dump")
                    else str(resp.usage)
                )

                logger.warning(
                    "[rag] FULL TOKEN USAGE: %s",
                    usage_details
                )
                logger.info(
                    "[rag] LLM response: model=%s elapsed=%.2fs "
                    "finish_reason=%s content_type=%s content_length=%s "
                    "refusal_present=%s completion_tokens=%s",
                    self.active_model,
                    elapsed,
                    finish_reason,
                    type(content).__name__,
                    len(content) if isinstance(content, str) else "N/A",
                    bool(refusal),
                    completion_tokens,
                )

                if refusal:
                    raise RuntimeError(
                        "The language model refused to generate an answer."
                    )

                if finish_reason == "length":
                     raise RuntimeError(
                        "Groq response reached the output token limit. "
                        "The incomplete response was not returned."
                 )

                if not isinstance(content, str) or not content.strip():
                    raise RuntimeError(
                        f"The language model returned empty content. "
                        f"finish_reason={finish_reason}"
                    )

                return content.strip()

            except RateLimitError as e:
                err = str(e).lower()

                if "tokens per day" in err or "tpd" in err:
                    raise RuntimeError(
                        "Groq daily token quota exhausted."
                    ) from e

                if attempt == len(delays):
                    raise RuntimeError(
                        "Groq rate limit exceeded after retries."
                    ) from e

                wait = delays[attempt]
                logger.warning(
                    "[rag] Groq rate limited. Retrying in %s seconds.",
                     wait
                )
                await asyncio.sleep(wait)

            except APIConnectionError as e:
                logger.exception("[rag] Groq connection failed.")
                raise RuntimeError(
                    "Groq API is unreachable. Please try again later."
                ) from e

        raise RuntimeError(
            "Groq request failed after all retry attempts."
        )


    # ---------- helpers ----------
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
    def _dedupe_contexts(contexts: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        out: List[Dict[str, Any]] = []
        for c in contexts:
            if all(GroundedRAGEngine._jaccard(c.get("text", ""), d.get("text", "")) < DEDUPE_JACCARD for d in out):
                out.append(c)
        return out

    def _cache_get(self, key: str):
        return self._response_cache.get(key)

    def _cache_put(self, key: str, val: Dict[str, Any]):
        if len(self._response_cache) >= CACHE_MAX:
            self._response_cache.pop(next(iter(self._response_cache)))
        self._response_cache[key] = val

    # ---------- generate ----------
    async def generate_answer(
        self,
        query: str,
        contexts: List[Dict[str, Any]],
        explicit_lang: str = "auto",
        target_lang: Optional[str] = None,
    ) -> Dict[str, Any]:
        not_found = {
            "answer": "Information not found in the uploaded document.",
            "citations": [],
            "detected_lang": "en",
        }

        if not contexts:
            return not_found

        # Force it past the relevance gate for the demo
        # (Sometimes the embedding score is low even if the text is right)
        if max(float(c.get("score", 0.0)) for c in contexts) < 0.1:
            return not_found

        contexts = self._dedupe_contexts(contexts)

        per_cap = max(MIN_PER_CHUNK_CHARS, CTX_CHAR_BUDGET // len(contexts))
        blocks: List[str] = []
        total = 0
        for c in contexts:
            page = c.get("page", "N/A")
            section = c.get("section", "")
            text = re.sub(r"[ \t]+", " ", c.get("text", "")).strip()
            text = re.sub(r"\n{2,}", "\n", text)
            remaining = CTX_CHAR_BUDGET - total
            if remaining <= 120:
                break
            allowed = min(per_cap, remaining)
            text = self._truncate_at_sentence(text, allowed)
            total += len(text)
            header = f"[P{page}" + (f"|{section}]" if section else "]")
            blocks.append(f"{header}\n{text}")

        formatted_context = "\n---\n".join(blocks)

        # Super aggressive prompt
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
        "Write a short, complete, meaningful answer to the question.\n"
        "Do not repeat words, phrases, sentences, or characters.\n"
        "Never generate filler text or meaningless repeated characters.\n"
        "Use only language and vocabulary you can generate correctly.\n"
        "If you cannot reliably express the answer in the requested language "
        "and script, do not fabricate text. Clearly report that a reliable "
        "answer in that language could not be generated.\n"
        )
        
        if explicit_lang not in ("auto", "", None):
             system_prompt += f"\nWrite your final answer in the '{explicit_lang}' language."

        user_prompt = f"Context:\n{formatted_context}\n\nQuestion: {query}"

        # Give it enough tokens to write a full paragraph
        max_tokens = 500

        try:
            raw = await self._call_llm(
                [{"role": "system", "content": system_prompt},
                 {"role": "user", "content": user_prompt}],
                max_tokens=max_tokens,
            )
        except Exception as e:
            logger.error(f"LLM call failed: {e}")
            return {"answer": f"LLM service error: {e}", "citations": [], "detected_lang": "en"}

        answer_text = raw.strip()
        
        # Remove any weird XML tags the LLM might hallucinate
        answer_text = re.sub(r"</?ANSWER>", "", answer_text, flags=re.IGNORECASE).strip()

        # --- ULTIMATE FALLBACK ---
                # Reject empty answers.
        if not answer_text:
            raise RuntimeError(
                "The language model generated an empty answer."
            )

        # Preserve the model's not-found response.
        if "information not found" in answer_text.lower():
            return {
                "answer": answer_text,
                "citations": [],
                "detected_lang": explicit_lang,
            }

        # Identify pages supported by retrieved contexts.
        valid_pages = {
            int(c["page"])
            for c in contexts
            if c.get("page") is not None
            and str(c["page"]).isdigit()
        }

        # Extract only page references supported by retrieved contexts.
        inline_pages = {
            int(p)
            for p in re.findall(
                r"(?:page|p\.)\s*(\d+)",
                answer_text,
                re.IGNORECASE
            )
            if int(p) in valid_pages
        }

        return {
            "answer": answer_text,
            "citations": sorted(list(inline_pages)),
            "detected_lang": explicit_lang,
        }    
        def _clean_inline(text: str) -> str:
            text = re.sub(r"\[{2,}.*?\]{2,}", "", text)
            return re.sub(
                r"\[Page\s+(\d+)\]",
                lambda m: m.group(0) if int(m.group(1)) in valid_pages else "",
                text,    
            )

        result = {
            "answer": _clean_inline(answer_text),
            "citations": citations,
            "detected_lang": detected_lang,
        }
        self._cache_put(cache_key, result)
        return result