from functools import lru_cache
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    app_name: str = "Network Monitoring & Automated Troubleshooting System"
    app_env: str = "development"
    host: str = "0.0.0.0"
    port: int = 8005

    # Supports PostgreSQL (postgresql+psycopg2://...) or SQLite fallback
    database_url: str = f"sqlite:///{(BASE_DIR / 'network_monitoring.db').as_posix()}"

    monitor_interval_seconds: int = 30
    bandwidth_interval_seconds: int = 15
    ping_timeout_seconds: float = 2.0
    ping_packet_count: int = 4
    high_latency_threshold_ms: float = 150.0
    packet_loss_threshold_pct: float = 20.0

    admin_api_key: str = ""
    allow_public_ip_scanning: bool = True
    allowed_cors_origins: str = "http://localhost:5175,http://127.0.0.1:5175,http://localhost:3005"
    scheduler_enabled: bool = True

    reports_dir: Path = BASE_DIR / "generated_reports"

    model_config = SettingsConfigDict(
        env_file=str(BASE_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.allowed_cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    settings.reports_dir.mkdir(parents=True, exist_ok=True)
    return settings
