from __future__ import annotations

import argparse
import json
from pathlib import Path

from server.core.config import (
	get_media_paths,
	load_effective_config,
	load_system_config,
	parse_cli_value,
	save_json,
	set_config_value,
)
from server.database.connection import resolve_db_path
from server.database.schema import init_db


DEFAULT_SYSTEM_SETTINGS = {
	"audio": {
		"bitrate": 128,
		"sample_rate_hz": 44100,
		"channels": 2,
		"format": "mp3",
	},
	"paths": {
		"musicas": "./media/musicas",
		"comerciais": "./media/comerciais",
		"vinhetas": "./media/vinhetas",
		"programas": "./media/programas",
		"gravacoes": "./media/gravacoes",
	},
	"database": {
		"path": "./data/orbit.db",
	},
}


def register(subparsers: argparse._SubParsersAction) -> None:
	parser = subparsers.add_parser("system", help="System bootstrap and status")
	system_subparsers = parser.add_subparsers(dest="system_command", required=True)

	init_parser = system_subparsers.add_parser("init", help="Initialize settings, folders and SQLite")
	init_parser.set_defaults(handler=cmd_init)

	status_parser = system_subparsers.add_parser("status", help="Show runtime status")
	status_parser.set_defaults(handler=cmd_status)

	show_parser = system_subparsers.add_parser("show-config", help="Show merged config")
	show_parser.set_defaults(handler=cmd_show_config)

	set_parser = system_subparsers.add_parser("set-config", help="Set value in system config")
	set_parser.add_argument("key", help="Dotted key path")
	set_parser.add_argument("value", help="JSON value or plain string")
	set_parser.set_defaults(handler=cmd_set_system_config)


def cmd_init(args: argparse.Namespace) -> int:
	system_path = Path(args.system_config)
	if not system_path.exists() or not system_path.read_text(encoding="utf-8").strip():
		save_json(system_path, DEFAULT_SYSTEM_SETTINGS)

	effective_config = load_effective_config(args.system_config, args.user_config)

	for _, configured_path in get_media_paths(effective_config).items():
		media_path = Path(configured_path)
		if not media_path.is_absolute():
			media_path = Path.cwd() / media_path
		media_path.mkdir(parents=True, exist_ok=True)

	init_db(effective_config)
	db_path = resolve_db_path(effective_config)

	print(f"System config: {args.system_config}")
	print(f"User config: {args.user_config}")
	print(f"SQLite ready: {db_path}")
	print("Server base initialized.")
	return 0


def cmd_status(args: argparse.Namespace) -> int:
	config = load_effective_config(args.system_config, args.user_config)
	db_path = resolve_db_path(config)

	print("ORBIT status")
	print(f"- Station name: {config.get('station', {}).get('name', 'n/a')}")
	print(f"- Station description: {config.get('station', {}).get('description', 'n/a')}")
	audio_cfg = config.get('audio', {}) if isinstance(config, dict) else {}
	bitrate = audio_cfg.get('bitrate', 'n/a')
	print(f"- Bitrate: {bitrate} kbps")
	print(f"- Database path: {db_path}")
	print(f"- Database exists: {db_path.exists()}")
	print("- Media paths:")
	for key, value in get_media_paths(config).items():
		print(f"  - {key}: {value}")
	return 0


def cmd_show_config(args: argparse.Namespace) -> int:
	merged = load_effective_config(args.system_config, args.user_config)
	print(json.dumps(merged, indent=2, ensure_ascii=True))
	return 0


def cmd_set_system_config(args: argparse.Namespace) -> int:
	system_path = Path(args.system_config)
	config = load_system_config(system_path)
	set_config_value(config, args.key, parse_cli_value(args.value))
	save_json(system_path, config)
	print(f"System config updated: {args.key}")
	return 0

