"""dotnet-native-ctrl api: the API contract the frontend reads.

  api types     regenerate everything: the specification, the TypeScript and docs/frontend/api-endpoints.md
  api spec      only write the OpenAPI document (--out to put it somewhere else)

The backend is the single source: the DTOs are its C# records, the specification is generated from them, and the
TypeScript is generated from the specification. Run `api types` after changing a request or response record and
commit the files it touches. The contract itself is documented in docs/frontend/api-contract.md.
"""

from __future__ import annotations

import argparse
import subprocess
from pathlib import Path

from utils.api import generate
from utils.dev.cli import PROJECT, _tool_argv

SPEC = Path("__temp__") / "openapi.json"
# The web client is installed into frontend/web by `web use` (a copy of the DotNet-Svelte client, which ships the same
# generated file). With none installed there is nowhere to put the TypeScript, and a stray file there would make the
# slot look occupied to `web use`.
WEB = Path("frontend") / "web"
TYPES = WEB / "src" / "lib" / "api" / "schema.ts"
DOC = Path("docs") / "frontend" / "api-endpoints.md"

API_HELP = """usage: dotnet-native-ctrl.bat api {types,spec} ...

  api types               docs/frontend/api-endpoints.md and, with a web client installed, its schema.ts
  api spec [--out PATH]   only the OpenAPI document (default: __temp__/openapi.json)

The backend writes the specification itself (`--openapi`), on a random loopback port with its migrations and seeders
switched off, so neither command needs a database, Redis or a free port.
"""


def _write_spec(out: Path) -> int:
    """Ask the backend for its own OpenAPI document."""
    argv = _tool_argv("dotnet", "run", "--project", "backend/src", "--", "--openapi", str(out.resolve()))
    if not argv:
        return 1
    print(f"[dotnet-native] the backend is writing {out}")
    proc = subprocess.run(argv, cwd=PROJECT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    if proc.returncode != 0 or not out.exists():
        print(proc.stdout or "")
        print("[dotnet-native] the backend could not write the specification")
        return proc.returncode or 1
    return 0


def cmd_api_spec(args: argparse.Namespace) -> int:
    out = Path(args.out) if getattr(args, "out", None) else PROJECT / SPEC
    out.parent.mkdir(parents=True, exist_ok=True)
    code = _write_spec(out)
    if code == 0:
        print(f"[dotnet-native] {out}")
    return code


def cmd_api_types(args: argparse.Namespace) -> int:
    spec = PROJECT / SPEC
    spec.parent.mkdir(parents=True, exist_ok=True)
    code = _write_spec(spec)
    if code != 0:
        return code

    installed = (PROJECT / WEB / "package.json").is_file()
    schemas, endpoints = generate.write_all(spec, PROJECT / TYPES if installed else None, PROJECT / DOC)
    if installed:
        print(f"[dotnet-native] {TYPES.as_posix()}  {schemas} types")
    else:
        print(f"[dotnet-native] no web client in {WEB.as_posix()}: TypeScript skipped (the Svelte client ships its own)")
    print(f"[dotnet-native] {DOC.as_posix()}  {endpoints} endpoints")
    print("[dotnet-native] commit the files above; docs/frontend/api-contract.md explains the contract they describe")
    return 0


def _api_help(args: argparse.Namespace) -> int:
    print(API_HELP)
    return 0


def build_api_subparser(sub: argparse._SubParsersAction) -> None:
    sp = sub.add_parser(
        "api",
        help="The API contract: regenerate the OpenAPI document, the frontend's TypeScript and the endpoint index",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=API_HELP,
    )
    sp.set_defaults(func=_api_help)
    actions = sp.add_subparsers(dest="api_action", required=False)

    types = actions.add_parser("types", help="Regenerate docs/frontend/api-endpoints.md (and the installed web client's schema.ts)")
    types.set_defaults(func=cmd_api_types)

    spec = actions.add_parser("spec", help="Write only the OpenAPI document")
    spec.add_argument("--out", metavar="PATH", help=f"where to write it (default: {SPEC.as_posix()})")
    spec.set_defaults(func=cmd_api_spec)
