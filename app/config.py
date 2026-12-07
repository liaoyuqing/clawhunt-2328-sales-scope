"""配置一律从环境变量读取（统一技术约定：密钥与连接串只走环境变量）。"""
from __future__ import annotations

import os
from dataclasses import dataclass


def env_str(name: str, default: str = "") -> str:
    value = os.environ.get(name)
    return default if value is None or value == "" else value


def env_float(name: str, default: float) -> float:
    raw = env_str(name, "")
    if not raw:
        return default
    try:
        return float(raw)
    except ValueError:
        return default


@dataclass(frozen=True)
class Settings:
    """运行期配置快照。字段全部来自环境变量，代码内不出现任何凭据。"""

    database_url: str
    iam_provider: str
    iam_base_url: str
    iam_token: str
    iam_timeout_seconds: float
    pg_schema: str

    @classmethod
    def from_env(cls) -> Settings:
        return cls(
            database_url=env_str("SALES_SCOPE_DATABASE_URL", "sqlite+pysqlite:///:memory:"),
            iam_provider=env_str("SALES_SCOPE_IAM_PROVIDER", "stub"),
            iam_base_url=env_str("SALES_SCOPE_IAM_BASE_URL", ""),
            iam_token=env_str("SALES_SCOPE_IAM_TOKEN", ""),
            iam_timeout_seconds=env_float("SALES_SCOPE_IAM_TIMEOUT", 5.0),
            pg_schema=env_str("SALES_SCOPE_PG_SCHEMA", "clawhunt_2328"),
        )
