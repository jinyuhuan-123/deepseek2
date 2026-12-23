from pathlib import Path

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import URL, make_url
from sqlalchemy.exc import ArgumentError

ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ROOT / '.env', env_file_encoding='utf-8', extra='ignore')
    database_url: SecretStr | None = None

    def database(self) -> URL:
        if not self.database_url:
            raise ValueError('DATABASE_URL is required for database operations')
        try:
            url = make_url(self.database_url.get_secret_value())
        except (ValueError, ArgumentError):
            raise ValueError('Invalid DATABASE_URL') from None
        if (url.drivername != 'mysql+asyncmy' or not url.host or not url.database
                or not url.username or url.password == 'CHANGE_ME'):
            raise ValueError('DATABASE_URL must identify a configured mysql+asyncmy database')
        return url.update_query_dict({'charset': 'utf8mb4'})


def require_test_database(url: URL) -> None:
    if (url.drivername != 'mysql+asyncmy'
            or url.host not in ('127.0.0.1', 'localhost', '::1')
            or url.database != 'student_chat_test'
            or set(url.query) - {'charset'}):
        raise ValueError('Only a dedicated local student_chat_test database is allowed')
