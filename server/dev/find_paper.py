"""Print OpenAlex ids of papers whose title starts with any of the given prefixes (read-only).
    server/.venv python server/dev/find_paper.py "GUARD: Anomaly" "FineART" """
import sqlite3
import sys
from pathlib import Path

db = Path(__file__).resolve().parents[2] / "data" / "paperscroll.db"
con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
for prefix in sys.argv[1:]:
    for pid, title in con.execute("SELECT id, title FROM papers WHERE title LIKE ?", (prefix + "%",)):
        print(pid, "|", title)
