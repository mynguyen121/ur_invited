"""Configuration: YAML file + environment overrides (``.env`` supported)."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

import yaml

DEFAULT_CONFIG = "config/pipeline.yaml"


@dataclass
class Paths:
    raw_dir: Path
    processed_dir: Path
    rejects_dir: Path
    report_dir: Path
    ddl: Path
    queries: Path
    load_sql: Path


@dataclass
class TransformConfig:
    date_formats: list[str] = field(default_factory=lambda: ["%m/%d/%Y", "%Y-%m-%d"])
    time_formats: list[str] = field(default_factory=lambda: ["%H:%M:%S", "%H:%M"])
    timestamp_formats: list[str] = field(default_factory=lambda: ["%Y-%m-%d %H:%M:%S", "%m/%d/%Y %H:%M:%S"])
    hash_passwords: bool = True
    bcrypt_rounds: int = 10


@dataclass
class ValidationConfig:
    strict: bool = True


@dataclass
class DatabaseConfig:
    host: str = "127.0.0.1"
    port: int = 3306
    user: str = "root"
    password: str = ""
    name: str = "ur_invited"
    charset: str = "utf8mb4"
    create_if_missing: bool = True
    recreate_schema: bool = True
    batch_size: int = 200


@dataclass
class LoggingConfig:
    level: str = "INFO"
    file: Path | None = None


@dataclass
class Config:
    root: Path
    paths: Paths
    transform: TransformConfig
    validation: ValidationConfig
    database: DatabaseConfig
    logging: LoggingConfig


def _read_dotenv(path: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    if not path.is_file():
        return values
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, val = line.partition("=")
        values[key.strip()] = val.strip().strip("'\"")
    return values


def load_config(path: str | Path | None = None, root: str | Path | None = None) -> Config:
    """Load configuration.

    Precedence (highest first): real environment variables, ``.env`` file,
    YAML file. Relative paths resolve against the project root.
    """
    cfg_path = Path(path or DEFAULT_CONFIG)
    project_root = Path(root).resolve() if root else Path(__file__).resolve().parents[2]
    if not cfg_path.is_absolute():
        cfg_path = project_root / cfg_path
    raw = yaml.safe_load(cfg_path.read_text(encoding="utf-8")) or {}

    def p(value: str | None, default: str) -> Path:
        out = Path(value or default)
        return out if out.is_absolute() else project_root / out

    pr = raw.get("paths", {})
    paths = Paths(
        raw_dir=p(pr.get("raw_dir"), "data"),
        processed_dir=p(pr.get("processed_dir"), "data/processed"),
        rejects_dir=p(pr.get("rejects_dir"), "data/rejects"),
        report_dir=p(pr.get("report_dir"), "reports"),
        ddl=p(pr.get("ddl"), "create.sql"),
        queries=p(pr.get("queries"), "queries.sql"),
        load_sql=p(pr.get("load_sql"), "load.sql"),
    )
    transform = TransformConfig(**raw.get("transform", {}))
    validation = ValidationConfig(**raw.get("validation", {}))
    database = DatabaseConfig(**raw.get("database", {}))

    env = {**_read_dotenv(project_root / ".env"), **os.environ}
    for attr, var, cast in (
        ("host", "DB_HOST", str),
        ("port", "DB_PORT", int),
        ("user", "DB_USER", str),
        ("password", "DB_PASSWORD", str),
        ("name", "DB_NAME", str),
    ):
        if var in env:
            setattr(database, attr, cast(env[var]))
    if "ETL_RAW_DIR" in env:
        paths.raw_dir = Path(env["ETL_RAW_DIR"]).resolve()

    lg = raw.get("logging", {})
    log_file = lg.get("file")
    logging_cfg = LoggingConfig(level=lg.get("level", "INFO"), file=p(log_file, log_file) if log_file else None)
    if "ETL_LOG_LEVEL" in env:
        logging_cfg.level = env["ETL_LOG_LEVEL"]

    return Config(project_root, paths, transform, validation, database, logging_cfg)
