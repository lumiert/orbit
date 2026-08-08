from __future__ import annotations

from app.database.connection import db_session


def _get_audio_duration_ms(file_path):
    """Lê a duração real do arquivo de áudio (em milissegundos) via
    mutagen. Se a lib não estiver instalada ou o arquivo não puder
    ser lido, retorna 0 (mesmo comportamento de antes, só que agora
    isso é a exceção e não a regra).

    Requer: pip install mutagen
    """

    try:
        from mutagen import File as MutagenFile
    except ImportError:
        return 0

    try:
        audio = MutagenFile(file_path)

        if audio is None or audio.info is None:
            return 0

        return int(audio.info.length * 1000)

    except Exception:
        return 0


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
    # ÁUDIOS POR DIA DA SEMANA
    # =========================================================
    # weekly_schedule(id, weekday, position, media_id): cada linha é
    # um áudio numa posição específica da lista daquele dia.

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

    def backfill_missing_durations(self):
        """Recalcula media_items.duration para os itens que estão
        com 0 -- provavelmente cadastrados antes da correção do bug
        que deixava de gravar a duração real do áudio. Rode uma vez
        (ex: num script avulso) para consertar o histórico.

        Retorna quantos itens foram atualizados com sucesso.
        """

        with db_session(self.config) as conn:

            rows = conn.execute(
                """
                SELECT id, file_path
                FROM media_items
                WHERE duration = 0
                """
            ).fetchall()

            updated = 0

            for row in rows:
                duration_ms = _get_audio_duration_ms(row["file_path"])

                if duration_ms > 0:
                    conn.execute(
                        """
                        UPDATE media_items
                        SET duration = ?
                        WHERE id = ?
                        """,
                        (duration_ms, row["id"])
                    )
                    updated += 1

        return updated

    def add_program(self, title, file_path, duration=0):
        """Cadastra um programa: um media_items do tipo 'program'
        (mesma lógica de uma música -- título + arquivo + duração --
        só categorizado como programa).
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

    def _renumber_weekday(self, conn, weekday, ordered_ids):
        """Reatribui position = 0, 1, 2... sequencialmente, na ordem
        de ordered_ids, para todos os itens de um dia da semana.

        Feito em DOIS passos: primeiro manda tudo para slots
        negativos únicos (nunca colidem entre si nem com o que já
        existe), depois atribui a position final positiva -- que
        nesse ponto está garantidamente livre. Isso substitui os
        shifts incrementais (que quebravam com IntegrityError se a
        ordem de processamento das linhas não fosse a esperada, ou
        se já houvesse position corrompida/duplicada no banco) por
        algo que sempre recalcula do zero e se auto-corrige.
        """

        for index, item_id in enumerate(ordered_ids):
            conn.execute(
                """
                UPDATE weekly_schedule
                SET position = ?
                WHERE id = ?
                """,
                (-(index + 1), item_id)
            )

        for index, item_id in enumerate(ordered_ids):
            conn.execute(
                """
                UPDATE weekly_schedule
                SET position = ?
                WHERE id = ?
                """,
                (index, item_id)
            )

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
                duration_ms = _get_audio_duration_ms(file_path)

                conn.execute(
                    """
                    INSERT INTO media_items (
                        type,
                        title,
                        file_path,
                        duration
                    )
                    VALUES (?, ?, ?, ?)
                    """,
                    (
                        media_type,
                        title,
                        file_path,
                        duration_ms,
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

            existing_ids = [
                row["id"]
                for row in conn.execute(
                    """
                    SELECT id

                    FROM weekly_schedule

                    WHERE weekday = ?

                    ORDER BY position, id
                    """,
                    (weekday,)
                ).fetchall()
            ]

            position = max(0, min(position, len(existing_ids)))

            # Placeholder bem fora da faixa que _renumber_weekday usa
            # (-1..-n na fase negativa, 0..n-1 na fase final) -- não
            # pode colidir com nenhum valor que o renumerador vai
            # atribuir logo em seguida.
            NEW_ROW_PLACEHOLDER = 2_000_000_000

            cursor = conn.execute(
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
                    NEW_ROW_PLACEHOLDER,
                    media_id,
                )
            )

            new_id = cursor.lastrowid

            ordered_ids = (
                existing_ids[:position]
                + [new_id]
                + existing_ids[position:]
            )

            self._renumber_weekday(conn, weekday, ordered_ids)

        return True

    # =========================================================
    # REORDENAÇÃO
    # =========================================================

    def move_item(
        self,
        item_id,
        new_weekday,
        new_position,
    ):

        with db_session(self.config) as conn:

            item = conn.execute(
                """
                SELECT
                    weekday,
                    position

                FROM weekly_schedule

                WHERE id = ?
                """,
                (item_id,)
            ).fetchone()

            if item is None:
                return False

            old_weekday = item["weekday"]

            # ----------------------------------------------------
            # LISTA DO DIA DE ORIGEM
            # ----------------------------------------------------

            old_day_ids = [
                row["id"]
                for row in conn.execute(
                    """
                    SELECT id

                    FROM weekly_schedule

                    WHERE weekday = ?

                    ORDER BY position, id
                    """,
                    (old_weekday,)
                ).fetchall()
            ]

            if item_id not in old_day_ids:
                return False

            old_day_ids.remove(item_id)

            # ----------------------------------------------------
            # MESMO DIA
            # ----------------------------------------------------

            if new_weekday == old_weekday:

                new_position = max(
                    0,
                    min(
                        new_position,
                        len(old_day_ids)
                    )
                )

                old_day_ids.insert(
                    new_position,
                    item_id
                )

                self._renumber_weekday(
                    conn,
                    old_weekday,
                    old_day_ids
                )

                return True

            # ----------------------------------------------------
            # OUTRO DIA
            # ----------------------------------------------------

            target_ids = [
                row["id"]
                for row in conn.execute(
                    """
                    SELECT id

                    FROM weekly_schedule

                    WHERE weekday = ?

                    ORDER BY position, id
                    """,
                    (new_weekday,)
                ).fetchall()
            ]

            new_position = max(
                0,
                min(
                    new_position,
                    len(target_ids)
                )
            )

            target_ids.insert(
                new_position,
                item_id
            )

            # ----------------------------------------------------
            # TIRA O ITEM DA POSIÇÃO ANTIGA ANTES DE MUDAR O DIA
            #
            # Isso evita:
            #
            # UNIQUE constraint failed:
            # weekly_schedule.weekday,
            # weekly_schedule.position
            # ----------------------------------------------------

            TEMP_POSITION = 2_000_000_000

            conn.execute(
                """
                UPDATE weekly_schedule

                SET position = ?

                WHERE id = ?
                """,
                (
                    TEMP_POSITION,
                    item_id,
                )
            )

            # Agora o item pode mudar de dia sem colidir
            # com nenhuma posição existente no destino.

            conn.execute(
                """
                UPDATE weekly_schedule

                SET weekday = ?

                WHERE id = ?
                """,
                (
                    new_weekday,
                    item_id,
                )
            )

            # ----------------------------------------------------
            # RENUMERA O DIA DE DESTINO
            # ----------------------------------------------------

            self._renumber_weekday(
                conn,
                new_weekday,
                target_ids
            )

            # ----------------------------------------------------
            # RENUMERA O DIA DE ORIGEM
            # ----------------------------------------------------

            self._renumber_weekday(
                conn,
                old_weekday,
                old_day_ids
            )

            return True

