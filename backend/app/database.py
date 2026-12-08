import json
import os
import time
from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import (
    Column,
    DateTime,
    Float,
    Integer,
    MetaData,
    PrimaryKeyConstraint,
    String,
    Table,
    Text,
    create_engine,
    delete,
    func,
    insert,
    select,
    update,
)
from sqlalchemy.engine import Engine
from sqlalchemy.engine import make_url
from sqlalchemy.dialects.postgresql import insert as postgresql_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert

from .config import settings


def _database_url() -> str:
    url = settings.database_url
    if url.startswith("postgres://"):
        url = url.replace("postgres://", "postgresql+psycopg://", 1)
    elif url.startswith("postgresql://"):
        url = url.replace("postgresql://", "postgresql+psycopg://", 1)
    if not url.startswith("sqlite"):
        return url

    url_path = make_url(url).database
    if not url_path or url_path == ":memory:":
        return url
    path_setting = os.getenv("DATABASE_PATH")
    if not path_setting and settings.database_path not in ("tripmind.db", "./tripmind.db"):
        path_setting = settings.database_path
    path = Path(path_setting or url_path).resolve()
    if path_setting or path.parent != Path("."):
        path.parent.mkdir(parents=True, exist_ok=True)
    return f"sqlite:///{path.as_posix()}"


DATABASE_URL = _database_url()
engine: Engine = create_engine(
    DATABASE_URL,
    pool_pre_ping=True,
    connect_args={"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {},
)
metadata = MetaData()

trips = Table(
    "trips",
    metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("user_id", String(255), nullable=False, server_default="local"),
    Column("request", Text, nullable=False),
    Column("origin", String(255), nullable=False),
    Column("destination", String(255), nullable=False),
    Column("days", Integer, nullable=False),
    Column("travelers", Integer, nullable=False),
    Column("budget", Float, nullable=False),
    Column("result_json", Text, nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False, server_default=func.current_timestamp()),
)
fare_observations = Table(
    "fare_observations",
    metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("origin", String(255), nullable=False),
    Column("destination", String(255), nullable=False),
    Column("departure_date", String(32), nullable=False),
    Column("observed_at", DateTime(timezone=True), nullable=False, server_default=func.current_timestamp()),
    Column("amount", Float, nullable=False),
    Column("currency", String(8), nullable=False),
    Column("provider", String(80), nullable=False),
    Column("travelers", Integer, nullable=False),
)
api_rate_limits = Table(
    "api_rate_limits",
    metadata,
    Column("user_id", String(255), nullable=False),
    Column("bucket", String(80), nullable=False),
    Column("window_start", Integer, nullable=False),
    Column("request_count", Integer, nullable=False),
    PrimaryKeyConstraint("user_id", "bucket", "window_start"),
)


def init_db() -> None:
    config_path = Path(__file__).resolve().parents[1] / "alembic.ini"
    config = Config(str(config_path))
    config.set_main_option("sqlalchemy.url", DATABASE_URL.replace("%", "%%"))
    command.upgrade(config, "head")


def save_trip(data: dict, result: dict, user_id: str = "local") -> int:
    with engine.begin() as connection:
        saved = connection.execute(
            insert(trips).values(
                user_id=user_id,
                request=data["request"],
                origin=data["origin"],
                destination=data["destination"],
                days=data["days"],
                travelers=data["travelers"],
                budget=data["budget"],
                result_json=json.dumps(result, default=str),
            )
        )
        return int(saved.inserted_primary_key[0])


def update_trip_result(trip_id: int, result: dict, user_id: str = "local") -> bool:
    with engine.begin() as connection:
        updated = connection.execute(
            update(trips)
            .where(trips.c.id == trip_id, trips.c.user_id == user_id)
            .values(result_json=json.dumps(result, default=str))
        )
        return updated.rowcount > 0


def list_trips(user_id: str = "local") -> list[dict]:
    statement = (
        select(
            trips.c.id,
            trips.c.origin,
            trips.c.destination,
            trips.c.days,
            trips.c.travelers,
            trips.c.budget,
            trips.c.created_at,
        )
        .where(trips.c.user_id == user_id)
        .order_by(trips.c.id.desc())
        .limit(100)
    )
    with engine.connect() as connection:
        items = [dict(row) for row in connection.execute(statement).mappings().all()]
    for item in items:
        created_at = item.get("created_at")
        if hasattr(created_at, "strftime"):
            item["created_at"] = created_at.strftime("%Y-%m-%d %H:%M:%S")
    return items


def get_trip(trip_id: int, user_id: str = "local") -> dict | None:
    statement = select(trips).where(trips.c.id == trip_id, trips.c.user_id == user_id)
    with engine.connect() as connection:
        row = connection.execute(statement).mappings().first()
    if row is None:
        return None
    result = dict(row)
    result["result"] = json.loads(result.pop("result_json"))
    return result


def save_fares(req, flights) -> None:
    with engine.begin() as connection:
        for flight in flights:
            if flight.get("price") and flight.get("currency") == "INR" and flight.get("live_mode"):
                connection.execute(
                    insert(fare_observations).values(
                        origin=req.origin,
                        destination=req.destination,
                        departure_date=str(flight.get("departure_date") or req.departure_date or ""),
                        amount=float(flight["price"]),
                        currency="INR",
                        provider=flight.get("provider", "Duffel"),
                        travelers=req.travelers,
                    )
                )


def get_fares(origin: str, destination: str) -> list[dict]:
    statement = (
        select(fare_observations)
        .where(
            func.lower(fare_observations.c.origin) == origin.lower(),
            func.lower(fare_observations.c.destination) == destination.lower(),
        )
        .order_by(fare_observations.c.id)
    )
    with engine.connect() as connection:
        rows = [dict(row) for row in connection.execute(statement).mappings().all()]
    for row in rows:
        observed_at = row.get("observed_at")
        if hasattr(observed_at, "isoformat"):
            row["observed_at"] = observed_at.isoformat(sep=" ")
    return rows


def consume_rate_limit(user_id: str, bucket: str, limit: int, window_seconds: int) -> bool:
    if limit <= 0 or window_seconds <= 0:
        raise ValueError("Rate-limit count and window must be positive")

    now = int(time.time())
    window_start = now - now % window_seconds
    values = {
        "user_id": user_id,
        "bucket": bucket,
        "window_start": window_start,
        "request_count": 1,
    }
    key_columns = ["user_id", "bucket", "window_start"]
    if engine.dialect.name == "sqlite":
        statement = sqlite_insert(api_rate_limits).values(**values)
    elif engine.dialect.name == "postgresql":
        statement = postgresql_insert(api_rate_limits).values(**values)
    else:
        raise RuntimeError(f"Unsupported rate-limit database dialect: {engine.dialect.name}")
    statement = statement.on_conflict_do_update(
        index_elements=key_columns,
        set_={"request_count": api_rate_limits.c.request_count + 1},
    ).returning(api_rate_limits.c.request_count)

    with engine.begin() as connection:
        request_count = connection.execute(statement).scalar_one()
        if now % 3600 < 5:
            connection.execute(
                delete(api_rate_limits).where(
                    api_rate_limits.c.window_start < now - 86400
                )
            )
    return request_count <= limit
