from collections import defaultdict

from .chunking import chunks
from .config import METHODS, MODEL, PARENT_DECAY, REVISION


def retrieve(sections, queries, methods):
    import torch
    from sentence_transformers import SentenceTransformer

    device = "mps" if torch.backends.mps.is_available() else "cpu"
    model = SentenceTransformer(MODEL, revision=REVISION, device=device)
    print(f"{MODEL} on {model.device}", flush=True)
    query_vectors = encode(model, queries)
    results = {method: [] for method in methods}
    edges = link_passages(sections) if "graph" in methods else []
    if edges:
        link_vectors = encode(model, [text for _, _, text in edges])

    for method in METHODS:
        use_graph = method == "structure" and "graph" in methods
        if method not in methods and not use_graph:
            continue

        structured = method == "structure"
        passages = chunks(sections, structured)
        vectors = encode(model, [chunk["text"] for chunk in passages])
        for query in query_vectors:
            scores = section_scores(vectors @ query, passages, sections, structured)
            if method in methods:
                results[method].append(top_ten(scores))
            if use_graph:
                if edges:
                    scores = propagate(scores, edges, link_vectors @ query)
                results["graph"].append(top_ten(scores))
    return results


def encode(model, texts):
    return model.encode(
        texts, batch_size=32, normalize_embeddings=True, show_progress_bar=True
    )


def section_scores(scores, passages, sections, structured):
    best = defaultdict(lambda: -float("inf"))
    for score, chunk in zip(scores, passages, strict=True):
        for section_id in chunk["ids"]:
            best[section_id] = max(best[section_id], float(score))
    if structured:
        parents = {s["id"]: s["parent"] for s in sections}
        for section_id, score in list(best.items()):
            parent = parents[section_id]
            while parent:
                score *= PARENT_DECAY
                best[parent] = max(best[parent], score)
                parent = parents[parent]
    return dict(best)


def link_passages(sections):
    titles = {s["id"]: s["title"] for s in sections}
    edges = []
    for section in sections:
        source = section["id"]
        page = titles[source.split("#")[0]]
        for target, label in section["links"].items():
            text = f"{page} / {section['title']} links to {label} / {titles[target]}"
            edges.append((source, target, text))
    return edges


def propagate(scores, edges, similarity):
    updated = scores.copy()
    for (source, target, _), match in zip(edges, similarity, strict=True):
        candidate = 0.25 * scores[source] + 0.75 * float(match)
        updated[target] = max(updated[target], candidate)
    return updated


def rank(scores, passages, sections, structured):
    return top_ten(section_scores(scores, passages, sections, structured))


def top_ten(best):
    return sorted(best.items(), key=lambda x: (-x[1], x[0]))[:10]
