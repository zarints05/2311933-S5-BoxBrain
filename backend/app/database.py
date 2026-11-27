"""
The connection to the database.

`engine` knows how to reach the database.
`open_session()` hands one session to each request and closes it afterwards.
"""

from sqlalchemy.pool import NullPool
from sqlmodel import Session, SQLModel, create_engine

from app.config import DATABASE_URL

if DATABASE_URL.startswith("sqlite"):
    # FastAPI may use the SQLite file from more than one thread, so we allow that
    engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
else:
    # Supabase's pooler (port 6543) already pools connections and does not
    # support prepared statements, so we switch both off on our side
    engine = create_engine(
        DATABASE_URL,
        poolclass=NullPool,
        connect_args={"prepare_threshold": None},
    )


def build_tables():
    """Create any missing tables. Tables that already exist (and their rows) are not touched."""
    # Import every model so SQLModel knows all the tables
    from app.accounts import models as _accounts  # noqa: F401
    from app.boxes import models as _boxes  # noqa: F401
    from app.events import models as _events  # noqa: F401
    from app.households import models as _households  # noqa: F401

    SQLModel.metadata.create_all(engine)


def open_session():
    session = Session(engine)
    try:
        yield session
    finally:
        session.close()
