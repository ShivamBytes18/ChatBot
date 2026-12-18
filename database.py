import os

from dotenv import load_dotenv
from sqlalchemy import URL, create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

load_dotenv()

# DATABASE_URL is optional and mainly useful for tests (e.g. sqlite:///test.db).
# Normal usage: MySQL configured with the DB_* variables in .env.
_override = os.getenv("DATABASE_URL")

if _override:
    database_url = _override
else:
    database_url = URL.create(
        drivername="mysql+pymysql",
        username=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        host=os.getenv("DB_HOST", "localhost"),
        port=int(os.getenv("DB_PORT", "3306")),
        database=os.getenv("DB_NAME"),
        query={"charset": "utf8mb4"},
    )

_is_sqlite = str(database_url).startswith("sqlite")

engine = create_engine(
    database_url,
    pool_pre_ping=True,
    **({"connect_args": {"check_same_thread": False}} if _is_sqlite else {"pool_recycle": 1800}),
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()


def init_db():
    # Import models only after Base has been initialized
    import models  # noqa: F401

    Base.metadata.create_all(bind=engine)
