from .config import METHODS


def metrics(ranked_ids: list[str], relevant: list[str]) -> tuple[int, float]:
    for position, section_id in enumerate(ranked_ids[:10], start=1):
        if section_id in relevant:
            return int(position <= 5), 1 / position
    return 0, 0.0


def evaluate(questions, results, methods=METHODS):
    records = []
    for index, question in enumerate(questions):
        row = dict(question)
        for method in methods:
            hits = [
                {"section_id": sid, "score": round(score, 7)}
                for sid, score in results[method][index]
            ]
            hit5, rr10 = metrics(
                [hit["section_id"] for hit in hits], question["relevant"]
            )
            row[method] = {"results": hits, "hit5": hit5, "rr10": rr10}
        records.append(row)
    return records


def metrics_table(records, methods=METHODS):
    columns = [
        f"{method.title()} {metric}"
        for method in methods
        for metric in ("Hit@5", "MRR@10")
    ]
    table = [
        "| Type | N | " + " | ".join(columns) + " |",
        "|---|---:|" + "---:|" * len(columns),
    ]
    for group in ["all", "local", "hierarchical", "cross-reference"]:
        rows = [r for r in records if group == "all" or r["type"] == group]
        cells = [group, str(len(rows))]
        for method in methods:
            hit = sum(row[method]["hit5"] for row in rows) / len(rows)
            mrr = sum(row[method]["rr10"] for row in rows) / len(rows)
            cells.extend([f"{hit:.3f}", f"{mrr:.3f}"])
        table.append("| " + " | ".join(cells) + " |")
    return "\n".join(table)
