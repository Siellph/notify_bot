import asyncio
from uvicorn import Config, Server
from tqdm import tqdm
import emoji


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


if __name__ == "__main__":
    try:
        run_server()
    except KeyboardInterrupt:
        tqdm.write(emoji.emojize(":check_mark_button: Завершение приложения."))
