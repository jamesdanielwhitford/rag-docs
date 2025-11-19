"""Folder management and indexing."""
from pathlib import Path
from typing import List, Optional
from .document_processor import DocumentProcessor
from ..database import VectorStore
from ..config import Config, FolderArea


class FolderManager:
    """Manages folder indexing and updates."""

    def __init__(self, config: Config, vector_store: VectorStore):
        """
        Initialize folder manager.

        Args:
            config: Application configuration
            vector_store: Vector store instance
        """
        self.config = config
        self.vector_store = vector_store
        self.processor = DocumentProcessor()

    def index_folder(
        self,
        area: FolderArea,
        force: bool = False,
        exclude_patterns: Optional[List[str]] = None
    ) -> int:
        """
        Index all documents in a folder area.

        Args:
            area: Folder area to index
            force: If True, re-index even if already indexed
            exclude_patterns: List of glob patterns to exclude

        Returns:
            Number of documents indexed
        """
        folder_path = Path(area.path)

        if not folder_path.exists():
            raise ValueError(f"Folder '{folder_path}' does not exist")

        # Check if collection already has documents
        if not force:
            count = self.vector_store.get_collection_count(area.collection_name)
            if count > 0:
                print(f"Collection '{area.name}' already has {count} documents.")
                print("Use --force to re-index.")
                return 0

        print(f"\nIndexing folder: {folder_path}")
        print(f"Area: {area.name}")
        print(f"Collection: {area.collection_name}\n")

        # Collect all files
        all_files = []
        for ext in self.processor.SUPPORTED_EXTENSIONS:
            pattern = f"**/*{ext}"
            files = list(folder_path.glob(pattern))
            all_files.extend(files)

        # Apply exclude patterns
        if exclude_patterns:
            filtered_files = []
            for file in all_files:
                should_exclude = False
                for pattern in exclude_patterns:
                    if file.match(pattern):
                        should_exclude = True
                        break
                if not should_exclude:
                    filtered_files.append(file)
            all_files = filtered_files

        print(f"Found {len(all_files)} files to process")

        # Process all files and collect chunks
        all_chunks = []
        processed_count = 0

        for i, file_path in enumerate(all_files, 1):
            if i % 10 == 0:
                print(f"Processing file {i}/{len(all_files)}...")

            try:
                chunks = self.processor.process_and_chunk_file(file_path)
                if chunks:
                    # Add area information to metadata
                    for chunk in chunks:
                        chunk['metadata']['area'] = area.name
                        chunk['metadata']['collection'] = area.collection_name

                    all_chunks.extend(chunks)
                    processed_count += 1
            except Exception as e:
                print(f"Error processing {file_path}: {e}")

        print(f"\nProcessed {processed_count} files into {len(all_chunks)} chunks")

        # Add to vector store
        if all_chunks:
            documents = [chunk['content'] for chunk in all_chunks]
            metadatas = [chunk['metadata'] for chunk in all_chunks]

            # Delete existing collection if forcing re-index
            if force:
                self.vector_store.delete_collection(area.collection_name)

            self.vector_store.add_documents(
                collection_name=area.collection_name,
                documents=documents,
                metadatas=metadatas
            )

        print(f"\nSuccessfully indexed {len(all_chunks)} chunks to collection '{area.collection_name}'")
        return len(all_chunks)

    def update_folder(self, area_name: str) -> int:
        """
        Update an existing folder area with new/modified files.

        Args:
            area_name: Name of the area to update

        Returns:
            Number of new documents indexed
        """
        area = self.config.get_area(area_name)
        if not area:
            raise ValueError(f"Area '{area_name}' not found")

        # For simplicity, we'll do a full re-index
        # In a production system, you'd track file modification times
        print(f"Updating area '{area_name}' (full re-index)...")
        return self.index_folder(area, force=True)

    def delete_folder_index(self, area_name: str):
        """
        Delete the index for a folder area.

        Args:
            area_name: Name of the area to delete
        """
        area = self.config.get_area(area_name)
        if not area:
            raise ValueError(f"Area '{area_name}' not found")

        self.vector_store.delete_collection(area.collection_name)
        print(f"Deleted index for area '{area_name}'")
