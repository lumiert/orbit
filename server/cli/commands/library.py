from __future__ import annotations

import argparse
import sqlite3
from pathlib import Path

from server.core.config import get_media_paths, load_effective_config
from server.database.connection import db_session


def register(subparsers: argparse._SubParsersAction) -> None:
	parser = subparsers.add_parser("library", help="Media library configuration")
	lib_subparsers = parser.add_subparsers(dest="library_command", required=True)

	paths_parser = lib_subparsers.add_parser("paths", help="Show configured media paths")
	paths_parser.set_defaults(handler=cmd_paths)

	add_genre_parser = lib_subparsers.add_parser("add-genre", help="Add or update a music genre with folder path")
	add_genre_parser.add_argument("name", help="Genre name")
	add_genre_parser.add_argument(
		"folder",
		nargs="?",
		default=None,
		help="Optional folder path. Defaults to <paths.musicas>/<genre_name>",
	)
	add_genre_parser.set_defaults(handler=cmd_add_genre)

	genres_parser = lib_subparsers.add_parser("genres", help="List registered music genres")
	genres_parser.set_defaults(handler=cmd_list_genres)

	remove_genre_parser = lib_subparsers.add_parser("remove-genre", help="Remove a music genre by name")
	remove_genre_parser.add_argument("name", help="Genre name")
	remove_genre_parser.set_defaults(handler=cmd_remove_genre)


def cmd_paths(args: argparse.Namespace) -> int:
	config = load_effective_config(args.system_config, args.user_config)
	paths = get_media_paths(config)

	if not paths:
		print("No media paths configured.")
		return 0

	print("Media paths:")
	for key, value in paths.items():
		print(f"- {key}: {value}")
	return 0


def cmd_add_genre(args: argparse.Namespace) -> int:
	config = load_effective_config(args.system_config, args.user_config)
	folder_path = _resolve_genre_folder(config, args.name, args.folder)

	with db_session(config) as conn:
		conn.execute(
			"""
			INSERT INTO music_genres (name, folder_path)
			VALUES (?, ?)
			ON CONFLICT(name) DO UPDATE SET
				folder_path = excluded.folder_path
			""",
			(args.name, str(folder_path)),
		)

	print(f"Genre saved: {args.name} -> {folder_path}")
	return 0


def _resolve_genre_folder(config: dict, genre_name: str, raw_folder: str | None) -> Path:
	if raw_folder:
		candidate = Path(raw_folder).expanduser()
		if not candidate.is_absolute():
			candidate = (Path.cwd() / candidate).resolve()
		else:
			candidate = candidate.resolve()
		return candidate

	paths = get_media_paths(config)
	base_music_path = paths.get("musicas", "./media/musicas")
	base_candidate = Path(base_music_path).expanduser()
	if not base_candidate.is_absolute():
		base_candidate = (Path.cwd() / base_candidate).resolve()
	else:
		base_candidate = base_candidate.resolve()

	return base_candidate / genre_name


def cmd_list_genres(args: argparse.Namespace) -> int:
	config = load_effective_config(args.system_config, args.user_config)

	with db_session(config) as conn:
		rows = conn.execute(
			"SELECT id, name, folder_path FROM music_genres ORDER BY name"
		).fetchall()

	if not rows:
		print("No music genres found.")
		return 0

	print("Music genres:")
	for row in rows:
		print(f"- [{row['id']}] {row['name']} -> {row['folder_path']}")

	return 0


def cmd_remove_genre(args: argparse.Namespace) -> int:
	config = load_effective_config(args.system_config, args.user_config)

	try:
		with db_session(config) as conn:
			cursor = conn.execute("DELETE FROM music_genres WHERE name = ?", (args.name,))
			removed = cursor.rowcount
	except sqlite3.IntegrityError:
		print(
			f"Cannot remove genre '{args.name}' because it is used by one or more music blocks. "
			"Remove related blocks first with schedule remove-music-block."
		)
		return 1

	if removed == 0:
		print(f"Genre not found: {args.name}")
		return 0

	print(f"Genre removed: {args.name}")
	return 0

