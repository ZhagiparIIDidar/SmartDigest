from unittest.mock import patch
from backend.tests.test_digest import make_session_factory, FakePipeline
from backend.app.main import create_app
from fastapi.testclient import TestClient


def test_tasks():
    _, factory = make_session_factory()
    client = TestClient(create_app(factory,pipeline=FakePipeline()))
    assert client.get("/tasks").status_code in (401,403)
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
    mid = refreshed.json()['digest']['top'][0]['id']
    url = f'/tasks/{mid}'
    def read():
        return client.get('/tasks',headers=headers).json()
    def edit(**kw):
        return client.put(url,headers=headers,json=kw)
    assert read()==[]
    assert edit(hidden=False).status_code==200
    assert edit(done=True,due='2026-12-24').status_code==200
    assert read()[0]['done'] and read()[0]['due']=='2026-12-24'
    assert edit(due='2026-02-30').status_code==422
    assert edit(due=None,done=False,hidden=True).status_code==200
    assert read()[0]['hidden'] and not read()[0]['done'] and read()[0]['due'] is None
    client.delete(f'/subscriptions/{chat_id}',headers=headers)
    assert read()==[] and edit(done=True).status_code==404


def test_scoped_tasks():
    from backend.app.core.tasks import list_tasks, update_task, TaskUpdate
    from backend.tests.test_digest import FakeSource, DigestService, Chat, Subscription, User, Message, select
    _, factory = make_session_factory()
    service = DigestService(factory,FakeSource(),FakePipeline())
    with factory() as db:
        chat = Chat(name='Shared',source='mock',source_chat_id='a')
        for n in ('a','b'):
            u = User(username=n,email=n+'@example.com',password_hash='hash')
            u.subscriptions.append(Subscription(chat=chat))
            db.add(u)
        db.commit()
    service.refresh_user(1)
    with factory() as db:
        m=db.scalar(select(Message))
        m.category.name='tasks'
        mid=m.id
        db.commit()
    assert len(list_tasks(service,1))==1
    update_task(service,1,mid,TaskUpdate(done=True))
    assert list_tasks(service,1)[0]['done'] and not list_tasks(service,2)[0]['done']
