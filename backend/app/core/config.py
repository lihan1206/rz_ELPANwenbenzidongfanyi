from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file='.env', env_file_encoding='utf-8', extra='ignore')

    app_name: str = 'EPLAN 文本自动翻译系统'
    api_prefix: str = '/api'
    secret_key: str = Field(default='replace-this-in-production', alias='SECRET_KEY')
    access_token_expire_minutes: int = 60 * 24

    mysql_host: str = 'db'
    mysql_port: int = 3306
    mysql_user: str = 'root'
    mysql_password: str = 'root'
    mysql_db: str = 'eplan_translator'

    frontend_origin: str = 'http://localhost:3000'

    init_admin_username: str = 'admin'
    init_admin_password: str = '123456'

    @property
    def database_url(self) -> str:
        return (
            f"mysql+pymysql://{self.mysql_user}:{self.mysql_password}"
            f"@{self.mysql_host}:{self.mysql_port}/{self.mysql_db}?charset=utf8mb4"
        )


@lru_cache
def get_settings() -> Settings:
    return Settings()
