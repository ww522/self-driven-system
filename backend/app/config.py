"""应用配置：从 .env 读取，未配置的项使用占位默认值。"""
from pathlib import Path

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent  # backend/


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # DeepSeek API（占位，用户复制 .env.example 为 .env 后填写）
    deepseek_api_key: str = ""
    deepseek_base_url: str = "https://api.deepseek.com"
    deepseek_model: str = "deepseek-v4-flash"

    # 服务
    host: str = "127.0.0.1"
    port: int = 8000

    # 单用户登录；密码只配置 scrypt 哈希，未配置时业务 API 拒绝访问。
    auth_username: str = "admin"
    auth_password_hash: str = ""
    auth_session_days: int = Field(default=30, ge=1, le=365)

    # 数据库（MySQL；本机 .env 用 MYSQL_HOST/PORT/USER，微信云托管注入 MYSQL_ADDRESS/USERNAME）
    mysql_host: str = "127.0.0.1"
    mysql_port: int = 3306
    mysql_user: str = "selfdrive"
    mysql_password: str = ""
    mysql_db: str = "selfdrive"
    mysql_address: str = ""    # 微信云托管：内网连接地址，形如 host 或 host:port
    mysql_username: str = ""   # 微信云托管：数据库账号名

    # 日志
    debug: bool = False

    @model_validator(mode="after")
    def _resolve_wx_cloud_mysql(self) -> "Settings":
        """兼容微信云托管变量：MYSQL_ADDRESS(host[:port]) / MYSQL_USERNAME 覆盖 host/port/user。"""
        if self.mysql_address:
            addr = self.mysql_address.strip()
            host_part, _, port_part = addr.rpartition(":")
            if host_part and port_part.isdigit():
                self.mysql_host = host_part
                self.mysql_port = int(port_part)
            else:
                self.mysql_host = addr
        if self.mysql_username:
            self.mysql_user = self.mysql_username
        return self

    @property
    def ai_configured(self) -> bool:
        """API key 是否为真实可用的 key（非占位）。"""
        return bool(self.deepseek_api_key.strip())


settings = Settings()
