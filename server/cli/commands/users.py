from __future__ import annotations

import argparse


def register(subparsers: argparse._SubParsersAction) -> None:
    parser = subparsers.add_parser("users", help="Users module placeholder")
    users_subparsers = parser.add_subparsers(dest="users_command", required=True)

    status_parser = users_subparsers.add_parser("status", help="Show users module status")
    status_parser.set_defaults(handler=cmd_status)


def cmd_status(_: argparse.Namespace) -> int:
    print("Users/authentication are intentionally out of current scope.")
    return 0
