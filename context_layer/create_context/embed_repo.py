import json
import numpy as np
import faiss
import os
from sentence_transformers import SentenceTransformer

# -------------------------
# Load model
# -------------------------
model = SentenceTransformer("BAAI/bge-base-en-v1.5")

# -------------------------
# Load config
# -------------------------
configPath = os.path.join(os.path.dirname(__file__), "config.json")
with open(configPath, "r") as f:
    config = json.load(f)

CONTEXT_DATA_PATH = config["context_data"]["path"]

# -------------------------
# Helpers
# -------------------------
def detect_service(file_path):
    parts = file_path.split("/")
    return parts[1] if len(parts) > 1 else parts[0]

def normalize_path(path):
    return path.replace("\\", "/")

# -------------------------
# Import embedding document generators
# -------------------------
from embedding_documents import (
    get_method_doc,
    get_class_doc,
    get_repository_doc,
    get_model_doc
)

# -------------------------
# Load repo context
# -------------------------
with open(f"{CONTEXT_DATA_PATH}repo-context.json", "r", encoding="utf-8") as f:
    repo = json.load(f)

documents = []
metadata = []

# -------------------------
# Create documents
# -------------------------
for item in repo:

    service = detect_service(normalize_path(item["file"]))

    # ---------------- METHOD ----------------
    if item["type"] == "method":

        call_list = []
        for c in item.get("calls", []):
            if isinstance(c, dict):
                call_list.append(c.get("target", ""))
            else:
                call_list.append(c)

        doc = get_method_doc(
            item=item,
            service=service,
            normalize_path=normalize_path,
            call_list=call_list
        )

        documents.append(doc.strip())

        metadata.append({
            "index": item["index"],
            "id": item["id"],
            "type": "method",
            "layer": item.get("layer"),
            "service": service,
            "class": item["class"],
            "method": item["method"],
            "file": normalize_path(item["file"])
        })

    # ---------------- CLASS ----------------
    elif item["type"] == "class":

        field_list = [
            f"{f['name']} ({f['type']})"
            for f in item.get("fields", [])
        ]

        injection_list = [
            f"{inj['field']} ({inj['type']})"
            for inj in item.get("injections", [])
        ]

        doc = get_class_doc(
            item=item,
            service=service,
            normalize_path=normalize_path,
            field_list=field_list,
            injection_list=injection_list
        )

        documents.append(doc.strip())

        metadata.append({
            "index": item["index"],
            "id": item["id"],
            "type": "class",
            "layer": item.get("layer"),
            "service": service,
            "class": item["class"],
            "file": normalize_path(item["file"])
        })

    # ---------------- REPOSITORY ----------------
    elif item["type"] == "repository":

        doc = get_repository_doc(
            item=item,
            service=service,
            normalize_path=normalize_path
        )

        documents.append(doc.strip())

        metadata.append({
            "index": item["index"],
            "id": item["id"],
            "type": "repository",
            "service": service,
            "repository": item["class"],
            "model": item.get("model"),
            "file": normalize_path(item["file"])
        })

    # ---------------- MODEL ----------------
    elif item["type"] == "model":

        doc = get_model_doc(
            item=item,
            service=service,
            normalize_path=normalize_path
        )

        documents.append(doc.strip())

        metadata.append({
            "index": item["index"],
            "id": item["id"],
            "type": "model",
            "service": service,
            "class": item["id"],
            "file": normalize_path(item["file"])
        })


print(f"Created {len(documents)} documents.")

# -------------------------
# Generate embeddings
# -------------------------
embeddings = model.encode(
    documents,
    batch_size=32,
    show_progress_bar=True,
    normalize_embeddings=True
)

embeddings = np.array(embeddings).astype("float32")

print("Embedding shape:", embeddings.shape)

# -------------------------
# FAISS index
# -------------------------
dimension = embeddings.shape[1]

index = faiss.IndexFlatIP(dimension)
index.add(embeddings)

faiss.write_index(index, f"{CONTEXT_DATA_PATH}repo_index.faiss")

with open(f"{CONTEXT_DATA_PATH}repo_metadata.json", "w", encoding="utf-8") as f:
    json.dump(metadata, f, indent=2)

print("✅ Embeddings + FAISS index saved.")