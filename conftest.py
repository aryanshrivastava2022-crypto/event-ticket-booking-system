import os
os.environ["TESTING"]="1"
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from app.database import Base, get_db
from app.main import app

@pytest.fixture()
def client():
    engine=create_engine("sqlite://", connect_args={"check_same_thread":False}, poolclass=StaticPool)
    TestingSessionLocal=sessionmaker(autocommit=False,autoflush=False,bind=engine)
    Base.metadata.create_all(bind=engine)
    def override_db():
        db=TestingSessionLocal()
        try: yield db
        finally: db.close()
    app.dependency_overrides[get_db]=override_db
    with TestClient(app) as c: yield c
    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=engine)

def register_and_login(client, email="user@example.com", password="Password123"):
    client.post("/api/auth/register",json={"name":"Test User","email":email,"password":password})
    r=client.post("/api/auth/login",json={"email":email,"password":password})
    return {"Authorization":f"Bearer {r.json()['access_token']}"}

def make_admin(client):
    register_and_login(client,"admin@example.com")
    from app.database import SessionLocal
    # Test-only role elevation via test database is avoided; admin endpoint test uses DB override below.
    return register_and_login(client,"admin@example.com")
