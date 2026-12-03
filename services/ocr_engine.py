# services/ocr_engine.py
import asyncio
import hashlib
import os
import re
import tempfile
from io import BytesIO
from pathlib import Path
from typing import List, Dict, Any

import fitz  # PyMuPDF
import pdfplumber
from datalab_sdk import AsyncDatalabClient, ConvertOptions
from dotenv import load_dotenv
from config import settings

load_dotenv()

OCR_TEXT_SPARSE_THRESHOLD = 200
OCR_IMAGE_AREA_FULL       = 0.50   # full-page OCR if image covers ≥50%
OCR_IMAGE_AREA_REGION     = 0.10   # region OCR for any image ≥10% of page
OCR_RENDER_DPI            = 200
OCR_REGION_DPI            = 300
OCR_CONCURRENCY           = 4
OCR_TIMEOUT_SEC           = 120
OCR_CACHE_DIR             = Path(os.getenv("OCR_CACHE_DIR", Path.home() / ".intellidocs_ocr_cache"))


class DocumentProcessor:
    _client = None

    @classmethod
    async def _get_client(cls):
        if cls._client is None:
            api_key = os.getenv("DATALAB_API_KEY") or getattr(settings, "DATALAB_API_KEY", None)
            if not api_key:
                raise ValueError(
                    "DATALAB_API_KEY not set. Add it to .env or environment."
                )
            cls._client = AsyncDatalabClient(api_key=api_key)
        return cls._client

    # ---------- cache ----------
    @staticmethod
    def _cache_key(img_bytes: bytes, tag: str) -> str:
        h = hashlib.sha256(img_bytes).hexdigest()
        return f"{tag}_{h}"

    @staticmethod
    def _cache_path(key: str) -> Path:
        OCR_CACHE_DIR.mkdir(parents=True, exist_ok=True)
        return OCR_CACHE_DIR / f"{key}.md"

    @staticmethod
    def _cache_get(key: str):
        p = DocumentProcessor._cache_path(key)
        if p.exists():
            try:
                return p.read_text(encoding="utf-8")
            except Exception:
                return None
        return None

    @staticmethod
    def _cache_put(key: str, md: str):
        try:
            DocumentProcessor._cache_path(key).write_text(md, encoding="utf-8")
        except Exception:
            pass

    # ---------- single OCR ----------
    @staticmethod
    async def _ocr_bytes(client, img_bytes: bytes, tag: str) -> str:
        key = DocumentProcessor._cache_key(img_bytes, tag)
        cached = DocumentProcessor._cache_get(key)
        if cached is not None:
            return cached

        tmp_path = None
        try:
            with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tmp:
                tmp.write(img_bytes)
                tmp_path = tmp.name
            options = ConvertOptions(output_format="markdown", mode="accurate")
            result = await asyncio.wait_for(
                client.convert(tmp_path, options=options),
                timeout=OCR_TIMEOUT_SEC,
            )
            if result.success and result.markdown:
                md = result.markdown.strip()
                DocumentProcessor._cache_put(key, md)
                return md
        except asyncio.TimeoutError:
            print(f"[ocr] {tag}: timeout")
        except Exception as e:
            print(f"[ocr] {tag}: {e}")
        finally:
            if tmp_path:
                try:
                    os.unlink(tmp_path)
                except Exception:
                    pass
        return ""

    # ---------- decision: OCR yes/no + at what granularity ----------
    @staticmethod
    def _page_image_area_ratio(page: fitz.Page) -> float:
        try:
            pa = abs(page.rect)
            if pa <= 0:
                return 0.0
            ra = 0.0
            for img in page.get_images(full=True):
                try:
                    for r in page.get_image_rects(img[0]):
                        ra += abs(r)
                except Exception:
                    continue
            return ra / pa
        except Exception:
            return 0.0

    @staticmethod
    def _has_usable_text(raw_text: str) -> bool:
        """A page has usable text if ≥200 chars AND ≥30 real words."""
        if len(raw_text.strip()) < OCR_TEXT_SPARSE_THRESHOLD:
            return False
        return len(re.findall(r"\b\w{2,}\b", raw_text)) >= 30

    @staticmethod
    def _plan_ocr(page: fitz.Page, raw_text: str) -> str:
        """
        Returns:
          'none'    – skip OCR entirely (text layer is fine)
          'full'    – OCR whole page (scanned)
          'region'  – OCR only large image regions (screenshots)
        """
        usable = DocumentProcessor._has_usable_text(raw_text)
        ratio = DocumentProcessor._page_image_area_ratio(page)

        if usable:
            # Text is fine. Only bother OCR-ing big images (screenshot labels).
            return "region" if ratio >= OCR_IMAGE_AREA_REGION else "none"

        # Text is sparse: full-page OCR if mostly image, otherwise region OCR for embedded screenshots
        if ratio >= OCR_IMAGE_AREA_FULL:
            return "full"
        return "region" if ratio >= OCR_IMAGE_AREA_REGION else "none"

    # ---------- region cropper ----------
    @staticmethod
    def _crop_regions(page: fitz.Page) -> List[bytes]:
        out = []
        try:
            for img in page.get_images(full=True):
                try:
                    for r in page.get_image_rects(img[0]):
                        if abs(r) < OCR_IMAGE_AREA_REGION * abs(page.rect):
                            continue
                        pix = page.get_pixmap(clip=r, dpi=OCR_REGION_DPI)
                        out.append(pix.tobytes("png"))
                except Exception:
                    continue
        except Exception:
            pass
        return out

    # ---------- tables ----------
    @staticmethod
    def _extract_tables(file_bytes: bytes) -> Dict[int, str]:
        tables: Dict[int, str] = {}
        try:
            with pdfplumber.open(BytesIO(file_bytes)) as pdf:
                for i, page in enumerate(pdf.pages):
                    rows = []
                    seen_rows = set()
                    for table in page.extract_tables() or []:
                        for row in table:
                            cleaned = [
                                re.sub(r"\s+", " ", str(c)).strip() if c else ""
                                for c in row
                            ]
                            # Drop trailing/leading completely empty columns while preserving internal structure
                            if any(cleaned):
                                line = " | ".join(cleaned)
                                norm_key = re.sub(r"\s+", "", line).lower()
                                if norm_key and norm_key not in seen_rows:
                                    seen_rows.add(norm_key)
                                    rows.append(line)
                    if rows:
                        tables[i] = "[TABLE]\n" + "\n".join(rows) + "\n[/TABLE]"
        except Exception as e:
            print(f"[ocr] table extraction: {e}")
        return tables

    # ---------- main ----------
    @staticmethod
    async def extract_layout_and_text(file_bytes: bytes, file_name: str) -> List[Dict[str, Any]]:
        ext = (file_name.rsplit(".", 1)[-1] or "").lower()
        filetype = "pdf" if ext == "pdf" else ext

        table_texts = DocumentProcessor._extract_tables(file_bytes) if filetype == "pdf" else {}

        doc = fitz.open(stream=file_bytes, filetype=filetype)
        num_pages = len(doc)

        page_texts: List[str] = []
        ocr_tasks: List[tuple[int, bytes, str]] = []   # (page_idx, bytes, tag)
        image_counts: List[int] = []
        ocr_page_set: set[int] = set()

        for i in range(num_pages):
            page = doc.load_page(i)
            raw = page.get_text("text").strip()
            image_counts.append(len(page.get_images(full=True)))

            combined = f"{table_texts[i]}\n{raw}".strip() if i in table_texts else raw
            page_texts.append(combined)

            plan = DocumentProcessor._plan_ocr(page, raw)
            if plan == "full":
                pix = page.get_pixmap(dpi=OCR_RENDER_DPI)
                ocr_tasks.append((i, pix.tobytes("png"), f"full_p{i+1}"))
                ocr_page_set.add(i)
            elif plan == "region":
                regions = DocumentProcessor._crop_regions(page)
                for ridx, rb in enumerate(regions):
                    ocr_tasks.append((i, rb, f"region_p{i+1}_{ridx}"))
                if regions:
                    ocr_page_set.add(i)
            # plan == 'none' → no OCR, text-only extraction

        doc.close()
        print(f"[ocr] {num_pages} pages total, {len(ocr_tasks)} OCR jobs "
              f"({len({i for i,_,_ in ocr_tasks})} unique pages)", flush=True)

        if ocr_tasks:
            client = await DocumentProcessor._get_client()
            sem = asyncio.Semaphore(OCR_CONCURRENCY)

            async def _bounded(page_idx: int, img: bytes, tag: str):
                async with sem:
                    md = await DocumentProcessor._ocr_bytes(client, img, tag)
                    return page_idx, md

            results = await asyncio.gather(
                *[_bounded(i, b, t) for i, b, t in ocr_tasks]
            )

            # Merge OCR text per page
            per_page_ocr: Dict[int, List[str]] = {}
            for idx, md in results:
                if md:
                    per_page_ocr.setdefault(idx, []).append(md)

            for idx, mds in per_page_ocr.items():
                existing = page_texts[idx]
                existing_lines = {
                    re.sub(r"\s+", " ", ln).strip().lower()
                    for ln in existing.splitlines()
                    if ln.strip()
                }
                dedup_blocks = []
                for md in mds:
                    kept_lines = [
                        ln for ln in md.splitlines()
                        if re.sub(r"\s+", " ", ln).strip().lower() not in existing_lines
                    ]
                    cleaned_md = "\n".join(kept_lines).strip()
                    if cleaned_md:
                        dedup_blocks.append(cleaned_md)
                if not dedup_blocks:
                    continue
                block = "\n\n".join(dedup_blocks)
                if existing:
                    page_texts[idx] = (
                        f"{existing}\n\n[IMAGE_OCR_TEXT]\n{block}\n[/IMAGE_OCR_TEXT]"
                    )
                else:
                    page_texts[idx] = block

        return [
            {
                "page_number": i + 1,
                "text_content": t if t else "[Empty]",
                "is_scanned": i in ocr_page_set,
                "tables": [],
                "image_count": image_counts[i],
                "layout_blocks": [],
            }
            for i, t in enumerate(page_texts)
        ]