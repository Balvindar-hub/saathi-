import os
import tempfile

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from .config import settings


class Base(DeclarativeBase):
    pass


def _database_url() -> str:
    if settings.database_url:
        return settings.database_url
    directory = settings.data_dir
    try:
        os.makedirs(directory, exist_ok=True)
        probe = os.path.join(directory, ".w")
        with open(probe, "w") as fh:
            fh.write("ok")
        os.remove(probe)
    except OSError:
        directory = tempfile.mkdtemp(prefix="saathi-")  # unwritable volume: still run
    return "sqlite:///" + os.path.join(directory, "saathi.db").replace("\\", "/")


URL = _database_url()
engine = create_engine(URL, connect_args={"check_same_thread": False} if URL.startswith("sqlite") else {})
SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)


def init_db() -> None:
    from . import models  # noqa: F401  (register tables)

    Base.metadata.create_all(engine)
