from __future__ import annotations

from app.database.connection import db_session

SCHEMA_SQL = """

-- Configurações gerais da aplicação
CREATE TABLE IF NOT EXISTS settings (

    key TEXT PRIMARY KEY,

    value TEXT NOT NULL,

    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP

);



-- Programas da rádio
CREATE TABLE IF NOT EXISTS programs (

    id INTEGER PRIMARY KEY AUTOINCREMENT,

    name TEXT NOT NULL UNIQUE,

    description TEXT DEFAULT '',

    category TEXT DEFAULT 'program',

    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP

);



-- Grade semanal
CREATE TABLE IF NOT EXISTS weekly_schedule (

    id INTEGER PRIMARY KEY AUTOINCREMENT,

    weekday INTEGER NOT NULL
        CHECK (weekday BETWEEN 0 AND 6),

    start_time TEXT NOT NULL,

    end_time TEXT NOT NULL,

    program_id INTEGER NOT NULL,

    is_recorded INTEGER NOT NULL DEFAULT 0,

    notes TEXT DEFAULT '',

    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,


    FOREIGN KEY(program_id)
        REFERENCES programs(id)
        ON DELETE CASCADE,


    UNIQUE(weekday, start_time)

);



-- Biblioteca de mídias
-- Música, vinheta, comercial, locução
CREATE TABLE IF NOT EXISTS media_items (

    id INTEGER PRIMARY KEY AUTOINCREMENT,

    type TEXT NOT NULL CHECK (
        type IN (
            'music',
            'jingle',
            'commercial',
            'voice'
        )
    ),

    title TEXT NOT NULL,

    artist TEXT DEFAULT '',

    file_path TEXT NOT NULL,

    duration INTEGER DEFAULT 0,

    metadata TEXT DEFAULT '',

    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP

);



-- Blocos automáticos futuros
-- Ex: "House 2000", "Rock clássico"
CREATE TABLE IF NOT EXISTS music_blocks (

    id INTEGER PRIMARY KEY AUTOINCREMENT,

    name TEXT NOT NULL UNIQUE,

    description TEXT DEFAULT '',

    rules TEXT DEFAULT '',

    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP

);



-- Itens dentro do roteiro
CREATE TABLE IF NOT EXISTS schedule_items (

    id INTEGER PRIMARY KEY AUTOINCREMENT,

    schedule_id INTEGER NOT NULL,

    position INTEGER NOT NULL,


    type TEXT NOT NULL CHECK (
        type IN (
            'music',
            'jingle',
            'commercial',
            'voice',
            'block'
        )
    ),


    source TEXT NOT NULL DEFAULT 'manual' CHECK (
        source IN (
            'manual',
            'automatic'
        )
    ),


    media_id INTEGER,


    music_block_id INTEGER,


    title TEXT DEFAULT '',


    duration INTEGER DEFAULT 0,


    notes TEXT DEFAULT '',


    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,


    FOREIGN KEY(schedule_id)
        REFERENCES weekly_schedule(id)
        ON DELETE CASCADE,


    FOREIGN KEY(media_id)
        REFERENCES media_items(id)
        ON DELETE SET NULL,


    FOREIGN KEY(music_block_id)
        REFERENCES music_blocks(id)
        ON DELETE SET NULL,


    UNIQUE(schedule_id, position)

);



-- Estado atual do sistema
CREATE TABLE IF NOT EXISTS runtime_state (

    key TEXT PRIMARY KEY,

    value TEXT NOT NULL,

    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP

);

"""

def init_db(config: dict) -> None:

    with db_session(config) as conn:

        conn.executescript(
            SCHEMA_SQL
        )


        conn.execute(
            """
            INSERT OR IGNORE INTO settings
            (
                key,
                value
            )
            VALUES
            (
                'schedule_mode',
                'semi'
            )
            """
        )