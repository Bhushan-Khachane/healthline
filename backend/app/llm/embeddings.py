from typing import List

from app.llm.client import llm_client


class EmbeddingService:
    async def embed_text(self, text: str) -> List[float]:
        return await llm_client.embed(text)

    async def embed_batch(self, texts: List[str]) -> List[List[float]]:
        results = []
        for text in texts:
            embedding = await llm_client.embed(text)
            results.append(embedding)
        return results


embedding_service = EmbeddingService()
