# cross_encoder_reranker.py

from sentence_transformers import CrossEncoder

# Load once (important for performance)
cross_encoder = CrossEncoder('cross-encoder/ms-marco-MiniLM-L-6-v2')


# -------- FORMATTER -------- #
def format_for_ce(node, query):
    if node["type"] == "method":
        return f"""
Task: {query}

Method: {node.get('method')}
Class: {node.get('class')}
Layer: {node.get('layer')}

Parameters: {node.get('parameters')}
Returns: {node.get('returnType')}

Calls: {', '.join(node.get('calls', []))}
Reads: {', '.join(node.get('reads', []))}
Writes: {', '.join(node.get('writes', []))}
"""
    elif node["type"] == "class":
        return f"""
Task: {query}

Class: {node.get('class')}
Layer: {node.get('layer')}

Methods: {', '.join(node.get('methods', []))}
Dependencies: {', '.join(node.get('injections', []))}
"""
    elif node["type"] == "repository":
        return f"""
Task: {query}

Repository: {node.get('class')}
Handles Model: {node.get('model')}
"""
    elif node["type"] == "model":
        return f"""
Task: {query}

Model Fields: {', '.join(node.get('fields', []))}
"""
    return ""


# -------- RERANK FUNCTION -------- #
def rerank_with_ce(query, candidates, top_k=30):
    """
    candidates: list of metadata nodes
    returns: reranked top_k nodes
    """

    # Build pairs
    pairs = [(query, format_for_ce(doc, query)) for doc in candidates]

    # Predict scores
    scores = cross_encoder.predict(pairs)

    # Attach scores
    for doc, score in zip(candidates, scores):
        doc["ce_score"] = float(score)

    # Sort
    reranked = sorted(candidates, key=lambda x: x["ce_score"], reverse=True)

    return reranked[:top_k]