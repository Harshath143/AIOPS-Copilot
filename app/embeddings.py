# app/embedding.py
from typing import List, Dict, Any
import logging
import faiss
from sentence_transformers import SentenceTransformer
import numpy as np
from app.config import EMBED_MODEL_NAME, LOGS_PATH, RUNBOOKS_PATH
from app.utils import load_json

logger = logging.getLogger(__name__)

class EmbeddingIndex:
    def __init__(self, model_name: str = EMBED_MODEL_NAME):
        self.model_name = model_name
        self.embedder: SentenceTransformer | None = None
        self.index: faiss.IndexFlatL2 | None = None
        self.corpus: List[str] = []
        self.metadata: List[Dict[str, Any]] = []

    def build_from_files(self, logs_path: str = LOGS_PATH, runbooks_path: str = RUNBOOKS_PATH) -> None:
        logs = load_json(logs_path)
        runbooks = load_json(runbooks_path)

        corpus: List[str] = []
        metadata: List[Dict[str, Any]] = []

        for entry in logs:
            text = f"{entry.get('timestamp','')}: [{entry.get('level','')}] {entry.get('message','')}"
            corpus.append(text)
            metadata.append({"type": "log", "timestamp": entry.get("timestamp")})

        for rb in runbooks:
            text = f"Runbook: {rb.get('error')} -> {', '.join(rb.get('steps', []))}"
            corpus.append(text)
            metadata.append({"type": "runbook", "error": rb.get("error")})

        if not corpus:
            logger.warning("No corpus to index (empty logs/runbooks).")
            self.corpus = []
            self.metadata = []
            self.embedder = None
            self.index = None
            return

        # load embedder and build index
        self.embedder = SentenceTransformer(self.model_name)
        embeddings = self.embedder.encode(corpus, convert_to_numpy=True)
        d = embeddings.shape[1]
        self.index = faiss.IndexFlatL2(d)
        self.index.add(embeddings)

        self.corpus = corpus
        self.metadata = metadata

        logger.info("Built FAISS index with %d documents.", len(self.corpus))

    def search(self, query: str, k: int = 5) -> List[Dict[str, Any]]:
        if not self.embedder or not self.index:
            logger.warning("Search requested but index not initialized.")
            return []
        q_emb = self.embedder.encode([query], convert_to_numpy=True)
        D, I = self.index.search(q_emb, k)
        results: List[Dict[str, Any]] = []
        for score, idx in zip(D[0], I[0]):
            results.append({"text": self.corpus[idx], "meta": self.metadata[idx]})
        return results
