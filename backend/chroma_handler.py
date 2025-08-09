import os
import chromadb
from sentence_transformers import SentenceTransformer

class ChromaHandler:
    def __init__(self, persist_dir="./backend/data/chroma_db",
                 collection_name="kb_collection",
                 model_name="all-MiniLM-L6-v2"):
        self.client = chromadb.PersistentClient(path=persist_dir)
        self.collection = self.client.get_or_create_collection(name=collection_name)
        self.model = SentenceTransformer(model_name)

    def add_documents(self, docs):
        """docs: list of {"question": "...", "answer": "..."}"""
        if not docs:
            return
        texts = [d.get("question", "") for d in docs]
        metadatas = [{"question": d.get("question", ""), "answer": d.get("answer", "")} for d in docs]
        embeddings = self.model.encode(texts).tolist()
        ids = [str(i) for i in range(len(texts))]

        self.collection.add(
            documents=texts,
            embeddings=embeddings,
            metadatas=metadatas,
            ids=ids
        )

    def query(self, question, n_results=1):
        if not question:
            return None
        embedding = self.model.encode([question]).tolist()
        results = self.collection.query(query_embeddings=embedding, n_results=n_results)

        # results keys thường có: "ids", "distances", "documents", "metadatas"
        metas = results.get("metadatas", [[]])
        docs  = results.get("documents", [[]])

        # Lấy phần tử đầu nếu có
        first_meta_list = metas[0] if metas and len(metas) > 0 else []
        first_doc_list  = docs[0]  if docs  and len(docs)  > 0 else []

        if first_meta_list:
            meta = first_meta_list[0]
            # Trả về answer nếu có
            if isinstance(meta, dict) and meta.get("answer"):
                return meta["answer"]

        # Fallback về document nếu meta không có answer
        if first_doc_list:
            return first_doc_list[0]

        return None
