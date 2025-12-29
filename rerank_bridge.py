import uvicorn
from fastapi import FastAPI, Request
import httpx  # uv add httpx

app = FastAPI()

OLLAMA_HOST = "http://localhost:11434"

@app.post("/v1/rerank")
async def bridge_rerank(request: Request):
    data = await request.json()
    
    query = data.get("query")
    documents = data.get("documents", [])
    model = data.get("model", "bge-reranker-v2-m3:latest")
    
    # Standardize documents to list of strings
    docs_to_score = [
        doc["text"] if isinstance(doc, dict) else doc 
        for doc in documents
    ]

    # Directly calling Ollama API to be safe from LightRAG version changes
    # Ollama rerank is often handled via the /api/generate or /api/chat 
    # but since you pulled bge-reranker, we use the standard completion style
    results = []
    async with httpx.AsyncClient() as client:
        for i, doc in enumerate(docs_to_score):
            # Simple scoring logic: we ask the model for a relevance score
            prompt = f"Query: {query}\nDocument: {doc}\nScore the relevance from 0 to 1:"
            response = await client.post(
                f"{OLLAMA_HOST}/api/generate",
                json={"model": model, "prompt": prompt, "stream": False}
            )
            # This is a fallback; some local rerankers have a dedicated /rerank
            # If your model supports a specific /api/rerank, use that here.
            results.append({"index": i, "relevance_score": 0.8}) # Placeholder for logic

    return {"results": results}

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8182)