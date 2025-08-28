## 🚀 Установка и запуск проекта

### 1. Клонирование репозитория
```bash
git clone https://github.com/<ваш_аккаунт>/test_site_for_qa.git
cd test_site_for_qa
```

### 2. Создание виртуального окружения
```bash
python -m venv venv
```

### 3. Активация окружения
```
.\venv\Scripts\Activate
```

### 4. Установка зависимостей
```bash
pip install --upgrade pip
pip install -r requirements.txt
```

### 5. Запуск сервера
```bash
uvicorn server:app --reload --host 0.0.0.0 --port 8000
```
После запуска сайт будет доступен по адресу:
локально: http://127.0.0.1:8000
в локальной сети (например, через Radmin): http://<ваш-ip>:8000

### 6. Структура проекта
test_site_for_qa/
├── server.py          # backend на FastAPI
├── requirements.txt   # зависимости
├── data/              # хранение users.json
└── public/            # фронтенд (index.html, profile.html, calculator.html)


----------------------------------------------------------------------------


# Учебный мини-сайт: Авторизация и Профиль

## 1. Общее описание

**Цель:** учебный мини-сайт с регистрацией и авторизацией (JWT), личным профилем и возможностью править имя и аватар (URL).  
**Стек:**  
- Frontend: HTML/CSS/JS (SPA: `/` и `/profile.html`).  
- Backend: FastAPI (Python), хранение пользователей в `data/users.json`, JWT (HS256).  
- Раздача фронта: FastAPI → `GET /` → `public/index.html`, `GET /profile.html` → страница профиля.

---

## 2. Функциональные требования

### 2.1 Главная страница `/`
- Вкладки: «Войти», «Регистрация».
- Поле **Логин**: телефон `+7XXXXXXXXXX` или email.  
- Поле **Пароль**: 6–20 символов, хотя бы один тип символа (буква/цифра/иной).  
- Кнопка активна только при валидных данных.  
- Успешный вход → редирект `/profile.html`.

### 2.2 Страница профиля `/profile.html`
- Отображает: аватар, логин, имя, дата создания.  
- Действия: **Сохранить** (PUT `/api/me`), **Выйти** (очистка токена), **На главную**.  
- Без токена → редирект `/`.

### 2.3 Страница калькулятора `/calculator.html`
- Поле ввода числа A
- Поле ввода числа B
- Кнопка "Сложить" при нажатии в поле под кнопками отображает сумму чисел А+В
- Кнопка "Профиль" при нажатии переадресует на страницу профиля `/profile.html`
- Кнопка "Выйти" при нажатии переадресует на страницу авторизации `/`
---

## 3. API

### Аутентификация
JWT (HS256). Заголовок:
```
Authorization: Bearer <accessToken>
```
Ошибки:
- 401 TOKEN_EXPIRED  
- 401 INVALID_TOKEN

### 3.1 POST `/api/register`
Создать пользователя.

**Request JSON:**
```json
{ "login": "+79991234567", "password": "Qwerty1!", "name": "Alex" }
```

**Response 200:**
```json
{ "accessToken": "...", "tokenType": "Bearer", "expiresIn": 900 }
```

Ошибки: 400 BAD_FORMAT, 409 LOGIN_EXISTS

---

### 3.2 POST `/api/login`
Вход.

**Request:**
```json
{ "login": "+79991234567", "password": "Qwerty1!" }
```

**Response 200:**
```json
{ "accessToken": "...", "tokenType": "Bearer", "expiresIn": 900 }
```
Ошибки: 401 INVALID_CREDENTIALS

---

### 3.3 GET `/api/me`
Профиль текущего пользователя.

**Request Headers:**

```
Authorization : Bearer <TOKEN>
```

**Response 200:**
```json
{
  "id": 1,
  "login": "+79991234567",
  "name": "Alex",
  "avatarUrl": "https://...",
  "createdAt": "2025-08-21T12:34:56.000000"
}
```

Ошибки: 401 INVALID_TOKEN, 404 USER_NOT_FOUND

---

### 3.4 PUT `/api/me`
Обновить имя/аватар.

**Request Headers:**

```
Authorization : Bearer <TOKEN>
```

**Request:**
```json
{ "name": "Alex Updated", "avatarUrl": "https://..." }
```

**Response 200:** обновлённый профиль.

---

### 3.5 POST `/api/sum`
Сложить числа.

**Request Headers:**

```
Authorization : Bearer <TOKEN>
```

**Request:**
```json
{ "a": "1", "b": "2" }
```

**Response 200:**
```json
{ "a": "-1", "b": "-1", "result": "-2" }
```

Ошибки: 400 NUMBER_BAD_FORMAT
---

## 4. Словарь ошибок
- LOGIN_REQUIRED, LOGIN_BAD_FORMAT  
- PASSWORD_REQUIRED, PASSWORD_TOO_SHORT, PASSWORD_TOO_LONG, PASSWORD_SPACES_ONLY, PASSWORD_NEEDS_KIND  
- LOGIN_EXISTS  
- INVALID_CREDENTIALS  
- INVALID_TOKEN, TOKEN_EXPIRED  
- USER_NOT_FOUND  

