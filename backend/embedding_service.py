import os
import json
import numpy as np
from gradio_client import Client


MODEL_NAME = "BAAI/bge-m3"


class EmbeddingService:

    def __init__(self):
        self._client = None

    def _get_client(self):
        if self._client is None:
            self._client = Client("AnshitaSachdeva/fixflow-bge-m3")
        return self._client

    def generate_embeddings(self, texts, model_name=MODEL_NAME):

        api_key = os.getenv("BGE_API_KEY")

        if not api_key:
            raise ValueError("BGE_API_KEY is not configured.")

        if isinstance(texts, str):
            texts = [texts]

        if not texts:
            raise ValueError("At least one text is required.")

        if model_name != MODEL_NAME:
            raise ValueError(
                f"Unsupported embedding model: {model_name}. "
                f"Expected {MODEL_NAME}."
            )

        result = self._get_client().predict(
            texts="\n".join(str(text) for text in texts),
            api_key=api_key,
            api_name="/embed"
        )

        if isinstance(result, str):
            result = json.loads(result)

        if result.get("dimensions") != 1024:
            raise ValueError("Unexpected embedding dimensions.")

        embeddings = np.asarray(
            result["embeddings"],
            dtype=np.float32
        )

        if embeddings.shape != (len(texts), 1024):
            raise ValueError(
                f"Unexpected embedding shape: {embeddings.shape}"
            )

        return embeddings


embedding_service = EmbeddingService()