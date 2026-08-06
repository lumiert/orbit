from __future__ import annotations

import argparse
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Any

from server.core.config import load_effective_config
from server.database.connection import db_session


WEEKDAYS = {
	"monday": 0,
	"tuesday": 1,
	"wednesday": 2,
	"thursday": 3,
	"friday": 4,
	"saturday": 5,
	"sunday": 6,
}

WEEKDAY_NAMES = {value: key for key, value in WEEKDAYS.items()}

MODE_ALIASES = {
	"live": 0,
	"ao-vivo": 0,
	"ao_vivo": 0,
	"recorded": 1,
	"gravada": 1,
}


def register(subparsers: argparse._SubParsersAction) -> None:
	parser = subparsers.add_parser("schedule", help="Programs and weekly schedule")
	schedule_subparsers = parser.add_subparsers(dest="schedule_command", required=True)

	add_program = schedule_subparsers.add_parser("add-program", help="Create or update program")
	add_program.add_argument("name", help="Program name")
	add_program.add_argument("--description", default="", help="Program description")
	add_program.add_argument("--category", default="program", help="Program category")
	add_program.set_defaults(handler=cmd_add_program)

	list_programs = schedule_subparsers.add_parser("list-programs", help="List registered programs")
	list_programs.set_defaults(handler=cmd_list_programs)

	set_slot = schedule_subparsers.add_parser("set-slot", help="Set weekly schedule slot")
	set_slot.add_argument("weekday", help="Weekday name (monday..sunday)")
	set_slot.add_argument("start", help="Start time (HH:MM)")
	set_slot.add_argument("end", help="End time (HH:MM)")
	set_slot.add_argument("program", help="Program name")
	mode_group = set_slot.add_mutually_exclusive_group()
	mode_group.add_argument(
		"--mode",
		choices=sorted(MODE_ALIASES.keys()),
		help="Playback mode: gravada/recorded or ao-vivo/live",
	)
	mode_group.add_argument("--recorded", action="store_true", help="Compatibility alias for recorded")
	mode_group.add_argument("--live", action="store_true", help="Force live mode")
	set_slot.add_argument("--notes", default="", help="Optional notes")
	set_slot.set_defaults(handler=cmd_set_slot)

	week = schedule_subparsers.add_parser("week", help="Show full weekly schedule")
	week.set_defaults(handler=cmd_list_week)

	day = schedule_subparsers.add_parser("day", help="Show schedule for a single day")
	day.add_argument("weekday", nargs="?", default=None, help="Weekday name (monday..sunday). Defaults to today")
	day.set_defaults(handler=cmd_list_day)

	add_music_block = schedule_subparsers.add_parser(
		"add-music-block",
		help="Create or update a music block linked to a music genre",
	)
	add_music_block.add_argument("name", help="Music block name")
	add_music_block.add_argument("--genre", required=True, help="Genre name")
	add_music_block.add_argument("--description", default="", help="Optional description")
	add_music_block.set_defaults(handler=cmd_add_music_block)

	list_music_blocks = schedule_subparsers.add_parser("list-music-blocks", help="List registered music blocks")
	list_music_blocks.set_defaults(handler=cmd_list_music_blocks)

	set_music_slot = schedule_subparsers.add_parser("set-music-slot", help="Set weekly schedule slot for a music block")
	set_music_slot.add_argument("weekday", help="Weekday name (monday..sunday)")
	set_music_slot.add_argument("start", help="Start time (HH:MM)")
	set_music_slot.add_argument("end", help="End time (HH:MM)")
	set_music_slot.add_argument("block", help="Music block name")
	# Compatibility-only options: for music blocks, these values are ignored.
	set_music_slot.add_argument("--mode", choices=sorted(MODE_ALIASES.keys()), help=argparse.SUPPRESS)
	set_music_slot.add_argument("--recorded", action="store_true", help=argparse.SUPPRESS)
	set_music_slot.add_argument("--live", action="store_true", help=argparse.SUPPRESS)
	set_music_slot.add_argument("--notes", default="", help="Optional notes")
	set_music_slot.set_defaults(handler=cmd_set_music_slot)

	edit_music_slot = schedule_subparsers.add_parser(
		"edit-music-slot",
		help="Edit a music slot by weekday and block name",
	)
	edit_music_slot.add_argument("weekday", help="Weekday name (monday..sunday)")
	edit_music_slot.add_argument("block", help="Music block name")
	edit_music_slot.add_argument("start", help="New start time (HH:MM)")
	edit_music_slot.add_argument("end", help="New end time (HH:MM)")
	edit_music_slot.add_argument(
		"--from-start",
		default=None,
		help="Optional current start time to disambiguate when block appears multiple times in the day",
	)
	edit_music_slot.add_argument("--notes", default=None, help="New notes value")
	edit_music_slot.add_argument("--clear-notes", action="store_true", help="Clear notes field")
	edit_music_slot.set_defaults(handler=cmd_edit_music_slot)

	remove_slot = schedule_subparsers.add_parser("remove-slot", help="Remove slot(s) from weekly schedule by day and start time")
	remove_slot.add_argument("weekday", help="Weekday name (monday..sunday, hoje/today)")
	remove_slot.add_argument("start", help="Start time (HH:MM)")
	remove_slot.add_argument(
		"--kind",
		choices=["all", "program", "music"],
		default="all",
		help="Which slot type to remove (default: all)",
	)
	remove_slot.set_defaults(handler=cmd_remove_slot)

	remove_music_block = schedule_subparsers.add_parser("remove-music-block", help="Remove a music block by name")
	remove_music_block.add_argument("name", help="Music block name")
	remove_music_block.set_defaults(handler=cmd_remove_music_block)

	clear_day = schedule_subparsers.add_parser("clear-day", help="Remove all schedule entries for a day")
	clear_day.add_argument("weekday", help="Weekday name (monday..sunday, hoje/today)")
	clear_day.add_argument(
		"--kind",
		choices=["all", "program", "music"],
		default="all",
		help="Which slot type to remove (default: all)",
	)
	clear_day.set_defaults(handler=cmd_clear_day)

	set_next_track = schedule_subparsers.add_parser(
		"set-next-track",
		help="Queue exact file path for the next track to be played",
	)
	set_next_track.add_argument("file_path", help="Path to media file")
	set_next_track.add_argument(
		"--now",
		action="store_true",
		help="Force this track to play immediately (interrupts current track)",
	)
	set_next_track.set_defaults(handler=cmd_set_next_track)

	skip_next = schedule_subparsers.add_parser(
		"skip-next",
		help="Advance playback pointer to next schedule block",
	)
	skip_next.set_defaults(handler=cmd_skip_next)


