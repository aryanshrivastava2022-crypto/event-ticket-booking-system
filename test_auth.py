from tests.conftest import register_and_login

def test_register_and_login(client):
    r=client.post("/api/auth/register",json={"name":"A","email":"a@example.com","password":"Password123"})
    assert r.status_code == 201
    login=client.post("/api/auth/login",json={"email":"a@example.com","password":"Password123"})
    assert login.status_code == 200 and "access_token" in login.json()

def test_duplicate_email_rejected(client):
    payload={"name":"A","email":"a@example.com","password":"Password123"}
    client.post("/api/auth/register",json=payload)
    assert client.post("/api/auth/register",json=payload).status_code == 409

def test_events_require_auth(client):
    assert client.get("/api/events").status_code == 401
