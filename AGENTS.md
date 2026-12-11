# AGENTS.md

DotNet-Native is the multi-client DotNet foundation. The API is DotNet and follows [CONTRACT.md](../../../CONTRACT.md). The only installable client today is the Svelte web client.

`__ctrl__/clients.json` is the single client registry. `web use` installs an enabled client into `frontend/web`. `android` and `windows` are reserved. Do not add a second registry, and do not invent WinUI or Compose apps until a client is enabled.

Do not reshape the API as FastAPI, Hono, Elysia, or Go. Backend layout: `backend/src/modules/{apps,base,system}`, `backend/src/core`, and `backend/worker`. Layers: Router (minimal API group) → Service → Repository (interface, EF Core) → PostgreSQL. Migrations are plain SQL in `backend/migrations`; a file that has run on a server is not edited. Every response is `{code, data, meta}`: an endpoint returns its DTO and fails by throwing `AppException`, never building the envelope by hand ([docs/frontend/api-contract.md](docs/frontend/api-contract.md)); a business outcome a client branches on gets a code in the module's `*ResponseCodes` class and a `.WithErrors(new ApiErrorDoc(...))` on the route. A queued task must be safe to run twice. Run `__ctrl__\dotnet-native-ctrl.bat test backend` before calling a stage done.

Security rules the code relies on: the client address is `HttpContext.ClientIp()` and nothing else (never parse `X-Forwarded-For` yourself; `TRUSTED_PROXY_HOPS` says how many proxies to trust); a login-like endpoint that can be guessed at goes through `IRateLimiter` (check first, count the failure); a change that must end a user's sessions calls `user.RotateStamp()`; `PasswordHasher.UseTestCost` is for test setup only. Disposable environments may set `DB_RESET_ON_MIGRATION_CHANGE` ([docs/database.md](docs/database.md)).

## Docs stay current

Update the docs **in the same change** as the code, not afterwards. A task is not done while the docs describe an older state.

**[`docs/frontend/`](docs/frontend/README.md) is the frontend developer's documentation.** A client developer reads only that folder, never a C# file, so **every** change to the API surface updates it in the same commit. `docs/frontend/api-endpoints.md` is generated: `__ctrl__\dotnet-native-ctrl.bat api types` writes it (and the web client's `schema.ts` when one is installed) in under a minute and needs no database, so there is no excuse for a stale one.

| When you... | Update |
|-------------|--------|
| add or change a table or column | `backend/migrations` (in place before the first deploy, a new file after) **and** [docs/database.md](docs/database.md) |
| add or change a module, endpoint or rule | [docs/modules.md](docs/modules.md) and the rule's page in `docs/` |
| **add, remove or rename a route**, or change a request or response record | run `__ctrl__\dotnet-native-ctrl.bat api types` and commit [docs/frontend/api-endpoints.md](docs/frontend/api-endpoints.md) (and the web client's `schema.ts`; the DotNet-Svelte copy is regenerated from this same API) |
| add an error a client should branch on | a constant in that module's `*ResponseCodes` class, `.WithErrors(...)` on the route so it reaches the specification, then `api types` |
| change a status, an audience, a header, or an exception to the envelope | [docs/frontend/api-contract.md](docs/frontend/api-contract.md) by hand, it is the only file in that folder nothing generates (and CONTRACT.md if the change is kit-wide) |
| add a setting or environment variable | `.env.example`, `compose.yml`, and the doc that explains it |
| add a worker job or change retention | [docs/background-jobs.md](docs/background-jobs.md) |
| finish, start or change a stage | [`__plans__/PROGRESS.md`](__plans__/PROGRESS.md) |

`dotnet build backend -warnaserror` must stay clean: warnings are errors in every project.
