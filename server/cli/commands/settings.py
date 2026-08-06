from __future__ import annotations

import argparse
import json
from pathlib import Path

from server.core.config import (
	load_effective_config,
	load_system_config,
	load_user_config,
	parse_cli_value,
	save_json,
	set_config_value,
)


DEFAULT_USER_SETTINGS = {
	"station": {
		"name": "ORBIT Radio",
		"description": "Open Radio Broadcasting Infrastructure Technology",
	}
}


def register(subparsers: argparse._SubParsersAction) -> None:
	parser = subparsers.add_parser("settings", help="Inspect and edit system/user settings")
	settings_subparsers = parser.add_subparsers(dest="settings_command", required=True)

	show_parser = settings_subparsers.add_parser("show", help="Show merged settings")
	show_parser.set_defaults(handler=cmd_show)

	set_parser = settings_subparsers.add_parser("set", help="Set key in system or user settings")
	set_parser.add_argument("scope", choices=["system", "user"], help="Target settings file")
	set_parser.add_argument("key", help="Dotted key path")
	set_parser.add_argument("value", help="JSON value or plain string")
	set_parser.set_defaults(handler=cmd_set)

	init_parser = settings_subparsers.add_parser("init", help="Initialize default settings files")
	init_parser.set_defaults(handler=cmd_init)


def cmd_init(args: argparse.Namespace) -> int:
	system_path = Path(args.system_config)
	user_path = Path(args.user_config)

	if not system_path.exists() or not system_path.read_text(encoding="utf-8").strip():
		from server.cli.commands.system import DEFAULT_SYSTEM_SETTINGS

		save_json(system_path, DEFAULT_SYSTEM_SETTINGS)

	if not user_path.exists() or not user_path.read_text(encoding="utf-8").strip():
		save_json(user_path, DEFAULT_USER_SETTINGS)

	print("Settings files initialized.")
	return 0


def cmd_show(args: argparse.Namespace) -> int:
	merged = load_effective_config(args.system_config, args.user_config)
	print(json.dumps(merged, indent=2, ensure_ascii=True))
	return 0


def cmd_set(args: argparse.Namespace) -> int:
	if args.scope == "system":
		path = Path(args.system_config)
		config = load_system_config(path)
	else:
		path = Path(args.user_config)
		config = load_user_config(path)

	set_config_value(config, args.key, parse_cli_value(args.value))
	save_json(path, config)
	print(f"{args.scope} config updated: {args.key}")
	return 0

