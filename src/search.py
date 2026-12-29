import argparse
import json

from k8s_search.chunking import chunks
from k8s_search.config import METHODS, ROOT
from k8s_search.corpus import parse_corpus
from k8s_search.evaluation import evaluate, metrics_table
from k8s_search.retrieval import retrieve

EXPERIMENTS = (*METHODS, "graph")


def save_json(path, data):
    path.parent.mkdir(exist_ok=True)
    path.write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf8"
    )


def run_experiment(sections, save_results, split):
    dataset = "questions" if split == "test" else "validation"
    questions = json.loads((ROOT / f"data/{dataset}.json").read_text(encoding="utf8"))
    ids = {section["id"] for section in sections}
    for question in questions:
        unknown = set(question["relevant"]) - ids
        if unknown:
            raise ValueError(f"Unknown sections in {question['id']}: {unknown}")

    queries = [question["question"] for question in questions]
    results = retrieve(sections, queries, EXPERIMENTS)
    records = evaluate(questions, results, EXPERIMENTS)
    table = metrics_table(records, EXPERIMENTS)
    reports = ROOT / "reports"
    reports.mkdir(exist_ok=True)
    filename = "metrics.md" if split == "test" else "validation.md"
    if save_results:
        save_json(reports / f"{split}-results.json", records)
    (reports / filename).write_text(table + "\n", encoding="utf8")
    print(table)


def search(sections, query, method):
    urls = {section["id"]: section["url"] for section in sections}
    ranking = retrieve(sections, [query], [method])[method][0]
    for section_id, score in ranking:
        print(f"{score:.4f}\t{section_id}\t{urls[section_id]}")


def main():
    parser = argparse.ArgumentParser(description="Search Kubernetes documentation")
    commands = parser.add_subparsers(dest="command", required=True)
    export = commands.add_parser("sections", help="Export the section tree")
    export.add_argument(
        "--chunks",
        action="store_true",
        help="Include chunk text and source IDs in a separate file",
    )
    experiment = commands.add_parser(
        "evaluate", help="Compare all methods on the test set"
    )
    experiment.add_argument("--split", choices=["validation", "test"], default="test")
    experiment.add_argument(
        "--save-results", action="store_true", help="Export top 10 per question as JSON"
    )
    single = commands.add_parser("search", help="Rank sections for one query")
    single.add_argument("--query", required=True)
    single.add_argument("--method", choices=EXPERIMENTS, default="structure")
    args = parser.parse_args()

    sections = parse_corpus()
    if args.command == "search":
        search(sections, args.query, args.method)
    elif args.command == "evaluate":
        run_experiment(sections, args.save_results, args.split)
    else:
        save_json(ROOT / "data/sections.json", sections)
        print(f"{len(sections)} sections saved to data/sections.json")
        if args.chunks:
            indexes = {m: chunks(sections, m == "structure") for m in METHODS}
            save_json(ROOT / "data/chunks.json", indexes)
            print("Chunk text and source IDs saved to data/chunks.json")


if __name__ == "__main__":
    main()
