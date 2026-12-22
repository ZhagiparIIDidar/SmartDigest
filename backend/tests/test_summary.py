from unittest.mock import patch
from backend.tests.test_digest import make_session_factory, FakePipeline
from backend.app.main import create_app
from fastapi.testclient import TestClient


def test_summary():
    _, factory = make_session_factory()
    client = TestClient(create_app(factory,pipeline=FakePipeline()))
    assert client.get('/digest/summary').status_code in (401,403)
    client.post(
        "/auth/register",
        json={
            "username": "student",
            "email": "student@example.com",
            "password": "strong-password",
            "birth_date": "2005-05-20",
            "profile_type": "student",
        },
    )
    token = client.post(
        "/auth/login",
        json={"login": "student", "password": "strong-password"},
    ).json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    chats = client.get("/chats", headers=headers)
    assert chats.status_code == 200
    assert chats.json()[0]["subscribed"] is False
    chat_id = chats.json()[0]["id"]
    assert client.post(f"/subscriptions/{chat_id}", headers=headers).status_code == 201
    assert client.get("/subscriptions", headers=headers).json()[0]["id"] == chat_id

    refreshed = client.post("/digest/refresh", headers=headers)
    url='/digest/summary'
    assert client.get(url,headers=headers).json()['mode']=='pending'
    with patch('backend.app.processing.summary.generate',side_effect=TimeoutError):
        assert client.post(url,headers=headers).json()['mode']=='local'
    with patch('backend.app.processing.summary.generate',side_effect=lambda rows:[dict(id=rows[0]['id'],text='Экзамен завтра')]) as gen:
        result=client.post(url,headers=headers).json()
        assert result['mode']=='gemini' and result['items'][0]['source']
        assert client.get(url,headers=headers).json()==result
        assert client.post(url,headers=headers).json()==result
        assert gen.call_count==1
        client.delete(f'/subscriptions/{chat_id}',headers=headers)
        assert not client.get(url,headers=headers).json()['items']
