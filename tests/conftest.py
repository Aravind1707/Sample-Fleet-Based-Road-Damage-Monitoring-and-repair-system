import pytest
from fastapi.testclient import TestClient
from backend.main import app
from backend.database import engine, Base

@pytest.fixture(autouse=True, scope="session")
def create_tables():
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)
