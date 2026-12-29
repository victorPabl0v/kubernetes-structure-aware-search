from itertools import groupby
from operator import itemgetter

from .config import SIZE, STRIDE


def chunks(sections: list[dict], structured: bool) -> list[dict]:
    key = "id" if structured else "file"
    result = []
    for _, group in groupby(sections, key=itemgetter(key)):
        result.extend(windows(group))
    return result


def windows(sections):
    words, owners = [], []
    for section in sections:
        tokens = (section["title"] + " " + section["text"]).split()
        words.extend(tokens)
        owners.extend([section["id"]] * len(tokens))

    for start in range(0, len(words), STRIDE):
        end = start + SIZE
        yield {
            "text": " ".join(words[start:end]),
            "ids": list(dict.fromkeys(owners[start:end])),
        }
        if end >= len(words):
            break