def cmd_add_program(args: argparse.Namespace) -> int:
	config = load_effective_config(args.system_config, args.user_config)

	with db_session(config) as conn:
		conn.execute(
			"""
			INSERT INTO programs (name, description, category)
			VALUES (?, ?, ?)
			ON CONFLICT(name) DO UPDATE SET
				description = excluded.description,
				category = excluded.category
			""",
			(args.name, args.description, args.category),
		)

	print(f"Program saved: {args.name}")
	return 0


def cmd_list_programs(args: argparse.Namespace) -> int:
	config = load_effective_config(args.system_config, args.user_config)

	with db_session(config) as conn:
		rows = conn.execute(
			"SELECT id, name, category, description FROM programs ORDER BY name"
		).fetchall()

	if not rows:
		print("No programs found.")
		return 0

	print("Programs:")
	for row in rows:
		print(f"- [{row['id']}] {row['name']} ({row['category']}) - {row['description']}")

	return 0


def cmd_set_slot(args: argparse.Namespace) -> int:
	weekday = WEEKDAYS.get(args.weekday.lower().strip())
	if weekday is None:
		valid = ", ".join(WEEKDAYS.keys())
		raise SystemExit(f"Invalid weekday '{args.weekday}'. Use one of: {valid}")

	config = load_effective_config(args.system_config, args.user_config)
	mode_value = _resolve_mode(args)
	with db_session(config) as conn:
		program = conn.execute(
			"SELECT id FROM programs WHERE name = ?",
			(args.program,),
		).fetchone()
		if not program:
			raise SystemExit(
				f"Program '{args.program}' not found. Use schedule add-program first."
			)

		conn.execute(
			"""
			INSERT INTO weekly_schedule (weekday, start_time, end_time, program_id, is_recorded, notes)
			VALUES (?, ?, ?, ?, ?, ?)
			ON CONFLICT(weekday, start_time) DO UPDATE SET
				end_time = excluded.end_time,
				program_id = excluded.program_id,
				is_recorded = excluded.is_recorded,
				notes = excluded.notes
			""",
			(weekday, args.start, args.end, program["id"], mode_value, args.notes),
		)

	mode_label = _mode_label(mode_value)
	print(f"Slot saved: {args.weekday} {args.start}-{args.end} -> {args.program} ({mode_label})")
	return 0


