"""Initialize the authorized shared registry without modifying legacy observations."""
import argparse
import sqlite3
from pathlib import Path

TABLES = ("territories", "sources", "satellite_observations",
          "meteorological_observations", "institutional_observations", "deltax_results")

def initialize(path):
    db = sqlite3.connect(path)
    try:
        db.execute("PRAGMA foreign_keys=ON")
        db.executescript(Path(__file__).with_name("shared_registry_schema.sql").read_text(encoding="utf-8"))
        found = {r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        if not set(TABLES) <= found:
            raise RuntimeError("Missing registry tables")
        if db.execute("PRAGMA foreign_key_check").fetchall():
            raise RuntimeError("Foreign key integrity failure")
        if db.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
            raise RuntimeError("Database integrity failure")
        return {t: db.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] for t in TABLES}
    finally:
        db.close()

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("database", type=Path)
    args = parser.parse_args()
    print(initialize(args.database))
