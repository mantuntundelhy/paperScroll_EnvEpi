"""A few recent papers whose arXiv HTML had no usable figure (fig_state 2), read-only.
    server/.venv python server/dev/find_nofig.py [DATA_DIR]"""
import sqlite3
import sys
from pathlib import Path

data = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[2] / "data"
con = sqlite3.connect(f"file:{data / 'paperscroll.db'}?mode=ro", uri=True)
for pid, title in con.execute("SELECT id, title FROM papers WHERE fig_state=2 ORDER BY published DESC LIMIT 5"):
    print(pid, "|", title[:80])
print("counts by fig_state:", con.execute("SELECT fig_state, COUNT(*) FROM papers GROUP BY fig_state").fetchall())