def cmd_list_week(args: argparse.Namespace) -> int:
	config = load_effective_config(args.system_config, args.user_config)

	with db_session(config) as conn:
		rows = _load_timeline(conn)

	if not rows:
		print("Weekly schedule is empty.")
		return 0

	print("Weekly schedule:")
	for row in rows:
		print(_format_timeline_row(row))

	return 0


def cmd_list_day(args: argparse.Namespace) -> int:
	weekday = _resolve_weekday(args.weekday)
	day_name = WEEKDAY_NAMES.get(weekday, str(weekday))

	config = load_effective_config(args.system_config, args.user_config)
	with db_session(config) as conn:
		rows = [row for row in _load_timeline(conn) if row["weekday"] == weekday]

	if not rows:
		print(f"No schedule entries for {day_name}.")
		return 0

	print(f"Schedule for {day_name}:")
	for row in rows:
		print(_format_timeline_row(row))

	return 0


def _resolve_weekday(raw_weekday: str | None) -> int:
	if raw_weekday is None:
		return datetime.now().weekday()

	value = raw_weekday.lower().strip()
	if value in {"today", "hoje"}:
		return datetime.now().weekday()

	weekday = WEEKDAYS.get(value)
	if weekday is None:
		valid = ", ".join(WEEKDAYS.keys())
		raise SystemExit(f"Invalid weekday '{raw_weekday}'. Use one of: {valid}, today, hoje")

	return weekday


def cmd_add_music_block(args: argparse.Namespace) -> int:
	config = load_effective_config(args.system_config, args.user_config)

	with db_session(config) as conn:
		genre = conn.execute(
			"SELECT id FROM music_genres WHERE name = ?",
			(args.genre,),
		).fetchone()
		if not genre:
			raise SystemExit(
				f"Genre '{args.genre}' not found. Use library add-genre first."
			)

		conn.execute(
			"""
			INSERT INTO music_blocks (name, genre_id, description)
			VALUES (?, ?, ?)
			ON CONFLICT(name) DO UPDATE SET
				genre_id = excluded.genre_id,
				description = excluded.description
			""",
			(args.name, genre["id"], args.description),
		)

	print(f"Music block saved: {args.name} (genre: {args.genre})")
	return 0


def cmd_list_music_blocks(args: argparse.Namespace) -> int:
	config = load_effective_config(args.system_config, args.user_config)

	with db_session(config) as conn:
		rows = conn.execute(
			"""
			SELECT mb.id, mb.name, mb.description, mg.name AS genre_name, mg.folder_path
			FROM music_blocks mb
			JOIN music_genres mg ON mg.id = mb.genre_id
			ORDER BY mb.name
			"""
		).fetchall()

	if not rows:
		print("No music blocks found.")
		return 0

	print("Music blocks:")
	for row in rows:
		description = f" - {row['description']}" if row["description"] else ""
		print(
			f"- [{row['id']}] {row['name']} -> genre: {row['genre_name']} ({row['folder_path']}){description}"
		)

	return 0


