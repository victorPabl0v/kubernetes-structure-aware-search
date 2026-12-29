import re
from urllib.parse import urljoin

from .config import ROOT

FILES = {
    "pods": ("pods.md", "pods/"),
    "pod-lifecycle": ("pod-lifecycle.md", "pods/pod-lifecycle/"),
    "init-containers": ("init-containers.md", "pods/init-containers/"),
    "deployment": ("deployment.md", "controllers/deployment/"),
    "replicaset": ("replicaset.md", "controllers/replicaset/"),
    "statefulset": ("statefulset.md", "controllers/statefulset/"),
}
BASE = "https://kubernetes.io/docs/concepts/workloads/"


def shortcode_text(match):
    tag = match.group()[3:-3].strip()
    if not tag.startswith("glossary_tooltip"):
        return " "
    for field in ('text="', 'term_id="'):
        if field in tag:
            value = tag.split(field, 1)[1].split('"', 1)[0]
            return value.replace("-", " ")
    return " "


def markdown_links(text, include_images=False):
    parts = text.split("[")
    for previous, part in zip(parts, parts[1:]):
        if not include_images and previous.endswith("!"):
            continue
        label, separator, rest = part.partition("](")
        if separator and "]" not in label and ")" in rest:
            yield label, rest.split(")", 1)[0]


def clean(text):
    text = re.sub("<!--.*?-->", " ", text, flags=re.DOTALL)
    text = re.sub("{{<.*?>}}", shortcode_text, text, flags=re.DOTALL)
    text = re.sub("{{%.*?%}}", shortcode_text, text, flags=re.DOTALL)
    for label, url in markdown_links(text, include_images=True):
        link = f"[{label}]({url})"
        text = text.replace("!" + link, label).replace(link, label)
    text = re.sub("<[^>]+>", " ", text)
    return " ".join(text.split())


def heading(line):
    marks, space, title = line.partition(" ")
    if not space or marks not in ("##", "###", "####", "#####", "######"):
        return None

    title = title.strip().rstrip("#").strip()
    if "{{" in title:
        title = "What’s next"
    title, _, anchor = title.partition("{#")
    title = title.strip().replace("`", "")
    if anchor:
        anchor = anchor.rstrip("}")
    else:
        words = "".join(c for c in title.lower() if c.isalnum() or c in " -_")
        anchor = "-".join(words.split())
    return len(marks), title, anchor


def parse_corpus():
    sections = []
    for key, (filename, urlpath) in FILES.items():
        sections.extend(parse_page(key, filename, urlpath))
    resolve_links(sections)
    return sections


def resolve_links(sections):
    by_url = {section["url"]: section["id"] for section in sections}
    for section in sections:
        links = {}
        for label, href in section.pop("raw_links"):
            target = by_url.get(urljoin(section["url"], href))
            if target and target != section["id"]:
                links.setdefault(target, clean(label).strip("`"))
        section["links"] = links


def parse_page(key: str, filename: str, urlpath: str) -> list[dict]:
    lines = (ROOT / "corpus" / filename).read_text(encoding="utf8").splitlines()
    if not lines or lines[0] != "---" or "---" not in lines[1:]:
        raise ValueError(f"Unexpected front matter in {filename}")
    start = lines.index("---", 1)
    root = {
        "id": key,
        "title": key.replace("-", " ").title(),
        "parent": None,
        "url": BASE + urlpath,
        "file": filename,
        "line": start + 2,
        "text": "",
        "raw_links": [],
    }
    sections = [root]
    stack = [(1, root)]
    body = []
    current = root
    fence = None
    seen = set()
    for lineno, line in enumerate(lines[start + 1 :], start + 2):
        marker = line.lstrip()[:3]
        if marker in ("```", "~~~"):
            if fence is None:
                fence = marker
            elif fence == marker:
                fence = None
            continue
        if fence:
            body.append(line)
            continue

        header = heading(line)
        if not header:
            current["raw_links"].extend(markdown_links(line))
            body.append(line)
            continue

        current["text"] = clean("\n".join(body))
        body = []
        level, title, anchor = header
        if anchor in seen:
            raise ValueError(f"Duplicate anchor {filename}#{anchor}")
        seen.add(anchor)
        while stack[-1][0] >= level:
            stack.pop()
        current = {
            "id": key + "#" + anchor,
            "title": title,
            "parent": stack[-1][1]["id"],
            "url": BASE + urlpath + "#" + anchor,
            "file": filename,
            "line": lineno,
            "text": "",
            "raw_links": [],
        }
        sections.append(current)
        stack.append((level, current))
    current["text"] = clean("\n".join(body))
    return sections
