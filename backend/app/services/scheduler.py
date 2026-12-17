import logging
from apscheduler.schedulers.background import BackgroundScheduler

from app.config import get_settings
from app.database import SessionLocal
from app.services.bandwidth import sample_and_record_interfaces
from app.services.network_monitor import monitor_all_active_devices

logger = logging.getLogger(__name__)

_scheduler: BackgroundScheduler | None = None


def _run_device_monitoring_job() -> None:
    db = SessionLocal()
    try:
        monitor_all_active_devices(db)
    except Exception as exc:
        logger.exception("Scheduled device monitoring cycle failed: %s", exc)
    finally:
        db.close()


def _run_bandwidth_job() -> None:
    db = SessionLocal()
    try:
        sample_and_record_interfaces(db)
    except Exception as exc:
        logger.exception("Scheduled bandwidth sampling failed: %s", exc)
    finally:
        db.close()


def start_scheduler() -> None:
    global _scheduler
    settings = get_settings()
    if not settings.scheduler_enabled:
        return
    if _scheduler is not None and _scheduler.running:
        return

    _scheduler = BackgroundScheduler(timezone="UTC")
    _scheduler.add_job(
        _run_device_monitoring_job,
        "interval",
        seconds=settings.monitor_interval_seconds,
        id="device_monitoring_job",
        replace_existing=True,
        max_instances=1,
    )
    _scheduler.add_job(
        _run_bandwidth_job,
        "interval",
        seconds=settings.bandwidth_interval_seconds,
        id="bandwidth_sampling_job",
        replace_existing=True,
        max_instances=1,
    )
    _scheduler.start()


def stop_scheduler() -> None:
    global _scheduler
    if _scheduler is not None and _scheduler.running:
        _scheduler.shutdown(wait=False)
    _scheduler = None


def is_scheduler_running() -> bool:
    return bool(_scheduler is not None and _scheduler.running)
