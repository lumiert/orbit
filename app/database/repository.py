from __future__ import annotations

from app.database.connection import db_session


class DatabaseRepository:

    def __init__(self, config):
        self.config = config

    # =========================================================
    # SETTINGS
    # =========================================================

    def get_setting(self, key):

        with db_session(self.config) as conn:

            result = conn.execute(
                """
                SELECT value
                FROM settings
                WHERE key = ?
                """,
                (key,)
            ).fetchone()

        if result:
            return result["value"]

        return None

    def set_setting(self, key, value):

        with db_session(self.config) as conn:

            conn.execute(
                """
                INSERT INTO settings (
                    key,
                    value
                )
                VALUES (?, ?)

                ON CONFLICT(key)
                DO UPDATE SET
                    value = excluded.value,
                    updated_at = CURRENT_TIMESTAMP
                """,
                (key, value)
            )

    # =========================================================
    # MEDIA
    # =========================================================

    def get_media_by_path(self, file_path):

        with db_session(self.config) as conn:

            row = conn.execute(
                """
                SELECT
                    id,
                    type,
                    title,
                    artist,
                    file_path,
                    duration,
                    metadata

                FROM media_items

                WHERE file_path = ?
                """,
                (file_path,)
            ).fetchone()

        return row

    def get_music_path(self):
        return self.get_setting("music_path")

    def get_jingle_path(self):
        return self.get_setting("jingle_path")

    def get_overlay_path(self):
        return self.get_setting("overlay_path")

    def get_program_path(self):
        return self.get_setting("program_path")

    def get_ad_path(self):
        return self.get_setting("ad_path")

    def get_recording_path(self):
        return self.get_setting("recording_path")

    # =========================================================
    # PROGRAMAS / GRADE SEMANAL
    # =========================================================

    def get_week_schedule(self, weekday):

        with db_session(self.config) as conn:

            rows = conn.execute(
                """
                SELECT
                    weekly_schedule.id,
                    weekly_schedule.weekday,
                    weekly_schedule.position,
                    weekly_schedule.media_id,

                    media_items.type,
                    media_items.title,
                    media_items.artist,
                    media_items.file_path,
                    media_items.duration

                FROM weekly_schedule

                JOIN media_items
                ON media_items.id =
                weekly_schedule.media_id

                WHERE weekly_schedule.weekday = ?

                ORDER BY
                    weekly_schedule.position
                """,
                (weekday,)
            ).fetchall()

        return rows

    def add_program(self, title, file_path, duration=0):
        """Cadastra um programa: um media_items do tipo 'program'
        (mesma lógica de uma música -- título + arquivo + duração --
        só que categorizado como programa para poder ser usado em
        weekly_schedule.program_id).
        """

        with db_session(self.config) as conn:

            conn.execute(
                """
                INSERT INTO media_items (
                    type,
                    title,
                    file_path,
                    duration
                )
                VALUES ('program', ?, ?, ?)
                """,
                (title, file_path, duration)
            )

    # =========================================================
    # ROTEIRO SEMIAUTOMÁTICO
    # =========================================================

    def get_schedule_items(self, schedule_id):

        with db_session(self.config) as conn:

            rows = conn.execute(
                """
                SELECT
                    semi_schedule_items.id,
                    semi_schedule_items.schedule_id,
                    semi_schedule_items.position,
                    semi_schedule_items.type,
                    semi_schedule_items.source,
                    semi_schedule_items.media_id,
                    semi_schedule_items.music_block_id,
                    semi_schedule_items.notes,

                    media_items.title,
                    media_items.artist,
                    media_items.file_path,
                    media_items.duration

                FROM semi_schedule_items

                LEFT JOIN media_items
                ON media_items.id =
                semi_schedule_items.media_id

                WHERE semi_schedule_items.schedule_id = ?

                ORDER BY semi_schedule_items.position
                """,
                (schedule_id,)
            ).fetchall()

        return rows

    def add_media_to_schedule(
        self,
        weekday,
        file_path,
        position,
    ):

        with db_session(self.config) as conn:

            media = conn.execute(
                """
                SELECT
                    id,
                    title,
                    type,
                    duration

                FROM media_items

                WHERE file_path = ?
                """,
                (file_path,)
            ).fetchone()

            if media is None:

                from pathlib import Path

                path = Path(file_path)

                media_type = "music"
                title = path.stem

                conn.execute(
                    """
                    INSERT INTO media_items (
                        type,
                        title,
                        file_path
                    )
                    VALUES (?, ?, ?)
                    """,
                    (
                        media_type,
                        title,
                        file_path,
                    )
                )

                media = conn.execute(
                    """
                    SELECT
                        id,
                        title,
                        type,
                        duration

                    FROM media_items

                    WHERE file_path = ?
                    """,
                    (file_path,)
                ).fetchone()

            media_id = media["id"]

            count_result = conn.execute(
                """
                SELECT
                    COUNT(*) AS total

                FROM weekly_schedule

                WHERE weekday = ?
                """,
                (weekday,)
            ).fetchone()

            total = count_result["total"]

            if position < 0:
                position = 0

            if position > total:
                position = total

            conn.execute(
                """
                UPDATE weekly_schedule

                SET position = position + 1

                WHERE weekday = ?
                AND position >= ?
                """,
                (
                    weekday,
                    position,
                )
            )

            conn.execute(
                """
                INSERT INTO weekly_schedule (
                    weekday,
                    position,
                    media_id
                )
                VALUES (?, ?, ?)
                """,
                (
                    weekday,
                    position,
                    media_id,
                )
            )

        return True

    # =========================================================
    # DURAÇÃO DO ROTEIRO
    # =========================================================

    def get_schedule_duration(self, schedule_id):

        with db_session(self.config) as conn:

            result = conn.execute(
                """
                SELECT
                    COALESCE(
                        SUM(media_items.duration),
                        0
                    ) AS duration

                FROM semi_schedule_items

                JOIN media_items
                ON media_items.id =
                semi_schedule_items.media_id

                WHERE semi_schedule_items.schedule_id = ?
                """,
                (schedule_id,)
            ).fetchone()

        return result["duration"]

    # =========================================================
    # REORDENAÇÃO
    # =========================================================

    def move_schedule_item(
        self,
        item_id,
        new_position,
    ):

        with db_session(self.config) as conn:

            item = conn.execute(
                """
                SELECT
                    schedule_id,
                    position

                FROM semi_schedule_items

                WHERE id = ?
                """,
                (item_id,)
            ).fetchone()

            if item is None:
                return False

            schedule_id = item["schedule_id"]
            old_position = item["position"]

            if old_position == new_position:
                return True

            total_result = conn.execute(
                """
                SELECT COUNT(*) AS total

                FROM semi_schedule_items

                WHERE schedule_id = ?
                """,
                (schedule_id,)
            ).fetchone()

            total = total_result["total"]

            if new_position < 0:
                new_position = 0

            if new_position >= total:
                new_position = total - 1

            if new_position > old_position:

                # Mesmo cuidado do add_media_to_schedule: shift em
                # dois passos via negativos para nunca colidir com a
                # UNIQUE(schedule_id, position) no meio do caminho.
                conn.execute(
                    """
                    UPDATE semi_schedule_items

                    SET position = -(position - 1)

                    WHERE schedule_id = ?

                    AND position > ?

                    AND position <= ?
                    """,
                    (
                        schedule_id,
                        old_position,
                        new_position,
                    )
                )

                conn.execute(
                    """
                    UPDATE semi_schedule_items

                    SET position = -position

                    WHERE schedule_id = ?
                    AND position < 0
                    """,
                    (schedule_id,)
                )

            else:

                conn.execute(
                    """
                    UPDATE semi_schedule_items

                    SET position = -(position + 1)

                    WHERE schedule_id = ?

                    AND position >= ?

                    AND position < ?
                    """,
                    (
                        schedule_id,
                        new_position,
                        old_position,
                    )
                )

                conn.execute(
                    """
                    UPDATE semi_schedule_items

                    SET position = -position

                    WHERE schedule_id = ?
                    AND position < 0
                    """,
                    (schedule_id,)
                )

            conn.execute(
                """
                UPDATE semi_schedule_items

                SET position = ?

                WHERE id = ?
                """,
                (
                    new_position,
                    item_id,
                )
            )

        return True