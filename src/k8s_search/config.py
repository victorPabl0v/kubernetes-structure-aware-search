from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MODEL = "BAAI/bge-m3"
REVISION = "5617a9f61b028005a4858fdac845db406aefb181"
SIZE, STRIDE = 120, 90
PARENT_DECAY = 0.9
METHODS = ("baseline", "structure")
