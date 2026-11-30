import pytest
from alembic.config import Config
from sqlalchemy import BigInteger, DateTime, Engine, inspect, text
from sqlalchemy.exc import IntegrityError

from alembic import command


def seed_device(engine: Engine) -> int:
    with engine.begin() as db:
        owner = db.scalar(
            text(
                "INSERT INTO customers (name, phone) "
                "VALUES ('Demo', '000') RETURNING id"
            )
        )
        return db.scalar(
            text(
                "INSERT INTO devices (customer_id, device_type) "
                "VALUES (:id, 'PC') RETURNING id"
            ),
            {"id": owner},
        )


def test_work_order_migration_preserves_customers_and_devices(
    empty_engine: Engine, alembic_config: Config
) -> None:
    command.upgrade(alembic_config, "2c997572e58f")
    device = seed_device(empty_engine)
    command.upgrade(alembic_config, "head")
    command.check(alembic_config)
    schema = inspect(empty_engine)
    columns = {column["name"]: column for column in schema.get_columns("work_orders")}
    assert isinstance(columns["id"]["type"], BigInteger)
    assert columns["id"]["identity"]["always"]
    assert schema.get_pk_constraint("work_orders")["constrained_columns"] == ["id"]
    for field in ["created_at", "delivered_at"]:
        assert isinstance(columns[field]["type"], DateTime)
        assert columns[field]["type"].timezone
    assert any(
        index["column_names"] == ["device_id"] and not index["unique"]
        for index in schema.get_indexes("work_orders")
    )
    with empty_engine.begin() as db:
        row = db.execute(
            text(
                "INSERT INTO work_orders (device_id, problem_description) "
                "VALUES (:id, 'Falla') RETURNING *"
            ),
            {"id": device},
        ).one()
        assert row.status == "pending"
        assert row.created_at.tzinfo is not None
        assert row.delivered_at is None
        assert row.technician_notes is None

    command.downgrade(alembic_config, "2c997572e58f")
    assert not inspect(empty_engine).has_table("work_orders")
    with empty_engine.connect() as db:
        assert db.scalar(text("SELECT id FROM devices")) == device
        assert db.scalar(text("SELECT count(*) FROM customers")) == 1
    command.upgrade(alembic_config, "head")
    command.check(alembic_config)


def test_work_order_database_integrity(engine: Engine) -> None:
    device = seed_device(engine)
    insert = text(
        "INSERT INTO work_orders "
        "(device_id, problem_description, status, delivered_at) "
        "VALUES (:device, :problem, :status, :delivered)"
    )
    valid = {
        "device": device,
        "problem": "Falla",
        "status": "pending",
        "delivered": None,
    }
    for changes, sqlstate in [
        ({"device": device + 1}, "23503"),
        ({"device": None}, "23502"),
        ({"problem": None}, "23502"),
        ({"problem": ""}, "23514"),
        ({"problem": " \t\n "}, "23514"),
        ({"status": None}, "23502"),
        ({"status": "unknown"}, "23514"),
        ({"status": "delivered"}, "23514"),
        ({"delivered": "2026-11-01T00:00:00Z"}, "23514"),
    ]:
        with pytest.raises(IntegrityError) as error, engine.begin() as db:
            db.execute(insert, valid | changes)
        assert error.value.orig.sqlstate == sqlstate
    with engine.begin() as db:
        db.execute(insert, valid)
        db.execute(
            insert, valid | {"status": "delivered", "delivered": "2026-11-01T00:00:00Z"}
        )
    with pytest.raises(IntegrityError) as error, engine.begin() as db:
        db.execute(text("DELETE FROM devices WHERE id = :id"), {"id": device})
    assert error.value.orig.sqlstate == "23503"
