# Security

## Your private link is a password
A private link (`https://api.cad.soheil-dev.ir/mcp/t/<token>`) lets whoever holds it read, change and
export **all** your projects, with no further sign-in. It cannot delete a project: only you can, signed
in on the site. It can still remove or replace what is inside one.

- Never paste it into a chat with other people, an issue, a pull request, a screenshot, a log or a commit.
- Keep it in an environment variable (`CAD_MCP_URL`) or a local config file that Git ignores.
  `.gitignore` here already covers `.env`, `.mcp.json` and `mcp.json`.
- A command such as `claude mcp add ... <private link>` stores the link in that program's settings and
  may leave it in your shell history.
- Prefer signing in (the plain address `https://api.cad.soheil-dev.ir/mcp`) where your program supports
  it: then there is no secret link to leak.
- Download links returned by `export_model` work without signing in for one hour. Treat them as private.

## Revoking
Open <https://cad.soheil-dev.ir/agents>, find the connection under «اتصال‌های فعال» (active connections)
and press «قطع اتصال» (disconnect). It loses access at once. Then create a new one if you need it.
Do this whenever a link may have been seen, and check your projects afterwards: the version history
shows what changed.

## Reporting a problem
Please report vulnerabilities privately through this repository's **Security** tab
("Report a vulnerability"), not in a public issue. Never include a working link or token.
