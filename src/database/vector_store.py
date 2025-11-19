"""Vector store management using ChromaDB."""
import chromadb
from chromadb.config import Settings
from sentence_transformers import SentenceTransformer
from typing import List, Dict, Any, Optional
from pathlib import Path
import hashlib


class VectorStore:
    """Manages vector storage and retrieval using ChromaDB."""

    def __init__(self, db_path: str = "chroma_db", embedding_model: str = "all-MiniLM-L6-v2"):
        """
        Initialize the vector store.

        Args:
            db_path: Path to store the ChromaDB database
            embedding_model: Name of the sentence-transformers model to use
        """
        self.db_path = Path(db_path)
        self.db_path.mkdir(parents=True, exist_ok=True)

        # Initialize ChromaDB client
        self.client = chromadb.PersistentClient(
            path=str(self.db_path),
            settings=Settings(
                anonymized_telemetry=False,
                allow_reset=True
            )
        )

        # Initialize embedding model
        print(f"Loading embedding model: {embedding_model}")
        self.embedding_model = SentenceTransformer(embedding_model)
        print("Embedding model loaded successfully")

    def get_or_create_collection(self, collection_name: str):
        """Get or create a collection for a specific area."""
        return self.client.get_or_create_collection(
            name=collection_name,
            metadata={"hnsw:space": "cosine"}
        )

    def add_documents(
        self,
        collection_name: str,
        documents: List[str],
        metadatas: List[Dict[str, Any]],
        ids: Optional[List[str]] = None
    ):
        """
        Add documents to a collection.

        Args:
            collection_name: Name of the collection
            documents: List of document texts
            metadatas: List of metadata dictionaries
            ids: Optional list of document IDs (will be generated if not provided)
        """
        collection = self.get_or_create_collection(collection_name)

        # Generate IDs if not provided
        if ids is None:
            ids = [self._generate_id(doc, meta) for doc, meta in zip(documents, metadatas)]

        # Generate embeddings
        print(f"Generating embeddings for {len(documents)} documents...")
        embeddings = self.embedding_model.encode(documents, show_progress_bar=True).tolist()

        # Add to collection in batches
        batch_size = 100
        for i in range(0, len(documents), batch_size):
            end_idx = min(i + batch_size, len(documents))
            collection.add(
                documents=documents[i:end_idx],
                embeddings=embeddings[i:end_idx],
                metadatas=metadatas[i:end_idx],
                ids=ids[i:end_idx]
            )

        print(f"Added {len(documents)} documents to collection '{collection_name}'")

    def query(
        self,
        collection_name: str,
        query_text: str,
        n_results: int = 5,
        filter_metadata: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Query a collection for relevant documents.

        Args:
            collection_name: Name of the collection to query
            query_text: Query text
            n_results: Number of results to return
            filter_metadata: Optional metadata filter

        Returns:
            Dictionary with query results
        """
        try:
            collection = self.client.get_collection(name=collection_name)
        except Exception:
            return {
                "documents": [],
                "metadatas": [],
                "distances": [],
                "ids": []
            }

        # Generate query embedding
        query_embedding = self.embedding_model.encode([query_text]).tolist()

        # Query collection
        results = collection.query(
            query_embeddings=query_embedding,
            n_results=n_results,
            where=filter_metadata
        )

        return {
            "documents": results['documents'][0] if results['documents'] else [],
            "metadatas": results['metadatas'][0] if results['metadatas'] else [],
            "distances": results['distances'][0] if results['distances'] else [],
            "ids": results['ids'][0] if results['ids'] else []
        }

    def query_multiple_collections(
        self,
        collection_names: List[str],
        query_text: str,
        n_results_per_collection: int = 3
    ) -> Dict[str, Any]:
        """
        Query multiple collections and combine results.

        Args:
            collection_names: List of collection names to query
            query_text: Query text
            n_results_per_collection: Number of results per collection

        Returns:
            Combined results from all collections
        """
        all_results = {
            "documents": [],
            "metadatas": [],
            "distances": [],
            "ids": [],
            "collections": []
        }

        for collection_name in collection_names:
            results = self.query(collection_name, query_text, n_results_per_collection)

            all_results["documents"].extend(results["documents"])
            all_results["metadatas"].extend(results["metadatas"])
            all_results["distances"].extend(results["distances"])
            all_results["ids"].extend(results["ids"])
            all_results["collections"].extend([collection_name] * len(results["documents"]))

        # Sort by distance
        if all_results["distances"]:
            sorted_indices = sorted(
                range(len(all_results["distances"])),
                key=lambda i: all_results["distances"][i]
            )

            all_results = {
                key: [value[i] for i in sorted_indices]
                for key, value in all_results.items()
            }

        return all_results

    def delete_collection(self, collection_name: str):
        """Delete a collection."""
        try:
            self.client.delete_collection(name=collection_name)
            print(f"Deleted collection '{collection_name}'")
        except Exception as e:
            print(f"Error deleting collection '{collection_name}': {e}")

    def list_collections(self) -> List[str]:
        """List all collections."""
        collections = self.client.list_collections()
        return [col.name for col in collections]

    def get_collection_count(self, collection_name: str) -> int:
        """Get the number of documents in a collection."""
        try:
            collection = self.client.get_collection(name=collection_name)
            return collection.count()
        except Exception:
            return 0

    @staticmethod
    def _generate_id(document: str, metadata: Dict[str, Any]) -> str:
        """Generate a unique ID for a document."""
        content = f"{document}_{metadata.get('source', '')}_{metadata.get('chunk_index', 0)}"
        return hashlib.md5(content.encode()).hexdigest()
