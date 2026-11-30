import os
import tempfile

# Must be set BEFORE the app is imported: tests use a throw-away SQLite file.
os.environ["DATA_DIR"] = tempfile.mkdtemp(prefix="saathi-test-")
for var in ("OLLAMA_URL", "WHATSAPP_NUMBER", "DATABASE_URL"):
    os.environ.pop(var, None)

import pytest  # noqa: E402


@pytest.fixture(autouse=True)
def fresh_db():
    from app.db import Base, engine
    from app.seed import seed

    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    seed()
    yield


@pytest.fixture
def db():
    from app.db import SessionLocal

    with SessionLocal() as session:
        yield session


@pytest.fixture
def client():
    from fastapi.testclient import TestClient
    from app.main import app

    with TestClient(app) as c:  # runs lifespan so background watchers have an event loop
        yield c
