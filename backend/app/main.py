from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.database import Base, SessionLocal, engine
from app.models import Device
from app.routers import alerts, bandwidth, dashboard, devices, diagnostics, reports
from app.services.bandwidth import sample_and_record_interfaces
from app.services.network_monitor import check_and_record_device
from app.services.scheduler import start_scheduler, stop_scheduler

DEFAULT_SEED_DEVICES = [
    {
        "name": "Local Loopback",
        "ip_address": "127.0.0.1",
        "hostname": "localhost",
        "device_type": "server",
        "location": "Local Host",
        "description": "Local loopback interface for baseline health verification",
    },
    {
        "name": "Cloudflare DNS",
        "ip_address": "1.1.1.1",
        "hostname": "one.one.one.one",
        "device_type": "dns_resolver",
        "location": "External Edge",
        "description": "Primary public DNS resolver connectivity target",
    },
    {
        "name": "Google Public DNS",
        "ip_address": "8.8.8.8",
        "hostname": "dns.google",
        "device_type": "dns_resolver",
        "location": "External Edge",
        "description": "Secondary public DNS resolver connectivity target",
    },
]


def _seed_initial_data() -> None:
    db = SessionLocal()
    try:
        if db.query(Device).count() == 0:
            for item in DEFAULT_SEED_DEVICES:
                dev = Device(**item, is_active=True, status="unknown")
                db.add(dev)
            db.commit()
            for dev in db.query(Device).all():
                if dev.ip_address == "127.0.0.1":
                    check_and_record_device(db, dev)
        sample_and_record_interfaces(db)
    finally:
        db.close()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    Base.metadata.create_all(bind=engine)
    _seed_initial_data()
    start_scheduler()
    try:
        yield
    finally:
        stop_scheduler()


settings = get_settings()

app = FastAPI(
    title=settings.app_name,
    version="1.0.0",
    description="Python-based network monitoring, automated diagnostics, bandwidth analytics, and reporting API.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(dashboard.router)
app.include_router(devices.router)
app.include_router(diagnostics.router)
app.include_router(bandwidth.router)
app.include_router(alerts.router)
app.include_router(reports.router)


@app.get("/api/health", tags=["Health"])
def health_check() -> dict:
    return {"status": "ok", "service": settings.app_name}
