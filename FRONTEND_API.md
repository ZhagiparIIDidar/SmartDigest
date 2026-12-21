# Day News: инструкция для frontend-разработчика

## Запуск

Backend запускается из корня проекта:

```powershell
.venv\Scripts\Activate.ps1
$env:DAY_NEWS_DATABASE_URL = "sqlite:///./day_news.db"
python -m alembic upgrade head
uvicorn backend.app.asgi:app --reload
```

По умолчанию API доступен по адресу:

```text
http://127.0.0.1:8000
```

Для frontend на Vite используется:

```text
http://localhost:5173
```

Этот origin уже разрешён CORS. Другие origins можно передать через `DAY_NEWS_CORS_ORIGINS`, через запятую.

## Общие правила

- Формат запросов и ответов: JSON.
- Для защищённых адресов нужен заголовок `Authorization: Bearer <access_token>`.
- При отсутствии или неверном токене backend возвращает `401`.
- Ошибки валидации FastAPI возвращаются с кодом `422`.
- Данные токена нужно хранить в состоянии приложения frontend и добавлять к каждому защищённому запросу.
- Сейчас токены хранятся в памяти backend. После перезапуска backend пользователь должен войти снова.

Пример общего fetch-клиента:

```ts
const API_URL = "http://127.0.0.1:8000";

async function apiFetch(path: string, options: RequestInit = {}) {
  const token = localStorage.getItem("access_token");
  const headers = new Headers(options.headers);
  headers.set("Content-Type", "application/json");
  if (token) headers.set("Authorization", `Bearer ${token}`);

  const response = await fetch(`${API_URL}${path}`, { ...options, headers });
  const body = await response.json().catch(() => null);
  if (!response.ok) throw { status: response.status, body };
  return body;
}
```

## Регистрация

`POST /auth/register`

Запрос:

```json
{
  "username": "student",
  "email": "student@example.com",
  "password": "strong-password",
  "birth_date": "2005-05-20",
  "profile_type": "student"
}
```

Для профиля `working` обязательно передать `work_subtype`:

```json
{
  "username": "freelancer",
  "email": "freelancer@example.com",
  "password": "strong-password",
  "birth_date": "1990-05-20",
  "profile_type": "working",
  "work_subtype": "freelancer"
}
```

Допустимые значения профиля:

- `student` — категории `tasks`, `study`, `university_events`;
- `elderly` — категории `family`, `news`, `cooking`;
- `working` — категории `work`, `clients`.

Успешный ответ: `201 Created`.

```json
{
  "id": 1,
  "username": "student",
  "profile_type": "student"
}
```

## Вход

`POST /auth/login`

Вход работает по логину или email:

```json
{
  "login": "student",
  "password": "strong-password"
}
```

Ответ `200`:

```json
{
  "id": 1,
  "username": "student",
  "access_token": "...",
  "refresh_token": "..."
}
```

После входа сохранить оба токена и перейти на главную страницу.

## Обновление и завершение сессии

Когда access token истёк, отправить refresh token:

`POST /auth/refresh`

```json
{
  "refresh_token": "..."
}
```

Backend ротирует оба токена. Старый refresh token после этого использовать нельзя.

```json
{
  "id": 1,
  "username": "student",
  "access_token": "new-access-token",
  "refresh_token": "new-refresh-token"
}
```

Для выхода:

`POST /auth/logout`

```json
{
  "refresh_token": "..."
}
```

## Текущий пользователь

`GET /auth/me`

Ответ:

```json
{
  "id": "1",
  "username": "student"
}
```

Если ответ `401`, удалить сохранённый токен и показать страницу входа.

## Список чатов

`GET /chats?page=1&page_size=20`

Backend синхронизирует чаты из источника, сохраняет их метаданные в базе и возвращает только групповые чаты. Повторные запросы используют кэш на 10 минут. Для принудительной синхронизации добавьте `refresh=true`.

```json
[
  {
    "id": 1,
    "name": "Study group",
    "source": "mock",
    "subscribed": false,
    "avatar_url": "/media/chat-avatars/abc123.jpg"
  },
  {
    "id": 2,
    "name": "Family group",
    "source": "mock",
    "subscribed": true,
    "avatar_url": null
  }
]
```
Ответ с пагинацией:

```json
{
  "items": [
    {
      "id": 1,
      "name": "Study group",
      "source": "mock",
      "subscribed": false,
      "avatar_url": "/media/chat-avatars/abc123.jpg"
    }
  ],
  "page": 1,
  "page_size": 20,
  "total": 1,
  "has_next": false
}
```

Старый вызов `/chats` без параметра `page` сохраняет совместимость и возвращает массив.

Frontend показывает список с checkbox и круглой аватаркой. Если `avatar_url` равен `null` или изображение не загрузилось, нужно показать fallback-иконку. В запросах нужно использовать числовой `id`, а не название чата.

## Подписка на чат

Подписать пользователя:

`POST /subscriptions/{chat_id}`

Ответ `201`:

```json
{
  "chat_id": 1,
  "subscribed": true
}
```

Отписать пользователя:

`DELETE /subscriptions/{chat_id}`

Ответ `200`:

```json
{
  "chat_id": 1,
  "subscribed": false
}
```

## Дайджест

Получить уже сохранённый дайджест:

`GET /digest?page=1&page_size=20`

Ответ:

```json
{
  "categories": {
    "study": [
      {
        "id": 10,
        "text": "Экзамен завтра в десять",
        "author": "Teacher",
        "importance": "high",
        "created_at": "2026-12-19T10:00:00+00:00",
        "group_name": "Study group",
        "category": "study"
      }
    ],
    "news": []
  },
  "top": [
    {
      "id": 10,
      "text": "Экзамен завтра в десять",
      "author": "Teacher",
      "importance": "high",
      "created_at": "2026-12-19T10:00:00+00:00",
      "group_name": "Study group",
      "category": "study"
    }
  ],
  "page": 1,
  "page_size": 20,
  "total": 1,
  "has_next": false
}
```

Сообщения внутри категории отсортированы по важности:

```text
high → medium → low
```

`top` содержит не более пяти самых важных сообщений.

Если подписок или сообщений нет:

```json
{
  "categories": {},
  "top": []
}
```

Frontend должен показать понятное пустое состояние, например: «Выберите хотя бы один чат, чтобы собрать дайджест».

## Ручное обновление

`POST /digest/refresh`

Запускает импорт сообщений и возвращает новый дайджест:

```json
{
  "imported": 2,
  "digest": {
    "categories": {},
    "top": []
  }
}
```

Во время запроса кнопку обновления нужно блокировать и показывать состояние загрузки. Новые сообщения появляются после ручного или фонового обновления.

## Настройка частоты

`PUT /settings/refresh-interval`

Запрос:

```json
{
  "minutes": 15
}
```

Допустимые значения: `15`, `60`, `180`.

## Подключение Telegram

Сначала backend должен быть запущен с переменными `TELEGRAM_API_ID`, `TELEGRAM_API_HASH` и `TELEGRAM_SESSION_PATH`. Если session ещё не существует, она создастся после успешной авторизации.

Проверить статус:

`GET /telegram/auth/status`

Запросить код:

`POST /telegram/auth/request-code`

```json
{ "phone": "+77000000000" }
```

Подтвердить код:

`POST /telegram/auth/confirm-code`

```json
{ "phone": "+77000000000", "code": "12345" }
```

Если включена двухэтапная защита, backend вернёт `requires_password: true`. После этого вызвать `POST /telegram/auth/confirm-password`:

```json
{ "password": "telegram-2fa-password" }
```

Код и пароль не сохраняются в базе. Session-файл хранится только на backend.

Ответ:

```json
{
  "minutes": 15
}
```

## Рекомендуемый frontend-сценарий

1. Показать форму регистрации или входа.
2. После входа сохранить `access_token`.
3. Запросить `/auth/me`.
4. Запросить `/chats`.
5. Показать пользователю список групповых чатов.
6. Сохранить checkbox через `POST` или `DELETE /subscriptions/{chat_id}`.
7. Открыть `/digest`.
8. Кнопкой «Обновить» вызвать `POST /digest/refresh`.
9. На странице настроек вызвать `PUT /settings/refresh-interval`.
10. При любом `401` очистить токен и перенаправить на `/login`.

## Что пока не реализовано

- Vue-компоненты и маршрутизация frontend;
- OAuth через Google, GitHub и Яндекс;
- настоящий Telegram-адаптер;
- вложения и файлы;
- отдельные действия над задачами;
- постоянное хранение access/refresh-токенов;
- подключение платных подписок (сейчас есть демонстрационное окно возможностей Pro);
- смена языка, темы и размера шрифта через API.
