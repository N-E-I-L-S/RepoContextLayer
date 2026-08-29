import json
import os

BASE_DIR = os.path.dirname(__file__)

with open(os.path.join(BASE_DIR, "config.json")) as f:
    config = json.load(f)


def get_final_weights(intents, confidences, config):
    intent_configs = config["intent_configs"]
    default_weights = config["global"]["default_weights"]

    final = {"bm25": 0, "semantic": 0, "graph": 0}
    total_conf = sum(confidences)

    for intent, conf in zip(intents, confidences):
        weights = intent_configs.get(intent, {}).get("weights", default_weights)

        for k in final:
            final[k] += (conf / total_conf) * weights[k]

    return final


def get_graph_config(intents, config):
    depths = []

    for intent in intents:
        depth = config["intent_configs"].get(intent, {}).get("graph", {}).get("depth", 1)
        depths.append(depth)

    return max(depths) if depths else 1


def get_topk_config(intents, config):
    final_topk = {"bm25": 0, "semantic": 0, "graph": 0}

    for intent in intents:
        topk = config["intent_configs"].get(intent, {}).get("top_k", {})
        for k in final_topk:
            final_topk[k] = max(final_topk[k], topk.get(k, 0))

    return final_topk


def resolve_strategy(intent_output):
    intents = intent_output["intent"]
    confidences = intent_output["confidence"]
    rule = intent_output["rule"]
    print(f"Resolved intents: {intents} with confidences {confidences} using rule: {rule}")
    weights = get_final_weights(intents, confidences, config)
    graph_depth = get_graph_config(intents, config)
    topk = get_topk_config(intents, config)

    return {
        "intents": intents,
        "rule": rule,
        "weights": weights,
        "graph_depth": graph_depth,
        "top_k": topk,
        "fusion": config["global"]["fusion"]
    }


# Example usage
if __name__ == "__main__":
    from intent_classifier import predict_intent

    query = "Change return type of placeOrder to return boolean"
    intent_output = predict_intent(query)

    strategy = resolve_strategy(intent_output)

    print("---- Strategy ----")
    print(strategy)