def cmd_set_music_slot(args: argparse.Namespace) -> int:
	weekday = WEEKDAYS.get(args.weekday.lower().strip())
	if weekday is None:
		valid = ", ".join(WEEKDAYS.keys())
		raise SystemExit(f"Invalid weekday '{args.weekday}'. Use one of: {valid}")

	config = load_effective_config(args.system_config, args.user_config)

	with db_session(config) as conn:
		block = conn.execute(
			"SELECT id FROM music_blocks WHERE name = ?",
			(args.block,),
		).fetchone()
		if not block:
			raise SystemExit(
				f"Music block '{args.block}' not found. Use schedule add-music-block first."
			)

		conn.execute(
			"""
			INSERT INTO weekly_music_schedule (weekday, start_time, end_time, music_block_id, is_recorded, notes)
			VALUES (?, ?, ?, ?, ?, ?)
			ON CONFLICT(weekday, start_time) DO UPDATE SET
				end_time = excluded.end_time,
				music_block_id = excluded.music_block_id,
				is_recorded = excluded.is_recorded,
				notes = excluded.notes
			""",
			(weekday, args.start, args.end, block["id"], 0, args.notes),
		)

	print(f"Music slot saved: {args.weekday} {args.start}-{args.end} -> {args.block}")
	return 0


def cmd_edit_music_slot(args: argparse.Namespace) -> int:
	weekday = WEEKDAYS.get(args.weekday.lower().strip())
	if weekday is None:
		valid = ", ".join(WEEKDAYS.keys())
		raise SystemExit(f"Invalid weekday '{args.weekday}'. Use one of: {valid}")

	config = load_effective_config(args.system_config, args.user_config)

	with db_session(config) as conn:
		block = conn.execute(
			"SELECT id FROM music_blocks WHERE name = ?",
			(args.block,),
		).fetchone()
		if not block:
			raise SystemExit(
				f"Music block '{args.block}' not found. Use schedule add-music-block first."
			)

		query = """
			SELECT wms.id, wms.weekday, wms.start_time, wms.end_time, wms.music_block_id, wms.notes
			FROM weekly_music_schedule wms
			WHERE wms.weekday = ? AND wms.music_block_id = ?
		"""
		params: list[Any] = [weekday, block["id"]]
		if args.from_start:
			query += " AND wms.start_time = ?"
			params.append(args.from_start)

		rows = conn.execute(query, tuple(params)).fetchall()

		if len(rows) > 1:
			raise SystemExit(
				"More than one slot found for this weekday/block. "
				"Use --from-start <HH:MM> to select which one to edit."
			)

		if len(rows) == 0:
			notes_value = ""
			if args.clear_notes:
				notes_value = ""
			elif args.notes is not None:
				notes_value = args.notes

			try:
				conn.execute(
					"""
					INSERT INTO weekly_music_schedule (weekday, start_time, end_time, music_block_id, is_recorded, notes)
					VALUES (?, ?, ?, ?, 0, ?)
					""",
					(weekday, args.start, args.end, block["id"], notes_value),
				)
			except sqlite3.IntegrityError:
				raise SystemExit(
					"Cannot create slot: another entry already exists for this weekday and start time."
				)

			day_name = WEEKDAY_NAMES.get(weekday, str(weekday))
			print(f"Music slot created: {day_name} {args.start}-{args.end} -> {args.block}")
			return 0

		row = rows[0]

		if args.clear_notes:
			new_notes = ""
		elif args.notes is not None:
			new_notes = args.notes
		else:
			new_notes = row["notes"]

		try:
			conn.execute(
				"""
				UPDATE weekly_music_schedule
				SET weekday = ?, start_time = ?, end_time = ?, music_block_id = ?, notes = ?
				WHERE id = ?
				""",
				(weekday, args.start, args.end, block["id"], new_notes, row["id"]),
			)
		except sqlite3.IntegrityError:
			raise SystemExit(
				"Cannot update slot: another entry already exists for this weekday and start time."
			)

	day_name = WEEKDAY_NAMES.get(weekday, str(weekday))
	print(f"Music slot updated: {day_name} {args.start}-{args.end} -> {args.block}")
	return 0


