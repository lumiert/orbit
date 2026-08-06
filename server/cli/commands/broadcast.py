from __future__ import annotations

import argparse

from server.broadcast.server import run_local_player
from server.core.config import load_effective_config


def register(subparsers: argparse._SubParsersAction) -> None:
	parser = subparsers.add_parser("broadcast", help="Local broadcast and player server")
	broadcast_subparsers = parser.add_subparsers(dest="broadcast_command", required=True)

	start_parser = broadcast_subparsers.add_parser("start", help="Start local player web server")
	start_parser.add_argument("--host", default="0.0.0.0", help="Host interface (default: 0.0.0.0)")
	start_parser.add_argument("--port", type=int, default=80, help="Port (default: 80)")
	start_parser.set_defaults(handler=cmd_start)


def cmd_start(args: argparse.Namespace) -> int:
	config = load_effective_config(args.system_config, args.user_config)
	return run_local_player(config, host=args.host, port=args.port)
