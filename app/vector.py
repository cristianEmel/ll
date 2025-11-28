import logging
from typing import Optional, Tuple

import chromadb
import pandas as pd
from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_core.embeddings import Embeddings

from app.core.config import settings
from app.embedding import LMStudioEmbeddings

logger = logging.getLogger(__name__)


class VectorService:

    def __init__(self, base_url: Optional[str] = None):
        """
        Initialize VectorService.

        Args:
            base_url: Optional base URL for embeddings API (defaults to config)
        """
        self.base_url = base_url or settings.llm_base_url
        self.db_path = settings.chroma_db_path
        try:
            self.client = chromadb.PersistentClient(path=self.db_path)
        except Exception as e:
            logger.error(f"Error initializing ChromaDB client: {str(e)}")
            raise

    def _get_openai_embeddings(self, model: str) -> Embeddings:
        return LMStudioEmbeddings(model=model, base_url=self.base_url)

    def _clean_collection_name(self, data_type: str, embedding_model: str) -> str:
        clean_model = (
            embedding_model.replace(":", "_")
            .replace("-", "_")
            .replace(".", "_")
            .replace(" ", "_")
        )
        return f"{data_type}_{clean_model}"

    def _delete_existing_collection(self, collection_name: str) -> None:
        try:
            client = chromadb.PersistentClient(path=self.db_path)
            try:
                client.delete_collection(collection_name)
            except Exception:
                pass
        except Exception:
            pass

    def _load_data(self) -> pd.DataFrame:
        """
        Load example data from CSV file.

        Returns:
            DataFrame with loaded data

        Raises:
            FileNotFoundError: If data file doesn't exist
        """
        file_path = settings.example_data_path

        try:
            df = pd.read_csv(file_path, delimiter=";")
            return df.fillna("")
        except FileNotFoundError:
            logger.error(f"Data file not found: {file_path}")
            raise
        except Exception as e:
            logger.error(f"Error loading data file: {str(e)}")
            raise

    def _create_collection(self, collection_name: str) -> None:

        self.client.create_collection(name=collection_name)

    def create_vector_collection(self, embedding_model: str) -> Tuple[str, int]:
        try:
            # Create collection name
            collection_name = self._clean_collection_name("examples", embedding_model)

            # Delete existing collection
            self._delete_existing_collection(collection_name)
            self._create_collection(collection_name)

            # Load data
            df = self._load_data()

            # Create embeddings
            embeddings = self._get_openai_embeddings(embedding_model)

            # Create ChromaDB client
            client = chromadb.PersistentClient(path=self.db_path)

            # Create vector store
            vector_store = Chroma(
                collection_name=collection_name,
                embedding_function=embeddings,
                client=client,
            )

            documents = []
            for _, row in df.iterrows():
                metadata = {}
                extracted_text = ""

                for col in df.columns:
                    if pd.notna(row[col]) and str(row[col]).strip():
                        if col in ["text", "type"]:
                            if col == "text":
                                extracted_text = str(row[col])
                            elif col == "type":
                                metadata["category"] = str(row[col])

                if extracted_text:
                    doc = Document(page_content=extracted_text, metadata=metadata)
                    documents.append(doc)

            # Add documents to vector store
            batch_size = 5461
            for i in range(0, len(documents), batch_size):
                batch = documents[i : i + batch_size]
                vector_store.add_documents(batch)

            logger.info(
                f"Created vector collection '{collection_name}' with {len(documents)} documents"
            )
            return collection_name, len(documents)
        except Exception as e:
            logger.error(f"Error creating vector collection: {str(e)}")
            raise

    def get_retriever(self, data_type: str, embedding_model: str, k: int = 3):

        collection_name = self._clean_collection_name(data_type, embedding_model)
        embeddings = self._get_openai_embeddings(embedding_model)

        client = chromadb.PersistentClient(path=self.db_path)

        vector_store = Chroma(
            collection_name=collection_name,
            embedding_function=embeddings,
            client=client,
        )

        return vector_store.as_retriever(search_kwargs={"k": k})


vector_service = VectorService()
