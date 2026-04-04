import json
import os
from intent_classifier import predict_intent
from intent_strategy_resolver import resolve_strategy
from code_extractor import extract_snippet
from cross_encoder_reranker import rerank_with_ce

# Import your existing search utilities
from hybrid_search import (
    bm25_search,
    semantic_search,
    reciprocal_rank_fusion,
    expand_graph,
    metadata
)

# ---------------- CONFIG ---------------- #

BASE_DIR = os.path.dirname(__file__)

with open(os.path.join(BASE_DIR, "config.json")) as f:
    config = json.load(f)

CONTEXT_DATA_PATH = config["context_data"]["path"]
with open(f"{CONTEXT_DATA_PATH}repo-context.json", "r", encoding="utf-8") as f:
    repo_context = json.load(f)

context_map = {}



# ---------------- HELPERS ---------------- #
# Map every node by id
for item in repo_context:
    context_map[item["id"]] = item

def extract_seeds(indices):
    seeds = []
    base_results = []

    for idx in indices:
        meta = metadata[idx]
        base_results.append(meta)

        if meta["type"] == "method":
            seeds.append(f"{meta['class']}::{meta['method']}")

    return base_results, seeds


def get_graph_results(seeds, depth):
    expanded_nodes = expand_graph(seeds, depth=depth)

    expanded_results = []
    for meta in metadata:
        if meta["type"] == "method":
            node = f"{meta['class']}::{meta['method']}"
            if node in expanded_nodes:
                expanded_results.append(meta)

    return expanded_results


def merge_results(base, expanded, weights):
    base_ids = set(id(x) for x in base)
    final = list(base)

    # Graph influence via quota
    graph_quota = int(len(base) * weights["graph"] * 2)

    count = 0
    for item in expanded:
        if id(item) not in base_ids:
            final.append(item)
            count += 1
            if count >= graph_quota:
                break

    return final


# ---------------- CORE ENGINE ---------------- #

def retrieval_engine(query, debug=False):
    # 1. Intent detection
    intent_output = predict_intent(query)

    # 2. Strategy resolution
    strategy = resolve_strategy(intent_output)

    weights = strategy["weights"]
    top_k = strategy["top_k"]
    graph_depth = strategy["graph_depth"]

    rule = intent_output["rule"]
    default_weights = config["global"]["default_weights"]

    # ---------------- LOW CONFIDENCE HANDLING ---------------- #
    if rule == "low_confidence_cluster":
        # Blend weights (50% intent + 50% general)
        weights = {
            k: 0.5 * weights[k] + 0.5 * default_weights[k]
            for k in weights
        }

        # Reduce aggressive graph expansion
        graph_depth = max(1, int(graph_depth * 0.7))

        # Increase recall slightly
        top_k = {
            k: int(v * 1.3)
            for k, v in top_k.items()
        }

    if debug:
        print("\n=== INTENT OUTPUT ===")
        print(intent_output)

        print("\n=== STRATEGY ===")
        print(strategy)

    # ---------------- STEP 1: RETRIEVAL ---------------- #
    bm25_res = bm25_search(query, top_k=top_k["bm25"])
    semantic_res = semantic_search(query, top_k=top_k["semantic"])

    # ---------------- STEP 2: FUSION ---------------- #
    fused_indices = reciprocal_rank_fusion(
        bm25_res,
        semantic_res,
        w_bm25=weights["bm25"],
        w_semantic=weights["semantic"]
    )

    # ---------------- STEP 3: BUILD CANDIDATE POOL ---------------- #
    candidate_indices = fused_indices[:200]  # large pool

    candidates = [metadata[idx] for idx in candidate_indices]


    # ---------------- STEP 4: CROSS-ENCODER RERANK ---------------- #
    top_docs = rerank_with_ce(query, candidates, top_k=30)


    # ---------------- STEP 5: SEED SELECTION ---------------- #
    base_results = top_docs

    seeds = []
    for doc in top_docs:
        if doc["type"] == "method":
            seeds.append(f"{doc['class']}::{doc['method']}")

    # ---------------- STEP 6: GRAPH EXPANSION ---------------- #
    expanded_results = get_graph_results(seeds, graph_depth)

    # ---------------- STEP 7: MERGE ---------------- #
    final_results = merge_results(base_results, expanded_results, weights)

    return {
        "query": query,
        "intent": intent_output,
        "strategy": strategy,
        "results": final_results
    }


def code_extractor(results):
    snippets = []
    seen_ids = set()

    for result in results:

        node_id = result["id"]

        if node_id in seen_ids:
            continue
        seen_ids.add(node_id)

        if node_id not in context_map:
            continue

        ctx = context_map[node_id]

        snippet = extract_snippet(
            ctx["file"],
            ctx["location"]["start"]["line"],
            ctx["location"]["end"]["line"]
        )

        if snippet:
            snippets.append({
                "id": ctx["id"],
                "class": ctx.get("class"),
                "file": ctx["file"],
                "start_line": ctx["location"]["start"]["line"],
                "end_line": ctx["location"]["end"]["line"],
                "code": snippet
            })
    return snippets


# ---------------- RUN ---------------- #

if __name__ == "__main__":
    query = "change return type of placeOrder to return boolean"

    output = retrieval_engine(query)
    snippets = code_extractor(output["results"])
    
    print("\n=== EXTRACTED CODE SNIPPETS ===")
    for s in snippets:
        print(f"\n--- ({s['file']}:{s['start_line']}-{s['end_line']}) ---")
        print(s["code"])