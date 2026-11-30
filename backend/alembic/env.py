from logging.config import fileConfig

from sqlalchemy import Connection, create_engine, pool

from alembic import context
from app.core.config import Settings
from app.core.database import Base, database_url
from app.modules.customers.models import Customer  # noqa: F401 - register in metadata
from app.modules.devices.models import Device  # noqa: F401 - register in metadata
from app.modules.work_orders.models import WorkOrder  # noqa: F401 - register in metadata

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def run_migrations_offline() -> None:
    context.configure(
        dialect_name="postgresql",
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    connection = config.attributes.get("connection")
    if connection is None:
        engine = create_engine(database_url(Settings()), poolclass=pool.NullPool)
        with engine.connect() as connection:
            run_on_connection(connection)
    else:
        run_on_connection(connection)


def run_on_connection(connection: Connection) -> None:
    context.configure(connection=connection, target_metadata=target_metadata)
    with context.begin_transaction():
        context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
