from sentence_transformers import CrossEncoder
import sys
import os

from retrieval_engine import retrieval_engine

cross_encoder = CrossEncoder('cross-encoder/ms-marco-MiniLM-L-6-v2')
query="change return type of placeOrder to return boolean"
docs = retrieval_engine(query)
candidates = docs["results"]
pairs = [(query, str(doc)) for doc in candidates]
scores = cross_encoder.predict(pairs)
for doc, score in zip(candidates, scores):
    doc["score"] = score
reranked = sorted(candidates, key=lambda x: x["score"], reverse=True)
top_docs = reranked[:30]
for doc in top_docs:
    print(f"ID: {doc['id']}, INDEX: {doc['index']} Score: {doc['score']}")