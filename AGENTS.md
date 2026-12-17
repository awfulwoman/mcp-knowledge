# mcp-knowledge

This surface serves **personal notes and bookmarks**. Its per-caller tokens
(`opencode`, `claude`, `hermes`) are the access control; never widen a caller's
scope without Charlie.

- The Obsidian vault behind it is Charlie's **live** vault, and Syncthing
  syncs it to her devices: every write is real and lands everywhere she
  reads her notes. There is no sandbox or dry-run mode.
- All configuration arrives via `MCP_KNOWLEDGE_*` environment variables (or
  `.env`). Never hard-code endpoints or tokens in code.
