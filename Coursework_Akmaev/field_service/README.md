# Field Service API

Backend-прототип для курсовой работы на тему: **«Автоматизация управления задачами выездных сотрудников сервисной компании»**.

Сервисная компания принимает заявки от клиентов, менеджер назначает выездного сотрудника, исполнитель получает задачу через API, берет ее в работу и закрывает после выполнения.

## Стек

- Python 3.11+
- Django 5
- Django REST Framework
- Simple JWT
- django-filter
- drf-spectacular
- SQLite
- django-environ
- Docker / Docker Compose

## Запуск одной командой

Из корня репозитория:

```bash
docker compose up --build
```

Если порт `8000` уже занят, можно указать другой внешний порт:

```bash
HOST_PORT=8001 docker compose up --build
```

В PowerShell:

```powershell
$env:HOST_PORT=8001
docker compose up --build
```

Контейнер автоматически выполнит:

```bash
python manage.py migrate
python manage.py seed_demo
python manage.py runserver 0.0.0.0:8000
```

После запуска:

- API: http://localhost:8000/api/
- Swagger: http://localhost:8000/api/docs/
- OpenAPI schema: http://localhost:8000/api/schema/
- Django Admin: http://localhost:8000/admin/

Для быстрой демонстрации в Postman можно импортировать коллекцию:

```text
Field_Service_API.postman_collection.json
```

Сначала выполните запрос `00 Demo context - get tokens and IDs`. Он сам заполнит переменные коллекции: `admin_token`, `worker1_token`, `client1_id`, `worker1_id`, `service_id`, `request_id`.

Также доступна вспомогательная ручка:

```http
GET /api/demo/context/
```

Она возвращает тестовых пользователей, JWT-токены, ID услуг и текущих заявок. Ручка работает только при `DEBUG=True` и нужна для защиты/демонстрации, чтобы не копировать токены вручную.

## Локальный запуск без Docker

```bash
cd field_service
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_demo
python manage.py runserver
```

## Роли

- `admin` — полный доступ, включая Django Admin.
- `manager` — видит все заявки, назначает исполнителей, управляет услугами.
- `field_worker` — видит только назначенные ему заявки, берет их в работу и завершает.
- `client` — создает заявки только от своего имени и видит только свои заявки.

## Тестовые пользователи

| Логин | Пароль | Роль |
|---|---|---|
| `admin` | `admin12345` | `admin` |
| `manager` | `manager12345` | `manager` |
| `worker1` | `worker12345` | `field_worker` |
| `worker2` | `worker12345` | `field_worker` |
| `client1` | `client12345` | `client` |
| `client2` | `client12345` | `client` |

## Тестовые услуги

- Настройка роутера
- Диагностика неисправности
- Подключение оборудования
- Ремонт устройства

## Основные API endpoints

### Авторизация

- `POST /api/auth/register/`
- `POST /api/auth/token/`
- `POST /api/auth/token/refresh/`
- `GET /api/auth/me/`

### Услуги

- `GET /api/services/`
- `POST /api/services/`
- `GET /api/services/{id}/`
- `PATCH /api/services/{id}/`
- `DELETE /api/services/{id}/`

### Заявки

- `GET /api/requests/`
- `POST /api/requests/`
- `GET /api/requests/{id}/`
- `PATCH /api/requests/{id}/`
- `DELETE /api/requests/{id}/`
- `POST /api/requests/{id}/assign/`
- `POST /api/requests/{id}/start/`
- `POST /api/requests/{id}/complete/`
- `POST /api/requests/{id}/cancel/`
- `GET /api/requests/{id}/history/`

## Фильтрация, поиск и сортировка

Для заявок доступны фильтры:

```text
/api/requests/?status=new
/api/requests/?priority=urgent
/api/requests/?service=1
/api/requests/?assigned_worker=3
```

Сортировка:

```text
/api/requests/?ordering=-created_at
/api/requests/?ordering=priority
/api/requests/?ordering=status
```

Поиск:

```text
/api/requests/?search=роутер
```

## Postman-сценарий

1. Зарегистрировать клиента:

```http
POST /api/auth/register/
Content-Type: application/json

{
  "username": "new_client",
  "email": "new_client@example.com",
  "password": "client12345",
  "first_name": "Новый",
  "last_name": "Клиент"
}
```

2. Авторизоваться клиентом:

```http
POST /api/auth/token/
Content-Type: application/json

{
  "username": "new_client",
  "password": "client12345"
}
```

3. Получить список услуг:

```http
GET /api/services/
Authorization: Bearer <access>
```

4. Создать заявку:

```http
POST /api/requests/
Authorization: Bearer <client_access>
Content-Type: application/json

{
  "service": 1,
  "title": "Настроить роутер дома",
  "description": "Нужно настроить Wi-Fi и проверить скорость.",
  "address": "Москва, ул. Примерная, 10",
  "contact_phone": "+7 900 111-22-33",
  "preferred_datetime": "2026-05-20T10:00:00+03:00",
  "priority": "medium"
}
```

5. Авторизоваться менеджером (`manager` / `manager12345`) и получить новые заявки:

```http
GET /api/requests/?status=new
Authorization: Bearer <manager_access>
```

6. Назначить исполнителя:

```http
POST /api/requests/{id}/assign/
Authorization: Bearer <manager_access>
Content-Type: application/json

{
  "assigned_worker": 3,
  "manager_comment": "Назначен ближайший свободный исполнитель"
}
```

7. Авторизоваться исполнителем (`worker1` / `worker12345`) и получить назначенные заявки:

```http
GET /api/requests/
Authorization: Bearer <worker_access>
```

8. Взять заявку в работу:

```http
POST /api/requests/{id}/start/
Authorization: Bearer <worker_access>
Content-Type: application/json

{
  "comment": "Выехал к клиенту"
}
```

9. Завершить заявку:

```http
POST /api/requests/{id}/complete/
Authorization: Bearer <worker_access>
Content-Type: application/json

{
  "comment": "Работы выполнены"
}
```

10. Посмотреть историю статусов:

```http
GET /api/requests/{id}/history/
Authorization: Bearer <worker_access>
```

## Бизнес-правила

- Клиент создает заявки только от своего имени.
- Клиент видит только свои заявки.
- Менеджер и администратор видят все заявки.
- Выездной сотрудник видит только назначенные ему заявки.
- Назначить можно только пользователя с ролью `field_worker`.
- После назначения статус заявки становится `assigned`.
- Исполнитель может взять в работу только назначенную ему заявку.
- Заявка не переводится в `in_progress`, если исполнитель не назначен.
- Заявка завершается только из статуса `in_progress`.
- После `completed` заявку нельзя редактировать, кроме администратора.
- При каждом изменении статуса создается запись в `RequestStatusHistory`.

## Администрирование

Django Admin настроен для пользователей, услуг, заявок и истории статусов:

- фильтры по ролям, статусам, приоритетам и датам;
- поиск по клиентам, исполнителям, заявкам и услугам;
- inline-история статусов внутри заявки;
- ограничение выбора исполнителя пользователями с ролью `field_worker`.
