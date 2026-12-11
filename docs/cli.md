# CLI

```bat
__ctrl__\dotnet-native-ctrl.bat <command>
```

| Command | Effect |
|---------|--------|
| `setup-local` | Install this kit's runtime dependencies |
| `dev run all` | Infra, API, worker, Vite |
| `dev stop all` | Stop host apps and compose |
| `test all` | Backend and frontend tests |
| `app create <name>` | Module stub (backend and frontend) |
| `api types` | Regenerate `docs/frontend/api-endpoints.md` (and the TypeScript schema in an installed web client) from the backend's OpenAPI document, no database needed; `api spec --out PATH` writes just the document |
| `prod start` / `prod stop` | Production compose |
| `logs` | Host and production logs |
| `flatten` / `restore-flat` | Single-root git history |
| `ping`, `clone`, `env`, `start`, `stop`, `status`, `update` | SSH operations from `servers.json` |
| `web list`, `web use svelte`, `native list` | Web client catalog and native platforms |

Linux and macOS use `dotnet-native-ctrl.sh`. Details: [`__ctrl__/README.md`](../__ctrl__/README.md).

## Seed

Demo data through the public APIs (idempotent, no raw SQL):

```bat
dotnet-native-ctrl.bat seed all --api http://api.localhost
dotnet-native-ctrl.bat seed users
dotnet-native-ctrl.bat seed all --purge
```

Packs: `users`, `notes`. Auth is `FIRST_SUPERUSER` from `.env`; non-local APIs need `--allow-remote`. See [`utils/seed/README.md`](../__ctrl__/utils/seed/README.md).
