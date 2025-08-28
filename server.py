from fastapi import FastAPI, HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from datetime import datetime, timedelta
import pathlib, hashlib, jwt, json
from decimal import Decimal, InvalidOperation
from typing import Optional

# === Настройки ===
SECRET_KEY = "my_super_secret_key_123"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60

# === FastAPI ===
app = FastAPI()
auth_scheme = HTTPBearer()

# ==== модели ====
class LoginReq(BaseModel):
    login: str
    password: str

class RegisterReq(BaseModel):
    login: str
    password: str
    name: str | None = None
    avatarUrl: str | None = None

class MeUpdateReq(BaseModel):
    name: str | None = None
    avatarUrl: str | None = None

class SumReq(BaseModel):
    a: Optional[str | float | int]
    b: Optional[str | float | int]

class SumRes(BaseModel):
    a: str
    b: str
    result: str  # возвращаем как строку, чтобы не терять точность (десятичная арифметика)

# ==== простое хранилище (файл) ====
DATA_DIR = pathlib.Path(__file__).parent / "data"
DATA_DIR.mkdir(exist_ok=True)
USERS_FILE = DATA_DIR / "users.json"
if not USERS_FILE.exists():
    USERS_FILE.write_text("[]", encoding="utf-8")

def load_users():
    try:
        text = USERS_FILE.read_text(encoding="utf-8").strip()
        users = json.loads(text) if text else []
    except Exception:
        users = []
    # НОРМАЛИЗАЦИЯ СТРУКТУРЫ
    changed = False
    for u in users:
        if "password" not in u:  # старые записи без пароля
            u["password"] = ""   # дефолт; такие записи логин не пройдут
            changed = True
        if "name" not in u:
            u["name"] = ""
            changed = True
        if "avatarUrl" not in u:
            u["avatarUrl"] = ""
            changed = True
        if "createdAt" not in u:
            u["createdAt"] = datetime.utcnow().isoformat()
            changed = True
    if changed:
        save_users(users)
    return users

def save_users(users):
    USERS_FILE.write_text(json.dumps(users, ensure_ascii=False, indent=2), encoding="utf-8")

# ==== JWT ====
def create_access_token(data: dict, expires_delta: timedelta | None = None):
    to_encode = data.copy()
    expire = datetime.utcnow() + (expires_delta or timedelta(minutes=15))
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)

def verify_token(token: str):
    try:
        return jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="TOKEN_EXPIRED")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="INVALID_TOKEN")

# ==== API ====
@app.post("/api/register")
def register(req: RegisterReq):
    users = load_users()
    if any(u["login"] == req.login for u in users):
        raise HTTPException(status_code=409, detail="LOGIN_EXISTS")

    user = {
        "id": len(users) + 1,
        "login": req.login,
        "name": (req.name or "").strip(),
        "avatarUrl": (req.avatarUrl or "").strip(),
        "password": req.password,  # учебный пример (без хэша)
        "createdAt": datetime.utcnow().isoformat()
    }
    users.append(user)
    save_users(users)

    token = create_access_token({"sub": req.login})
    return {"accessToken": token, "tokenType": "Bearer", "expiresIn": 900}

@app.post("/api/login")
def login(req: LoginReq):
    users = load_users()
    user = next((u for u in users if u.get("login") == req.login and u.get("password") == req.password), None)
    if not user:
        raise HTTPException(status_code=401, detail="INVALID_CREDENTIALS")

    token = create_access_token({"sub": req.login})
    return {"accessToken": token, "tokenType": "Bearer", "expiresIn": 900}

@app.get("/api/me")
def me(credentials: HTTPAuthorizationCredentials = Depends(auth_scheme)):
    payload = verify_token(credentials.credentials)
    users = load_users()
    user = next((u for u in users if u["login"] == payload["sub"]), None)
    if not user:
        raise HTTPException(status_code=404, detail="USER_NOT_FOUND")
    # не отдаём пароль
    return {k: v for k, v in user.items() if k != "password"}

@app.put("/api/me")
def update_me(data: MeUpdateReq, credentials: HTTPAuthorizationCredentials = Depends(auth_scheme)):
    payload = verify_token(credentials.credentials)
    users = load_users()
    for u in users:
        if u["login"] == payload["sub"]:
            if data.name is not None:
                u["name"] = data.name.strip()
            if data.avatarUrl is not None:
                u["avatarUrl"] = data.avatarUrl.strip()
            save_users(users)
            return {k: v for k, v in u.items() if k != "password"}
    raise HTTPException(status_code=404, detail="USER_NOT_FOUND")

# ---- отладка (по желанию) ----
@app.post("/debug/verify")
def debug_verify(token: str):
    return verify_token(token)

@app.get("/debug/secret")
def debug_secret():
    return {"sha256(SECRET)": hashlib.sha256(SECRET_KEY.encode()).hexdigest(), "algo": ALGORITHM}

# ---- статика и корень сайта ----
STATIC_DIR = pathlib.Path(__file__).parent / "public"
STATIC_DIR.mkdir(exist_ok=True)

app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

@app.get("/", include_in_schema=False)
def root():
    return FileResponse(STATIC_DIR / "index.html")

# отдать страницу профиля напрямую (удобно для перехода)
@app.get("/profile.html", include_in_schema=False)
def profile_page():
    return FileResponse(STATIC_DIR / "profile.html")


# Страница калькулятора (только выдача HTML; доступ контролирует фронт по токену)
@app.get("/calculator.html", include_in_schema=False)
def calculator_page():
    return FileResponse(STATIC_DIR / "calculator.html")
def parse_number(val) -> Decimal:
    if val is None:
        raise HTTPException(status_code=400, detail="NUMBER_REQUIRED")
    s = str(val).strip().replace(",", ".")
    # допускаем ведущие/внутренние пробелы, но запрещаем буквенные символы
    try:
        d = Decimal(s)
    except InvalidOperation:
        raise HTTPException(status_code=400, detail="NUMBER_BAD_FORMAT")
    return d

# POST /api/sum  — принимает JSON {a,b}
@app.post("/api/sum", response_model=SumRes)
def sum_post(
        body: SumReq,
        credentials: HTTPAuthorizationCredentials = Depends(auth_scheme)
):
    verify_token(credentials.credentials)
    a = parse_number(body.a)
    b = parse_number(body.b)
    res = a + b
    # возвращаем как строки (десятичное представление без экспоненты)
    return {"a": format(a, "f"), "b": format(b, "f"), "result": format(res, "f")}

# GET /api/sum?a=...&b=...  — удобный вариант для простых вызовов/тестов
@app.get("/api/sum", response_model=SumRes)
def sum_get(
        a: str,
        b: str,
        credentials: HTTPAuthorizationCredentials = Depends(auth_scheme)
):
    verify_token(credentials.credentials)
    da = parse_number(a)
    db = parse_number(b)
    res = da + db
    return {"a": format(da, "f"), "b": format(db, "f"), "result": format(res, "f")}