def cmd_remove_slot(args: argparse.Namespace) -> int:
	weekday = _resolve_weekday(args.weekday)
	start = args.start
	kind = args.kind

	config = load_effective_config(args.system_config, args.user_config)
	program_removed = 0
	music_removed = 0

	with db_session(config) as conn:
		if kind in {"all", "program"}:
			cursor = conn.execute(
				"DELETE FROM weekly_schedule WHERE weekday = ? AND start_time = ?",
				(weekday, start),
			)
			program_removed = cursor.rowcount

		if kind in {"all", "music"}:
			cursor = conn.execute(
				"DELETE FROM weekly_music_schedule WHERE weekday = ? AND start_time = ?",
				(weekday, start),
			)
			music_removed = cursor.rowcount

	total = program_removed + music_removed
	if total == 0:
		print("No matching slot found.")
		return 0

	day_name = WEEKDAY_NAMES.get(weekday, str(weekday))
	print(
		f"Removed slots at {day_name} {start}: "
		f"program={program_removed}, music={music_removed}"
	)
	return 0


def cmd_remove_music_block(args: argparse.Namespace) -> int:
	config = load_effective_config(args.system_config, args.user_config)

	with db_session(config) as conn:
		cursor = conn.execute("DELETE FROM music_blocks WHERE name = ?", (args.name,))
		removed = cursor.rowcount

	if removed == 0:
		print(f"Music block not found: {args.name}")
		return 0

	print(f"Music block removed: {args.name}")
	return 0


def cmd_clear_day(args: argparse.Namespace) -> int:
	weekday = _resolve_weekday(args.weekday)
	kind = args.kind

	config = load_effective_config(args.system_config, args.user_config)
	program_removed = 0
	music_removed = 0

	with db_session(config) as conn:
		if kind in {"all", "program"}:
			cursor = conn.execute("DELETE FROM weekly_schedule WHERE weekday = ?", (weekday,))
			program_removed = cursor.rowcount

		if kind in {"all", "music"}:
			cursor = conn.execute("DELETE FROM weekly_music_schedule WHERE weekday = ?", (weekday,))
			music_removed = cursor.rowcount

	total = program_removed + music_removed
	if total == 0:
		print("No entries found for this day.")
		return 0

	day_name = WEEKDAY_NAMES.get(weekday, str(weekday))
	print(
		f"Cleared {day_name}: program={program_removed}, music={music_removed}, total={total}"
	)
	return 0


def cmd_set_next_track(args: argparse.Namespace) -> int:
	config = load_effective_config(args.system_config, args.user_config)
	track_path = Path(args.file_path).expanduser().resolve()

	if not track_path.exists() or not track_path.is_file():
		raise SystemExit(f"File not found: {track_path}")

	with db_session(config) as conn:
		_set_runtime_state(conn, "manual_next_track_path", str(track_path))
		if args.now:
			_set_runtime_state(conn, "current_track_state", "")

	if args.now:
		print(f"Next track forced now: {track_path}")
	else:
		print(f"Next track queued: {track_path}")
	return 0


def cmd_skip_next(args: argparse.Namespace) -> int:
	config = load_effective_config(args.system_config, args.user_config)

	with db_session(config) as conn:
		slots = _load_timeline(conn)

		if not slots:
			raise SystemExit("Weekly schedule is empty. Add slots before using skip-next.")

		state = _get_runtime_state(conn, "current_entry_token")

		next_slot = None
		if state:
			for idx, slot in enumerate(slots):
				if slot["entry_token"] == state:
					next_slot = slots[(idx + 1) % len(slots)]
					break

		if next_slot is None:
			now = datetime.now()
			now_key = (now.weekday(), now.strftime("%H:%M"))
			next_slot = slots[0]
			for slot in slots:
				slot_key = (slot["weekday"], slot["start_time"])
				if slot_key > now_key:
					next_slot = slot
					break

		_set_runtime_state(conn, "current_entry_token", next_slot["entry_token"])

	print("Jumped to next block:")
	print(_format_timeline_row(next_slot))
	if next_slot["entry_type"] == "music_block":
		print("Tip: use schedule set-next-track <file_path> to override the chosen track.")
	return 0


