from __future__ import annotations

from server.database.connection import db_session


SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS programs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    description TEXT DEFAULT '',
    category TEXT DEFAULT 'program',
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS weekly_schedule (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    weekday INTEGER NOT NULL CHECK (weekday BETWEEN 0 AND 6),
    start_time TEXT NOT NULL,
    end_time TEXT NOT NULL,
    program_id INTEGER NOT NULL,
    is_recorded INTEGER NOT NULL DEFAULT 0,
    notes TEXT DEFAULT '',
    FOREIGN KEY(program_id) REFERENCES programs(id) ON DELETE CASCADE,
    UNIQUE(weekday, start_time)
);

CREATE TABLE IF NOT EXISTS music_genres (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    folder_path TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS music_blocks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    genre_id INTEGER NOT NULL,
    description TEXT DEFAULT '',
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(genre_id) REFERENCES music_genres(id) ON DELETE RESTRICT
);

CREATE TABLE IF NOT EXISTS weekly_music_schedule (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    weekday INTEGER NOT NULL CHECK (weekday BETWEEN 0 AND 6),
    start_time TEXT NOT NULL,
    end_time TEXT NOT NULL,
    music_block_id INTEGER NOT NULL,
    is_recorded INTEGER NOT NULL DEFAULT 0,
    notes TEXT DEFAULT '',
    FOREIGN KEY(music_block_id) REFERENCES music_blocks(id) ON DELETE CASCADE,
    UNIQUE(weekday, start_time)
);

CREATE TABLE IF NOT EXISTS runtime_state (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
"""


def init_db(config: dict) -> None:
    with db_session(config) as conn:
        conn.executescript(SCHEMA_SQL)
