class RAGError(Exception):
    """Base exception for RAG pipeline errors."""


class LLMServiceError(RAGError):
    """Raised when an LLM operation fails."""


class RetrievalError(RAGError):
    """Raised when retrieval or reranking fails."""


class AnswerGenerationError(RAGError):
    """Raised when final answer generation fails."""
