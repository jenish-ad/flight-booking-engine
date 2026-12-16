from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import text
from sqlmodel import create_engine

from app.models import (  # noqa: F401  (registers the tables)
    orders,
    payments,
    permissions,
    users,
)

ALEMBIC_INI = Path(__file__).resolve().parents[1] / "alembic.ini"


@pytest.fixture
def alembic_config(tmp_path, monkeypatch):
    url = f"sqlite:///{(tmp_path / 'migrations.db').as_posix()}"
    monkeypatch.setenv("DATABASE_URL", url)
    return Config(str(ALEMBIC_INI)), url


def test_migrations_match_the_models(alembic_config):
    config, _ = alembic_config
    command.upgrade(config, "head")
    # Fails if a model changed without a migration being added.
    command.check(config)


def test_downgrade_and_upgrade_again(alembic_config):
    config, _ = alembic_config
    command.upgrade(config, "head")
    command.downgrade(config, "base")
    command.upgrade(config, "head")


def test_upgrades_a_database_made_before_alembic(alembic_config):
    """Before Alembic, create_all made the 0001 tables with no version stamp."""
    config, url = alembic_config
    command.upgrade(config, "0001")
    with create_engine(url).begin() as connection:
        connection.execute(text("DROP TABLE alembic_version"))

    command.upgrade(config, "head")
    command.check(config)
