from __future__ import annotations

from app.database.connection import db_session

class DatabaseRepository:

    def __init__(self, config):
        self.config = config

    # ---------------------
    # SETTINGS
    # ---------------------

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
                INSERT INTO settings(key, value)

                VALUES(?, ?)

                ON CONFLICT(key)
                DO UPDATE SET
                    value = excluded.value,
                    updated_at = CURRENT_TIMESTAMP
                """,
                (key, value)
            )



    # ---------------------
    # PROGRAMAS
    # ---------------------

    def get_week_schedule(self, weekday):

        with db_session(self.config) as conn:

            rows = conn.execute(
                """
                SELECT
                    weekly_schedule.id,
                    weekly_schedule.start_time,
                    weekly_schedule.end_time,
                    programs.name

                FROM weekly_schedule

                JOIN programs
                ON programs.id = weekly_schedule.program_id

                WHERE weekday = ?

                ORDER BY start_time
                """,
                (weekday,)
            ).fetchall()


        return rows



    def add_program(self, name):

        with db_session(self.config) as conn:

            conn.execute(
                """
                INSERT INTO programs(name)
                VALUES(?)
                """,
                (name,)
            )



    # ---------------------
    # ROTEIROS
    # ---------------------

    def get_schedule_items(self, schedule_id):

        with db_session(self.config) as conn:

            rows = conn.execute(
                """
                SELECT *

                FROM schedule_items

                WHERE schedule_id = ?

                ORDER BY position
                """,
                (schedule_id,)
            ).fetchall()


        return rows