# mcp-knowledge

Standalone MCP server with the notes and bookmarks tools that split out of [Gateway](https://github.com/awfulwoman/gateway) (the gateway MCP split, [meta#77](https://github.com/awfulwoman/meta/issues/77)): reading and writing Charlie's Obsidian vault, and searching and bookmarking in Karakeep. 20 tools, served as a stateless streamable-HTTP MCP at `/mcp`, gated by per-caller bearer tokens.

## Tools (20 total)

### Obsidian (8)

| Tool | Description |
|---|---|
| `list_notes` | List all notes (.md files) in the vault, optionally filtered to a subfolder. Returns relative paths. |
| `read_note` | Full content of one note, by vault-relative path. |
| `search_notes` | Search notes by content or title. Shells out to `grep`; returns matching paths and the line containing the match. |
| `create_note` | Create a note. Parent directories are created automatically. Fails if the note already exists. |
| `update_note` | Overwrite the content of an existing note. |
| `append_to_note` | Append text to an existing note, creating it if missing. A newline is added before the appended content. |
| `move_note` | Move or rename a note. Both paths are relative to the vault root. |
| `delete_note` | Delete a note permanently. |

### Karakeep (12)

| Tool | Description |
|---|---|
| `search_bookmarks` | Search bookmarks. Supports qualifiers: `is:fav`, `is:archived`, `is:tagged`, `is:link`, `is:text`, `url:<value>`, `#<tag>`, `list:<name>`, `after:<date>`, `before:<date>`. |
| `get_bookmark` | Bookmark by ID — full metadata including tags, note and summary. |
| `get_bookmark_content` | Full content of a bookmark (HTML stripped to plain text for link bookmarks, raw text for text bookmarks). |
| `create_bookmark` | Create a bookmark. `type` must be `link` (content is a URL) or `text` (freeform text); `title` is optional. |
| `update_bookmark` | Change a bookmark. Only supplied fields are changed; `archived` and `favourited` must be `true` or `false`. |
| `attach_tags` | Attach tags to a bookmark (comma-separated tag names). |
| `detach_tags` | Detach tags from a bookmark (comma-separated tag names). |
| `list_tags` | All tags in Karakeep, with per-tag counts. |
| `get_lists` | All bookmark lists (collections). |
| `create_list` | Create a new bookmark list. `icon` should be an emoji; `parent_id` is optional for nested lists. |
| `add_to_list` | Add a bookmark to a list. |
| `remove_from_list` | Remove a bookmark from a list. |

## Running

```bash
# Install dependencies
uv sync

# HTTP mode (stateless MCP, default) — listens on the configured host/port
uv run mcp-knowledge

# stdio mode (spawned on demand)
uv run mcp-knowledge --transport stdio
```

### Docker

```bash
docker build -t mcp-knowledge .
docker run -d --name mcp-knowledge -p 4202:4202 --env-file .env \
  -e MCP_KNOWLEDGE_SERVER__HOST=0.0.0.0 -v /host/vault:/vault mcp-knowledge
```

The image runs as a non-root `app` user (uid 1000) and owns
`/var/log/mcp-knowledge` for the usage log.

In the container, the Obsidian vault is a **bind-mount at `/vault`**: point
`MCP_KNOWLEDGE_OBSIDIAN__VAULT_PATH=/vault` and mount the vault directory in.
On the host, Syncthing syncs that vault to Charlie's devices — every write
this server makes is a real write to a live vault, not a sandbox.

## Configuration

All config via environment variables (or `.env` file):

| Variable | Description |
|---|---|
| `MCP_KNOWLEDGE_OBSIDIAN__VAULT_PATH` | Path of Charlie's Obsidian vault (locally the vault directory; in the container `/vault`, where the bind-mount lands). Unset = obsidian tools assert at call time. |
| `MCP_KNOWLEDGE_KARAKEEP__BASE_URL` | Karakeep's base URL — the backend the bookmark tools talk to. |
| `MCP_KNOWLEDGE_KARAKEEP__API_KEY` | Karakeep API key, sent as a bearer token to its API. |
| `MCP_KNOWLEDGE_SERVER__HOST` | HTTP server bind address (default 127.0.0.1). |
| `MCP_KNOWLEDGE_SERVER__PORT` | HTTP server port (default 4202). |
| `MCP_KNOWLEDGE_SERVER__AUTH_TOKENS` | Comma-separated bearer tokens required on `/mcp`. Each entry is `label:secret` (label names the caller in the usage log); a bare `secret` gets an auto label. Unset = auth disabled (startup warning). |
| `MCP_KNOWLEDGE_USAGE_LOG__ENABLED` | Log one JSON line per `/mcp` request (default `true`). |
| `MCP_KNOWLEDGE_USAGE_LOG__PATH` | Also append pure JSONL to this rotating file (default empty: stdout-only, like gateway; the deployment sets it to `/var/log/mcp-knowledge/usage.jsonl`). |
| `MCP_KNOWLEDGE_USAGE_LOG__MAX_BYTES` / `__BACKUPS` | Rotation size and kept-file count (defaults 10 MiB, 5). |

## Auth model

Every `/mcp` request must carry `Authorization: Bearer <token>`. Callers are
identified per purpose with `label:secret` entries in
`MCP_KNOWLEDGE_SERVER__AUTH_TOKENS` — one token per agent (`opencode`, `claude`,
`hermes`), each its own secret field on 1Password's **App - MCP Knowledge**
item — and the label, IP, tool and full arguments of every call are logged by
the usage middleware, so audit trails name the caller.

```json
{"ts":"2026-12-17T21:00:00.000000Z","caller":"opencode","ip":"172.17.0.1",
 "ua":"mcp/1.0","status":200,"duration_ms":9.3,
 "method":"tools/call","tool":"create_note","args":{"path":"Projects/x.md","content":"..."},"rpc_id":3}
```

## Boundary

The Obsidian vault is Charlie's live vault (Syncthing-synced) and Karakeep is
her real bookmark store: this surface **writes real data** on everything it
names. Both backends hold their own credentials; this server holds only their
endpoints and tokens via configuration, and adds per-caller bearer tokens on
top. It exists to keep what can write personal notes and bookmarks small,
named, and audited.
