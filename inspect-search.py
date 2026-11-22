import asyncio
from services.vector_db import VectorStoreManager

async def check():
    vm = VectorStoreManager()
    await vm._build_bm25_index()
    
    ids = vm._anchor_index.get('6.8', set())
    print(f"Found {len(ids)} chunks anchored to '6.8'")
    
    for i, p_id in enumerate(vm._bm25_ids):
        if p_id in ids:
            p = vm._bm25_payloads[i]
            print(f"\n--- Found chunk p.{p['page_number']} ---")
            print(f"Section Label: {p.get('section')!r}")
            print(f"Text: {p.get('text_content', '')[:400]}")
            
    if not ids:
        print("\n[WARNING] No chunks found for '6.8'. The anchor index is empty.")

if __name__ == "__main__":
    asyncio.run(check())