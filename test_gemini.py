import asyncio
from services.rag_pipeline import GroundedRAGEngine

async def main():
    engine = GroundedRAGEngine()

    messages = [
        {
            "role": "system",
            "content": (
                "You are a helpful technical assistant. "
                "Answer the user's question in complete sentences. "
                "Do not stop mid-sentence."
            )
        },
        {
            "role": "user",
            "content": (
                "Explain Retrieval-Augmented Generation (RAG). "
                "Describe its three main stages: document ingestion, "
                "retrieval, and answer generation. Give a short example."
            )
        }
    ]

    answer = await engine._call_gemini(messages, max_tokens=500)

    print("\nGemini response:")
    print(repr(answer))
    print("\nResponse length:", len(answer), "characters")

if __name__ == "__main__":
    asyncio.run(main())