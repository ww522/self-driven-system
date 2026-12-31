"""交互设置本机 .env 的单用户密码；改密码后旧会话失效，重启服务生效。"""
from getpass import getpass
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.auth import hash_password


def main():
    username = input("登录账号 [admin]: ").strip() or "admin"
    if not re.fullmatch(r"[A-Za-z0-9_.-]{1,80}", username):
        raise SystemExit("账号请使用字母、数字、下划线、点或横线")
    password = getpass("新密码（至少12位，最多256位）: ")
    if not 12 <= len(password) <= 256 or password != getpass("重复密码: "):
        raise SystemExit("密码长度不符合要求，或两次输入不一致")
    path = Path(__file__).resolve().parents[1] / ".env"
    text = path.read_text(encoding="utf-8-sig") if path.exists() else ""
    for name, value in {"AUTH_USERNAME": username, "AUTH_PASSWORD_HASH": hash_password(password), "AUTH_SESSION_DAYS": "30"}.items():
        pattern = rf"(?m)^{name}=.*$"
        if re.search(pattern, text):
            text = re.sub(pattern, lambda _: f"{name}={value}", text)
        else:
            text += f"\n{name}={value}"
    path.write_text(text.rstrip() + "\n", encoding="utf-8")
    print("已保存密码哈希；重启后端后生效，旧会话将失效。")


if __name__ == "__main__":
    main()
