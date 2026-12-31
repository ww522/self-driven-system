"""单用户 scrypt 密码 + 可撤销的随机会话；数据库仅存 token 摘要。"""
from datetime import datetime, timedelta
import hashlib
import hmac
import secrets

from fastapi import APIRouter, HTTPException, Request, Response
from pydantic import BaseModel, Field

from .config import settings
from .database import get_conn

router = APIRouter(prefix="/api/auth", tags=["auth"])


def hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    digest = hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt), n=131072,
                            r=8, p=1, maxmem=256 * 1024 * 1024).hex()
    return f"scrypt${salt}${digest}"


def verify_password(password: str, stored: str) -> bool:
    algorithm, salt, expected = stored.split("$")
    if algorithm != "scrypt":
        raise ValueError("密码哈希必须为 scrypt 格式")
    digest = hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt), n=131072,
                            r=8, p=1, maxmem=256 * 1024 * 1024).hex()
    return hmac.compare_digest(digest, expected)


def credential_hash() -> str:
    return hashlib.sha256((settings.auth_username + "\0" + settings.auth_password_hash).encode()).hexdigest()


def token_hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def require_session(request: Request, response: Response):
    response.headers["Cache-Control"] = "no-store"
    if (request.method, request.url.path) in {
        ("POST", "/api/auth/login"), ("GET", "/api/health")
    }:
        return
    if not settings.auth_password_hash:
        raise HTTPException(503, "尚未配置登录密码")
    scheme, _, token = request.headers.get("authorization", "").partition(" ")
    if scheme.lower() != "bearer" or not token or len(token) > 256:
        raise HTTPException(401, "请先登录", headers={"WWW-Authenticate": "Bearer"})
    digest = token_hash(token)
    with get_conn() as conn:
        session = conn.execute(
            "SELECT id, expires_at FROM auth_sessions "
            "WHERE token_hash=%s AND credential_hash=%s AND expires_at > NOW()",
            (digest, credential_hash()),
        ).fetchone()
    if not session:
        raise HTTPException(401, "登录已过期，请重新登录", headers={"WWW-Authenticate": "Bearer"})
    request.state.session = session
    request.state.token_hash = digest


class LoginIn(BaseModel):
    username: str = Field(min_length=1, max_length=80)
    password: str = Field(min_length=1, max_length=256)


@router.post("/login")
def login(data: LoginIn):
    if not settings.auth_password_hash:
        raise HTTPException(503, "尚未配置登录密码")
    # 两项均计算，账号不匹配也不跳过密码校验。
    password_ok = verify_password(data.password, settings.auth_password_hash)
    username_ok = hmac.compare_digest(data.username.encode(), settings.auth_username.encode())
    if not (password_ok and username_ok):
        raise HTTPException(401, "账号或密码不正确")
    token = secrets.token_urlsafe(32)
    expiry = datetime.now() + timedelta(days=settings.auth_session_days)
    with get_conn() as conn:
        conn.execute("DELETE FROM auth_sessions WHERE expires_at <= NOW() OR credential_hash <> %s",
                     (credential_hash(),))
        conn.execute("INSERT INTO auth_sessions (token_hash,credential_hash,expires_at) VALUES (%s,%s,%s)",
                     (token_hash(token), credential_hash(), expiry))
    return {"token": token, "username": settings.auth_username, "expires_at": expiry.isoformat()}


@router.get("/me")
def me(request: Request):
    return {"username": settings.auth_username, "expires_at": request.state.session["expires_at"]}


@router.post("/logout", status_code=204)
def logout(request: Request):
    with get_conn() as conn:
        conn.execute("DELETE FROM auth_sessions WHERE token_hash=%s", (request.state.token_hash,))
