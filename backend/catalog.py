"""Read-only access to the original project inputs and experimental evidence."""
import csv
import json
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"

ALGORITHMS = [
    {"id": "naive", "name": "Naïve", "description": "Try every alignment, stop at the first mismatch.", "time": "O(nm)", "space": "O(1)", "color": "#e7a05b"},
    {"id": "rabin_karp", "name": "Rabin–Karp", "description": "Roll a hash across the text, then verify each hash hit.", "time": "O(nm)", "space": "O(1)", "color": "#a68ef4"},
    {"id": "kmp", "name": "KMP", "description": "Reuse matching prefixes instead of rescanning the text.", "time": "O(n + m)", "space": "O(m)", "color": "#7bd6b0"},
]
FAMILIES = [
    {"id": "natural_english", "name": "English prose", "description": "ASCII-normalized Moby-Dick, Project Gutenberg #2701."},
    {"id": "random_sigma2", "name": "Binary alphabet", "description": "Uniform random text over a and b."},
    {"id": "random_sigma4", "name": "DNA alphabet", "description": "Uniform random text over A, C, G and T."},
    {"id": "random_sigma26", "name": "26-letter alphabet", "description": "Uniform random lowercase English letters."},
    {"id": "adverse_unary", "name": "Adverse repetition", "description": "Repeated a characters, with a matching or near-matching pattern."},
    {"id": "repeated_prefix", "name": "Repeated prefixes", "description": "Repeated aaab blocks with overlapping prefixes."},
]


@lru_cache(maxsize=8)
def read_json(name: str):
    return json.loads((DATA / name).read_text(encoding="utf-8"))


@lru_cache(maxsize=8)
def read_csv(name: str) -> list[dict]:
    rows = []
    with (DATA / name).open(encoding="utf-8", newline="") as stream:
        for row in csv.DictReader(stream):
            converted = {}
            for key, value in row.items():
                if value == "":
                    converted[key] = None
                elif value in ("True", "False"):
                    converted[key] = value == "True"
                else:
                    try:
                        converted[key] = float(value) if "." in value else int(value)
                    except ValueError:
                        converted[key] = value
            rows.append(converted)
    return rows


@lru_cache(maxsize=1)
def server_log() -> str:
    return (DATA / "server_log.txt").read_text(encoding="ascii")
