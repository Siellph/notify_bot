# Базовый образ с поддержкой Python и TUI
FROM python:3.13

# Устанавливаем необходимые системные зависимости
RUN apt-get update && apt-get install -y \
    build-essential \
    libffi-dev \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Установка poetry или pip зависимости
WORKDIR /app
COPY . /app

# Установка зависимостей
RUN pip install --upgrade pip \
    && pip install --no-cache-dir -r requirements.txt

# Указываем порт, который будет слушать приложение
EXPOSE 8000

# Команда запуска
CMD ["python", "main.py"]
