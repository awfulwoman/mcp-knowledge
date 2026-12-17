from typing import Annotated
from pydantic import BaseModel, field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict


def _split_csv(v):
    return [t.strip() for t in v.split(",") if t.strip()] if isinstance(v, str) else v


class ObsidianConfig(BaseModel):
    vault_path: str = ""


class KarakeepConfig(BaseModel):
    base_url: str = ""
    api_key: str = ""


class ServerConfig(BaseModel):
    host: str = "127.0.0.1"
    port: int = 4202
    # Each entry is `label:secret` or a bare secret (see mcp_knowledge.auth.parse_clients).
    auth_tokens: Annotated[list[str], NoDecode] = []

    @field_validator("auth_tokens", mode="before")
    @classmethod
    def _split_tokens(cls, v):
        return _split_csv(v)


class UsageLogConfig(BaseModel):
    """Per-request `/mcp` usage logging. Always writes to stdout (lines prefixed
    `usage `); also appends pure JSONL to `path` when set, rotating it. The
    deployment sets the path in the container env; locally, unset means
    stdout-only (gateway's own default, and it keeps a bare local run from
    trying to write /var/log)."""
    enabled: bool = True
    path: str = ""
    max_bytes: int = 10_485_760
    backups: int = 5


class Config(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="MCP_KNOWLEDGE_",
        env_nested_delimiter="__",
        env_file=".env",
        env_file_encoding="utf-8",
    )

    obsidian: ObsidianConfig = ObsidianConfig()
    karakeep: KarakeepConfig = KarakeepConfig()
    server: ServerConfig = ServerConfig()
    usage_log: UsageLogConfig = UsageLogConfig()
