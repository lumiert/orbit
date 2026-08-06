from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator


PROJECT_ROOT = Path(__file__).resolve().parents[2]


def resolve_db_path(config: dict) -> Path:
	db_value = config.get("database", {}).get("path", "./data/orbit.db")
	db_path = Path(db_value)
	if not db_path.is_absolute():
		db_path = PROJECT_ROOT / db_path
	db_path.parent.mkdir(parents=True, exist_ok=True)
	return db_path


def get_connection(config: dict) -> sqlite3.Connection:
	connection = sqlite3.connect(resolve_db_path(config))
	connection.row_factory = sqlite3.Row
	connection.execute("PRAGMA foreign_keys = ON;")
	return connection


@contextmanager
def db_session(config: dict) -> Iterator[sqlite3.Connection]:
	conn = get_connection(config)
	try:
		yield conn
		conn.commit()
	except Exception:
		conn.rollback()
		raise
	finally:
		conn.close()

