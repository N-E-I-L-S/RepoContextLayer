import torch
from transformers import AutoTokenizer, AutoModelForSequenceClassification
import json
import os

BASE_DIR = os.path.dirname(__file__)

with open(os.path.join(BASE_DIR, "config.json")) as f:
    config = json.load(f)

model_path = config["model"]["path"]

tokenizer = AutoTokenizer.from_pretrained(model_path)
model = AutoModelForSequenceClassification.from_pretrained(model_path)

id2label = model.config.id2label


def predict_intent(query, t1=0.7, t2=0.5, alpha=0.25, beta=0.1, debug=False):
    inputs = tokenizer(query, return_tensors="pt", truncation=True, padding=True)

    with torch.no_grad():
        outputs = model(**inputs)

    logits = outputs.logits
    probs = torch.softmax(logits, dim=1)[0]

    sorted_probs, sorted_indices = torch.sort(probs, descending=True)

    top_idx = sorted_indices[0].item()
    second_idx = sorted_indices[1].item()

    top_prob = sorted_probs[0].item()
    second_prob = sorted_probs[1].item()

    top_label = id2label[top_idx]
    second_label = id2label[second_idx]

    if debug:
        print("---- Intent Probabilities ----")
        for i in range(len(id2label)):
            print(f"{id2label[i]}: {probs[i].item():.4f}")

    # Decision logic
    if top_prob >= t1:
        return {
            "intent": [top_label],
            "confidence": [top_prob],
            "rule": "high_confidence"
        }

    elif top_prob >= t2:
        if (top_prob - second_prob) < alpha:
            return {
                "intent": [top_label, second_label],
                "confidence": [top_prob, second_prob],
                "rule": "ambiguous_top2"
            }
        else:
            return {
                "intent": [top_label],
                "confidence": [top_prob],
                "rule": "medium_confidence"
            }

    else:
        selected_labels = []
        selected_confidences = []

        for idx, prob in enumerate(probs):
            prob_val = prob.item()
            if (top_prob - prob_val) <= beta:
                selected_labels.append(id2label[idx])
                selected_confidences.append(prob_val)

        return {
            "intent": selected_labels,
            "confidence": selected_confidences,
            "rule": "low_confidence_cluster"
        }


# Example usage
if __name__ == "__main__":
    result = predict_intent("change return", debug=True)
    print(result)