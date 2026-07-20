import os
import sys
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


# Определяем путь к .env — работает и в режиме .exe
if getattr(sys, 'frozen', False):
    base_dir = sys._MEIPASS  # Временная папка PyInstaller
else:
    base_dir = os.path.dirname(os.path.abspath(__file__))

env_path = os.path.join(base_dir, '..', '.env')  # Путь к .env (на уровень выше conf)


class Settings(BaseSettings):
    LOG_LEVEL: str = Field('INFO', env='LOG_LEVEL')
    NOTIFIE_SEMAPHORE: int = Field(..., env='NOTIFIE_SEMAPHORE')
    BOT_TOKEN: str = Field(..., env='BOT_TOKEN')

    model_config = SettingsConfigDict(env_file=env_path, env_file_encoding='utf-8')


settings = Settings()
