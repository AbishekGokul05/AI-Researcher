import numpy as np
import faiss
from langchain_community.vectorstores import FAISS
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_core.embeddings import Embeddings
from sentence_transformers import SentenceTransformer
from backend.config import Config

class HuggingFaceEmbeddings(Embeddings):
    """Custom embeddings using sentence-transformers"""
    
    def __init__(self, model_name: str = "all-MiniLM-L6-v2"):
        self.model = SentenceTransformer(model_name)
    
    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        """Embed a list of documents"""
        embeddings = self.model.encode(texts, convert_to_numpy=True)
        return embeddings.tolist()
    
    def embed_query(self, text: str) -> list[float]:
        """Embed a single query"""
        embedding = self.model.encode([text], convert_to_numpy=True)
        return embedding[0].tolist()

class VectorStore:
    def __init__(self):
        pass

    def chunk_data(self, data):
        text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=Config.CHUNK_SIZE,
            chunk_overlap=Config.CHUNK_OVERLAP_SIZE,
            length_function=len
        )

        chunked_documents = []
        for url, content in data.items():
            chunks = text_splitter.create_documents([content], metadatas=[{"url": url}])
            chunked_documents.extend(chunks)
        return chunked_documents
    
    def store_data(self, data):
        # Step 1: Chunk the data
        chunked_documents = self.chunk_data(data)

        # Check if chunked_documents is not empty
        if not chunked_documents:
            raise ValueError("No valid chunks generated. Check the input data.")

        # Step 2: Initialize embeddings (using HuggingFace - free and local)
        embeddings = HuggingFaceEmbeddings(
            model_name="all-MiniLM-L6-v2"  # Fast and efficient model
        )

        vector_store = FAISS.from_documents(
            chunked_documents, embeddings
        )

        return vector_store