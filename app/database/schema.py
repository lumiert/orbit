from __future__ import annotations

from app.database.connection import db_session

SCHEMA_SQL = """
-- =========================================================
-- CONFIGURAÇÕES GERAIS
-- =========================================================

CREATE TABLE IF NOT EXISTS settings (
    key         TEXT PRIMARY KEY,
    value       TEXT NOT NULL,
    updated_at  TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- =========================================================
-- BIBLIOTECA DE MÍDIAS
-- =========================================================
-- 'Programa' não tem tabela própria: é um media_items do tipo
-- 'program' (mesma ideia de uma música -- título, arquivo, duração
-- -- só categorizado como programa em vez de música).

CREATE TABLE IF NOT EXISTS media_items (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,

    type        TEXT NOT NULL CHECK (
                    type IN (
                        'music',
                        'jingle',
                        'overlay',
                        'commercial',
                        'program',
                        'recording'
                    )
                ),

    title       TEXT NOT NULL,
    artist      TEXT DEFAULT '',
    file_path   TEXT NOT NULL UNIQUE,
    duration    INTEGER NOT NULL DEFAULT 0,
    metadata    TEXT DEFAULT '',
    created_at  TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- =========================================================
-- GRADE SEMANAL
-- =========================================================

CREATE TABLE IF NOT EXISTS weekly_schedule (
    id INTEGER PRIMARY KEY AUTOINCREMENT,

    weekday INTEGER NOT NULL
        CHECK (weekday BETWEEN 0 AND 6),

    position INTEGER NOT NULL,

    media_id INTEGER NOT NULL,

    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (media_id)
        REFERENCES media_items(id)
        ON DELETE CASCADE,

    UNIQUE (weekday, position)
);

-- =========================================================
-- BLOCOS MUSICAIS AUTOMÁTICOS
-- =========================================================

CREATE TABLE IF NOT EXISTS music_blocks (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    name         TEXT NOT NULL UNIQUE,
    description  TEXT DEFAULT '',
    rules        TEXT DEFAULT '',
    created_at   TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- =========================================================
-- ITENS DOS ROTEIROS SEMIAUTOMÁTICOS
-- =========================================================

CREATE TABLE IF NOT EXISTS semi_schedule_items (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,

    schedule_id     INTEGER NOT NULL,
    position        INTEGER NOT NULL,

    type            TEXT NOT NULL CHECK (
                        type IN (
                            'music',
                            'jingle',
                            'commercial',
                            'voice',
                            'block'
                        )
                    ),

    source          TEXT NOT NULL DEFAULT 'manual'
                    CHECK (
                        source IN (
                            'manual',
                            'automatic'
                        )
                    ),

    media_id        INTEGER,
    music_block_id  INTEGER,
    notes           TEXT DEFAULT '',
    created_at      TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (schedule_id)
        REFERENCES weekly_schedule(id)
        ON DELETE CASCADE,

    FOREIGN KEY (media_id)
        REFERENCES media_items(id)
        ON DELETE SET NULL,

    FOREIGN KEY (music_block_id)
        REFERENCES music_blocks(id)
        ON DELETE SET NULL,

    UNIQUE (schedule_id, position)
);

-- =========================================================
-- ESTADO DE EXECUÇÃO
-- =========================================================

CREATE TABLE IF NOT EXISTS runtime_state (
    key         TEXT PRIMARY KEY,
    value       TEXT NOT NULL,
    updated_at  TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
"""


def init_db(config: dict) -> None:
    """Cria (se necessário) todas as tabelas do schema e garante as
    configurações padrão iniciais."""
    with db_session(config) as conn:
        conn.executescript(SCHEMA_SQL)
        conn.execute(
            """
            INSERT OR IGNORE INTO settings (key, value)
            VALUES ('schedule_mode', 'semi')
            """
        )