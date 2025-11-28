from typing import Optional


class ModelNotFoundError(Exception):

    def __init__(self, model_id: int, model_name: str = "Model"):
        self.model_id = model_id
        self.model_name = model_name
        super().__init__(f"{model_name} with id {model_id} not found")


class ChromaCollectionNotFoundError(Exception):

    def __init__(self, collection_name: str):
        self.collection_name = collection_name
        super().__init__(
            f"ChromaDB collection '{collection_name}' not found. "
            "Please create the collection first"
        )


class TemplateNotFoundError(Exception):

    def __init__(self, action: str):
        self.action = action
        super().__init__(f"Template with action '{action}' not found")


class ExternalAPIError(Exception):

    def __init__(self, message: str, status_code: Optional[int] = None):
        self.status_code = status_code
        super().__init__(message)
