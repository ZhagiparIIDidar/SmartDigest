from unittest.mock import patch
from backend.tests.test_digest import make_session_factory, FakePipeline
from backend.app.main import create_app
from fastapi.testclient import TestClient


def test_assistant():
    _, factory = make_session_factory()
    client = TestClient(create_app(factory,pipeline=FakePipeline()))
    assert client.post('/digest/ask',json={"question":"test"}).status_code in (401,403)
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
    url='/digest/ask'
    def ask(q='When is the exam?'):
        return client.post(url,headers=headers,json={'question':q})
    assert ask('   ').status_code==422
    assert ask('x'*501).status_code==422
    with patch('backend.app.processing.assistant.generate',side_effect=TimeoutError):
        assert ask().json()['mode']=='local'
        assert ask('zzz').json()['items']==[]
    with patch('backend.app.processing.assistant.generate',side_effect=lambda rows,**kw:[dict(id=rows[0]['id'],text='Tomorrow')]) as gen:
        assert ask().json()['items'][0]['source']=='The exam is tomorrow'
        client.delete(f'/subscriptions/{chat_id}',headers=headers)
        assert ask().json()['mode']=='empty'
        assert gen.call_count==1
