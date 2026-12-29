import json
import re
import sys
import unittest
from pathlib import Path
from urllib.parse import urljoin

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from k8s_search.config import ROOT
from k8s_search.chunking import chunks
from k8s_search.corpus import clean, parse_corpus
from k8s_search.evaluation import metrics
from k8s_search.retrieval import propagate, rank


class SearchTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sections = parse_corpus()
        cls.by_id = {s["id"]: s for s in cls.sections}

    def test_questions_and_tree(self):
        seen = set()
        for filename in ("questions", "validation"):
            questions = json.loads((ROOT / f"data/{filename}.json").read_text())
            self.check_questions(questions)
            targets = {sid for q in questions for sid in q["relevant"]}
            self.assertEqual(len(targets), 30)
            self.assertTrue(targets.isdisjoint(seen))
            seen.update(targets)

    def check_questions(self, questions):
        self.assertEqual(len(questions), 30)
        self.assertEqual(len({q["id"] for q in questions}), 30)
        for kind in ("local", "hierarchical", "cross-reference"):
            self.assertEqual(sum(q["type"] == kind for q in questions), 10)
        parents = {s["parent"] for s in self.sections}
        self.assertEqual(len(self.sections), len(self.by_id))
        for q in questions:
            self.assertTrue(q["relevant"])
            self.assertTrue(all(i in self.by_id for i in q["relevant"]))
            if q["type"] == "hierarchical":
                self.assertIn(q["relevant"][0], parents, q["id"])
            if q["type"] == "cross-reference":
                source = self.by_id[q["reference_from"]]
                self.assertIn(q["relevant"][0], source["links"])
        for s in self.sections:
            if s["parent"]:
                self.assertIn(s["parent"], self.by_id)

    def test_chunks_are_bounded_and_cover_sections(self):
        for mode in (False, True):
            cs = chunks(self.sections, mode)
            self.assertTrue(all(0 < len(c["text"].split()) <= 120 for c in cs))
            self.assertEqual({sid for c in cs for sid in c["ids"]}, set(self.by_id))
            if mode:
                self.assertTrue(all(len(c["ids"]) == 1 for c in cs))

    def test_aggregation_and_unique_sections(self):
        sections = [{"id": "root", "parent": None}, {"id": "child", "parent": "root"}]
        cs = [{"ids": ["child"]}, {"ids": ["child"]}, {"ids": ["root"]}]
        self.assertEqual(
            rank([0.8, 0.7, 0.2], cs, sections, False), [("child", 0.8), ("root", 0.2)]
        )
        result = dict(rank([0.8, 0.7, 0.2], cs, sections, True))
        self.assertAlmostEqual(result["root"], 0.72)
        self.assertEqual(result["child"], 0.8)

    def test_tooltip_visible_text_is_preserved(self):
        self.assertEqual(
            clean('one {{< glossary_tooltip text="containers" term_id="container" >}}'),
            "one containers",
        )
        self.assertEqual(clean('{{< glossary_tooltip term_id="kubelet" >}}'), "kubelet")

    def test_graph_is_directed_and_stops_after_one_hop(self):
        scores = {"a": 0.9, "b": 0.1, "c": 0.2}
        edges = [("a", "b", "first"), ("b", "c", "second")]
        result = propagate(scores, edges, [0.9, 0.3])
        self.assertAlmostEqual(result["b"], 0.9)
        self.assertAlmostEqual(result["c"], 0.25)
        self.assertEqual(scores["b"], 0.1)
        self.assertEqual(result, propagate(scores, edges[::-1], [0.3, 0.9]))

    def test_metrics_cutoffs_and_first_relevant(self):
        ids = [str(i) for i in range(1, 13)]
        self.assertEqual(metrics(ids, ["3", "6"]), (1, 1 / 3))
        self.assertEqual(metrics(ids, ["6"]), (0, 1 / 6))
        self.assertEqual(metrics(ids, ["10"]), (0, 0.1))
        self.assertEqual(metrics(ids, ["11"]), (0, 0.0))

    def test_cross_reference_source_has_link_to_target(self):
        for q in json.loads((ROOT / "data/questions.json").read_text()):
            if q["type"] != "cross-reference":
                continue
            source = self.by_id[q["reference_from"]]
            target = self.by_id[q["relevant"][0]]
            lines = (ROOT / "corpus" / source["file"]).read_text().splitlines()
            start = source["line"] - 1
            end = min(
                [
                    s["line"] - 1
                    for s in self.sections
                    if s["file"] == source["file"] and s["line"] > source["line"]
                ]
                or [len(lines)]
            )
            section = "\n".join(lines[start:end])
            links = re.findall(r"\]\(([^)]+)\)", section)
            destinations = {urljoin(source["url"], link) for link in links}
            self.assertIn(target["url"], destinations, q["id"])


if __name__ == "__main__":
    unittest.main()
