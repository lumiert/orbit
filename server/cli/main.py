from __future__ import annotations

import argparse

from server.cli.commands import broadcast, library, schedule, settings, system, users


def build_parser() -> argparse.ArgumentParser:
	parser = argparse.ArgumentParser(
		prog="orbit",
		description="ORBIT radio server CLI",
	)
	parser.add_argument(
		"--system-config",
		default="server/settings/system.json",
		help="Path to system settings JSON",
	)
	parser.add_argument(
		"--user-config",
		default="server/settings/user.json",
		help="Path to user settings JSON",
	)

	subparsers = parser.add_subparsers(dest="command", required=True)
	system.register(subparsers)
	settings.register(subparsers)
	library.register(subparsers)
	schedule.register(subparsers)
	broadcast.register(subparsers)
	users.register(subparsers)
	return parser


def main() -> int:
	parser = build_parser()
	args = parser.parse_args()
	return args.handler(args)

