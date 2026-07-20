import aiohttp
import json
import os
import asyncio
from conf import settings
from conf import mylogger

import emoji

semaphore = asyncio.Semaphore(settings.NOTIFIE_SEMAPHORE)

TELEGRAM_API_URL = f"https://api.telegram.org/bot{settings.BOT_TOKEN}"
USER_TG_FILE = "conf/user_tg.txt"
USER_MESSAGE_STORE_FILE = "conf/user_message_store.json"

message_queue = asyncio.Queue()


def load_user_ids():
    """Загружаем идентификаторы пользователей из файла"""
    user_ids = []
    if os.path.exists(USER_TG_FILE):
        with open(USER_TG_FILE, "r", encoding="utf-8") as f:
            user_ids = [line.strip() for line in f if line.strip().isdigit()]
    return user_ids


user_ids = load_user_ids()


def load_user_message_store():
    """Загружаем идентификаторы сообщений для каждого пользователя из файла"""
    if os.path.exists(USER_MESSAGE_STORE_FILE):
        with open(USER_MESSAGE_STORE_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {user_id: {} for user_id in user_ids}


user_message_store = load_user_message_store()


async def save_user_message_store():
    """Сохраняет user_message_store в файл"""
    try:
        with open(USER_MESSAGE_STORE_FILE, "w", encoding="utf-8") as f:
            json.dump(user_message_store, f, ensure_ascii=False, indent=4)
    except Exception as e:
        await mylogger(f'Ошибка при сохранении данных: {e}', 'error')


async def send_or_update_status(session, user_id: str, station_id: str, status: str, emoji_status: str = ':white_circle:'):
    """Отправляет или обновляет сообщение пользователю"""
    emoji_map = {
        ':red_circle:': 'Ошибка при обновлении',
        ':green_circle:': 'Обновление завершено успешно',
        ':purple_circle:': 'Обновление завершено',
        ':blue_circle:': 'Идет обновление',
        ':yellow_circle:': 'Обновление прервано'
    }

    message_title = emoji_map.get(emoji_status, 'Статус обновления')
    message_text = emoji.emojize(f"{emoji_status} *{message_title}* `{station_id}`\n📌 *{status}*")

    while True:
        try:
            async with semaphore:
                async with asyncio.Lock():
                    if user_id not in user_message_store:
                        user_message_store[user_id] = {}

                    message_id = user_message_store[user_id].get(station_id)

                if message_id:
                    # Обновляем сообщение
                    edit_url = f"{TELEGRAM_API_URL}/editMessageText"
                    payload = {
                        "chat_id": user_id,
                        "message_id": message_id,
                        "text": message_text,
                        "parse_mode": "Markdown",
                        "disable_notification": True,
                    }
                    async with session.post(edit_url, json=payload) as response:
                        data = await response.json()
                        if response.status == 429:
                            retry_after = data["parameters"]["retry_after"]
                            await mylogger(f"[{station_id}] 429 Too Many Requests. Жду {retry_after + 1} сек...", 'warning')
                            await asyncio.sleep(retry_after + 1)
                            continue
                        elif response.status == 200:
                            break
                        elif response.status == 400 and "message is not modified" in data.get("description", "").lower():
                            await mylogger(f"[{station_id}] Сообщение не изменено, повторная отправка не требуется", 'info')
                            break
                        else:
                            await mylogger(f"[{station_id}] Ошибка обновления сообщения: {await response.text()}", 'error')
                            await asyncio.sleep(2)
                else:
                    # Отправляем новое сообщение
                    send_url = f"{TELEGRAM_API_URL}/sendMessage"
                    payload = {
                        "chat_id": user_id,
                        "text": message_text,
                        "parse_mode": "Markdown",
                        "disable_notification": True,
                    }
                    async with session.post(send_url, json=payload) as response:
                        data = await response.json()
                        if response.status == 429:
                            retry_after = data["parameters"]["retry_after"]
                            await mylogger(f"[{station_id}] 429 Too Many Requests. Жду {retry_after + 1} сек...", 'warning')
                            await asyncio.sleep(retry_after + 1)
                            continue
                        elif "message_id" in data.get("result", {}):
                            async with asyncio.Lock():
                                user_message_store[user_id][station_id] = data["result"]["message_id"]
                                await save_user_message_store()
                            break
                        else:
                            await mylogger(f"[{station_id}] Ошибка отправки нового сообщения: {await response.text()}", 'error')
                            await asyncio.sleep(2)
        except Exception as e:
            await mylogger(f"[{station_id}] Ошибка при отправке пользователю {user_id}: {e}", 'error')
            await asyncio.sleep(3)


async def send_message_from_queue():
    """Фоновая задача для обработки очереди сообщений"""
    async with aiohttp.ClientSession() as session:
        while True:
            station_id, status, emoji_status = await message_queue.get()
            for user_id in user_ids:
                try:
                    await send_or_update_status(session, user_id, station_id, status, emoji_status)
                    await mylogger(f":outbox_tray: Сообщение отправлено: {user_id}. Сообщений в очереди: {message_queue.qsize()}", level="info")
                    asyncio.sleep(2)
                except Exception as e:
                    await mylogger(f'Ошибка при отправке сообщения пользователю {user_id}: {e}')
            message_queue.task_done()


async def add_to_queue(station_id: str, status: str, emoji_status: str):
    """Добавляет сообщение в очередь"""
    await message_queue.put((station_id, status, emoji_status))
    await mylogger(f":inbox_tray: Сообщений в очереди: {message_queue.qsize()}", level="info")