def _resolve_mode(args: argparse.Namespace) -> int:
	if getattr(args, "recorded", False):
		return 1
	if getattr(args, "live", False):
		return 0

	selected_mode = getattr(args, "mode", None)
	if not selected_mode:
		return 0

	return MODE_ALIASES[selected_mode]


def _mode_label(is_recorded: int) -> str:
	return "gravada" if int(is_recorded) else "ao vivo"


def _load_timeline(conn) -> list[dict[str, Any]]:
	program_rows = conn.execute(
		"""
		SELECT ws.id, ws.weekday, ws.start_time, ws.end_time, ws.is_recorded, ws.notes,
			'p' || ws.id AS entry_token,
			'program' AS entry_type,
			p.name AS entry_name,
			NULL AS genre_name,
			NULL AS genre_folder,
			NULL AS music_block_id
		FROM weekly_schedule ws
		JOIN programs p ON p.id = ws.program_id
		"""
	).fetchall()

	music_rows = conn.execute(
		"""
		SELECT wms.id, wms.weekday, wms.start_time, wms.end_time, wms.is_recorded, wms.notes,
			'm' || wms.id AS entry_token,
			'music_block' AS entry_type,
			mb.name AS entry_name,
			mg.name AS genre_name,
			mg.folder_path AS genre_folder,
			mb.id AS music_block_id
		FROM weekly_music_schedule wms
		JOIN music_blocks mb ON mb.id = wms.music_block_id
		JOIN music_genres mg ON mg.id = mb.genre_id
		"""
	).fetchall()

	rows = [dict(row) for row in program_rows] + [dict(row) for row in music_rows]
	rows.sort(key=lambda item: (item["weekday"], item["start_time"], item["entry_type"]))
	return rows


def _format_timeline_row(row: dict[str, Any]) -> str:
	day = WEEKDAY_NAMES.get(row["weekday"], str(row["weekday"]))
	notes = f" | notes: {row['notes']}" if row.get("notes") else ""

	if row["entry_type"] == "music_block":
		genre = row.get("genre_name") or "sem-genero"
		return (
			f"- {day} {row['start_time']}-{row['end_time']} "
			f"-> [bloco] {row['entry_name']} / genero: {genre}{notes}"
		)

	mode = _mode_label(row["is_recorded"])
	return (
		f"- {day} {row['start_time']}-{row['end_time']} "
		f"-> [programa] {row['entry_name']} ({mode}){notes}"
	)


def _set_runtime_state(conn, key: str, value: str) -> None:
	conn.execute(
		"""
		INSERT INTO runtime_state (key, value, updated_at)
		VALUES (?, ?, CURRENT_TIMESTAMP)
		ON CONFLICT(key) DO UPDATE SET
			value = excluded.value,
			updated_at = CURRENT_TIMESTAMP
		""",
		(key, value),
	)


def _get_runtime_state(conn, key: str) -> str | None:
	row = conn.execute("SELECT value FROM runtime_state WHERE key = ?", (key,)).fetchone()
	if not row:
		return None
	return str(row["value"])


def _pick_track_for_block(conn, block_id: int | None) -> str | None:
	if not block_id:
		return None

	row = conn.execute(
		"""
		SELECT mg.folder_path
		FROM music_blocks mb
		JOIN music_genres mg ON mg.id = mb.genre_id
		WHERE mb.id = ?
		""",
		(block_id,),
	).fetchone()
	if not row:
		return None

	folder = Path(str(row["folder_path"]))
	if not folder.exists() or not folder.is_dir():
		return None

	audio_ext = {".mp3", ".wav", ".ogg", ".flac", ".aac", ".m4a"}
	tracks = [
		candidate
		for candidate in sorted(folder.iterdir())
		if candidate.is_file() and candidate.suffix.lower() in audio_ext
	]
	if not tracks:
		return None

	return str(tracks[0].resolve())

