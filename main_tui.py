import asyncio
import logging
import logging.config
import os
from datetime import datetime
from threading import Thread
from textual.app import App, ComposeResult
from textual.widgets import Static, Footer, RichLog
from textual.containers import Container
from uvicorn import Config, Server
from notify_core import message_queue as queue
import emoji

# Конфигурация логирования
LOG_DIR = 'logs'
os.makedirs(LOG_DIR, exist_ok=True)
LOG_FILE = os.path.join(LOG_DIR, datetime.now().strftime('log_%Y-%m-%d_%H-%M-%S.log'))


class QueueStatus(Static):
    """Виджет для отображения статуса очереди"""
    def on_mount(self):
        # Устанавливаем периодическое обновление каждые 0.3 секунды
        self.set_interval(0.3, self.update_status)

    def update_status(self):
        try:
            qsize = queue.qsize()
            self.update(f"Сообщений в очереди: [bold cyan]{qsize}[/]")
        except Exception as e:
            self.update(f"[red]Ошибка: {str(e)}[/]")


class TextualLogHandler(logging.Handler):
    """Кастомный обработчик логов для Textual"""
    def __init__(self, log_widget):
        super().__init__()
        self.log_widget = log_widget

    def emit(self, record):
        try:
            msg = self.format(record)
            # Добавляем поддержку emoji
            self.log_widget.write(emoji.emojize(msg))
        except Exception:
            self.handleError(record)


class NotifyApp(App):
    """Главное приложение Textual"""
    CSS = """
    Screen {
        layout: vertical;
    }
    #logs {
        height: 80%;
        border: solid $accent;
        padding: 1;
    }
    #status {
        height: 20%;
        border: solid $accent;
        padding: 1;
    }
    """

    BINDINGS = [("q", "quit", "Quit")]

    def compose(self) -> ComposeResult:
        self.log_widget = RichLog(id="logs", auto_scroll=True, markup=True)
        self.status_view = QueueStatus(id="status")
        yield Container(self.log_widget, self.status_view)
        yield Footer()

    def setup_logging(self):
        """Настройка системы логирования"""
        textual_handler = TextualLogHandler(self.log_widget)
        textual_handler.setFormatter(logging.Formatter("%(asctime)s | %(levelname)-8s | %(message)s"))

        LOGGING_CONFIG = {
            'version': 1,
            'disable_existing_loggers': False,
            'formatters': {
                'file_detailed': {
                    'format': '%(asctime)s | %(levelname)-8s | %(module)-17s | %(funcName)-15s | %(lineno)-4d | %(message)s',
                    'datefmt': '%Y-%m-%d %H:%M:%S',
                },
                'textual': {
                    'format': '%(asctime)s | %(levelname)-8s | %(message)s',
                    'datefmt': '%Y-%m-%d %H:%M:%S',
                },
            },
            'handlers': {
                'file': {
                    'class': 'logging.FileHandler',
                    'formatter': 'file_detailed',
                    'level': 'DEBUG',
                    'filename': LOG_FILE,
                    'encoding': 'utf-8',
                },
                'textual': {
                    'class': '__main__.TextualLogHandler',
                    'formatter': 'textual',
                    'level': 'DEBUG',
                    'log_widget': self.log_widget,
                },
            },
            'root': {
                'level': 'DEBUG',
                'handlers': ['file', 'textual'],
            },
        }

        logging.config.dictConfig(LOGGING_CONFIG)

    def on_mount(self) -> None:
        self.setup_logging()

        # Запуск сервера в отдельном потоке
        def run_server():
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)

            config = Config(
                app="notify_service:app",
                host="0.0.0.0",
                port=8000,
                log_config=None
            )
            server = Server(config=config)
            loop.run_until_complete(server.serve())

        Thread(target=run_server, daemon=True).start()


def run_textual_app():
    app = NotifyApp()
    app.run()


if __name__ == "__main__":
    run_textual_app()
