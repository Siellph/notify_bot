import os
from datetime import datetime
import emoji
import logging


LOG_DIR = 'logs'
os.makedirs(LOG_DIR, exist_ok=True)
LOG_FILE = os.path.join(LOG_DIR, datetime.now().strftime('log_%Y-%m-%d_%H-%M-%S.log'))

LOGGING_CONFIG = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'detailed': {
            'format': '%(asctime)s | %(levelname)-8s | %(module)-15s | %(funcName)-25s | %(lineno)-4d | %(message)s',
            'datefmt': '%Y-%m-%d %H:%M:%S',
        },
    },
    'handlers': {
        'file': {
            'class': 'logging.FileHandler',
            'formatter': 'detailed',
            'level': 'DEBUG',
            'filename': LOG_FILE,
            'encoding': 'utf-8',
        },
        'console': {
            'class': 'logging.StreamHandler',
            'formatter': 'detailed',
            'level': 'INFO',
        },
    },
    'root': {
        'level': 'DEBUG',
        'handlers': ['file', 'console'],
    },
}

logger = logging.getLogger(__name__)
logging.config.dictConfig(LOGGING_CONFIG)


async def mylogger(message: str, level: str = "info"):
    emoji_message = emoji.emojize(message)
    getattr(logger, level)(emoji_message)
