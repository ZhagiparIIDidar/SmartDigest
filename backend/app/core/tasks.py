from datetime import date

from fastapi import HTTPException
from pydantic import BaseModel, ConfigDict, StrictBool
from sqlalchemy import select, and_, or_

from backend.app.db.models import Message, Chat, Category, Subscription, TaskState


class TaskUpdate(BaseModel):
    model_config = ConfigDict(extra='forbid')
    done: StrictBool | None = None
    due: date | None = None
    hidden: StrictBool | None = None


def visible(service, uid):
    query = (select(Message, TaskState)
             .join(Chat, Chat.id == Message.chat_id)
             .join(Subscription, Subscription.chat_id == Chat.id)
             .join(Category, Category.id == Message.category_id)
             .outerjoin(TaskState, and_(TaskState.user_id == uid, TaskState.message_id == Message.id))
             .where(Subscription.user_id == uid, or_(Chat.owner_id == uid, Chat.owner_id.is_(None))))
    source = getattr(service._source_for_user(uid), 'source_name', None)
    return query.where(Chat.source == source) if source else query


def list_tasks(service, uid):
    auto = or_(Message.is_task.is_(True), and_(Message.is_task.is_(None), Category.name == 'tasks'))
    query = visible(service, uid).where(or_(auto, TaskState.message_id.is_not(None)))
    with service.session_factory() as db:
        return [dict(service._message_payload(m), done=s.done if s else False,
                     due=s.due if s else None, hidden=s.hidden if s else False)
                for m,s in db.execute(query.order_by(Message.created_at.desc(), Message.id.desc()))]


def update_task(service, uid, mid, data):
    changes = data.model_dump(exclude_unset=True)
    if not changes or any(v is None and k != 'due' for k,v in changes.items()):
        raise HTTPException(422, 'Проверьте поля задачи')
    with service.session_factory() as db:
        row = db.execute(visible(service, uid).where(Message.id == mid)).first()
        if not row:
            raise HTTPException(404, 'Сообщение недоступно')
        state = row[1] or TaskState(user_id=uid, message_id=mid)
        for field, value in changes.items():
            setattr(state,field,value)
        db.add(state)
        db.commit()
    return {'ok':True}
