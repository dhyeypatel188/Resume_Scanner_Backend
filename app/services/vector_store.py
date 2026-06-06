def store_candidate_vector(candidate_id: int, vector: list[float], metadata: dict = None):
    """
    Mock implementation of storing vector in a DB like ChromaDB or Pinecone.
    """
    pass

def search_candidates_by_vector(query_vector: list[float], top_k: int = 5):
    """
    Mock implementation of vector similarity search.
    Returns dummy candidate IDs and similarity scores.
    """
    return [(1, 0.95), (2, 0.85)]
