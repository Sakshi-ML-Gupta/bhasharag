import sys, asyncio, re
sys.path.insert(0, 'D:/sakshi/bhasharag')
from services.vector_db import VectorStoreManager

async def test():
    vm = VectorStoreManager()
    await vm._build_bm25_index()
    q = '§10.3 and §10.4 signup vs login difference, which password hashing algorithm'
    norm_query = q
    q_vec = await vm._embed_query(norm_query)
    dense = vm.client.query_points(collection_name=vm.collection_name, query=q_vec, limit=20).points
    
    exact_anchors = vm._extract_exact_anchors(norm_query)
    section_refs = [a for a in exact_anchors if re.match(r'^\d+(?:\.\d+)*$', a)]
    
    q_terms = [t for t in re.findall(r'[a-zA-Z0-9_\.]+', norm_query.lower()) if len(t) > 1]
    q_set = set(q_terms)
    
    candidates = {}
    for rank, h in enumerate(dense):
        candidates[h.id] = {'payload': h.payload, 'score': 0.35 * (1.0 / (60 + rank + 1))}
    
    # Anchor boost
    hit_ids = set()
    for anch in exact_anchors:
        hit_ids |= vm._anchor_index.get(anch, set())
    
    pid_to_payload = {vm._bm25_ids[i]: vm._bm25_payloads[i] for i in range(len(vm._bm25_ids))}
    for pid in hit_ids:
        payload = pid_to_payload.get(pid)
        if not payload: continue
        combined = f"{payload.get('section', '')}\n{payload.get('text_content', '')}".lower()
        hits = sum(3 if a in section_refs else 1 for a in exact_anchors if a in combined)
        boost = 0.25 * hits
        if pid in candidates:
            candidates[pid]['score'] += boost
        else:
            candidates[pid] = {'payload': payload, 'score': boost}
            
    scored = []
    for pid, c in candidates.items():
        text = c['payload']['text_content']
        pg = c['payload']['page_number']
        sec = c['payload'].get('section', '')
        scored.append({'page': pg, 'sec': sec, 'score': c['score']})
    
    scored.sort(key=lambda x: x['score'], reverse=True)
    seen = set()
    for s in scored:
        k = (s['page'], s['sec'])
        if k not in seen:
            seen.add(k)
            print(f"Scored: p.{s['page']} | sec: {s['sec']} | score: {s['score']:.3f}")
            if len(seen) >= 12: break

asyncio.run(test())
