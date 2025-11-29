# -*- coding: utf-8 -*-
"""
PYTHON ARCHITECT GUIDE — MODULE 9: DEVOPS & PRODUCTION READINESS
================================================================
Уровень: Senior / Architect
Описание: Конфигурация через Environment (12-factor), обработка сигналов ОС (SIGTERM),
структура идеального Dockerfile и Healthchecks.
"""

import os
import sys
import time
import signal
import threading
from typing import Dict, Any

def header(text):
    print(f"\n{'='*60}\n[MODULE 9] {text}\n{'='*60}")

# ============================================================================
# 1. КОНФИГУРАЦИЯ (THE 12-FACTOR APP)
# ============================================================================
class AppConfig:
    """
    Антипаттерн: хранить настройки в settings.py или config.ini.
    Паттерн Архитектора: настройки читаются из ENV переменных.
    Это позволяет менять конфиг без пересборки Docker-образа.
    """
    def __init__(self):
        # 1. Читаем из окружения
        # 2. Если нет - берем дефолт (для локальной разработки)
        # 3. Приводим типы (Env всегда str)
        
        self.db_host = os.getenv("DB_HOST", "localhost")
        self.db_port = int(os.getenv("DB_PORT", "5432"))
        
        # Секреты никогда не должны иметь дефолтных значений в коде!
        # self.api_key = os.getenv("API_KEY") 
        # if not self.api_key: raise ValueError("API_KEY is missing!")

    def __repr__(self):
        return f"<Config DB={self.db_host}:{self.db_port}>"

def configuration_demo():
    header("1. Конфигурация (Environment Variables)")
    
    # Эмулируем, что Docker передал нам переменные
    os.environ["DB_HOST"] = "production-db.aws.amazon.com"
    os.environ["DB_PORT"] = "9999"
    
    config = AppConfig()
    print(f"Loaded Config: {config}")
    print("Принцип: 'Build once, deploy anywhere'. Образ один, ENV разные.")

# ============================================================================
# 2. GRACEFUL SHUTDOWN (ОБРАБОТКА СИГНАЛОВ)
# ============================================================================
class ServiceKiller:
    """Эмулятор внешнего мира (Kubernetes/Systemd), который убивает процесс."""
    def __init__(self, pid):
        self.pid = pid

    def kill_softly(self):
        print("\n[K8s] Sending SIGTERM to pod...")
        time.sleep(1)
        os.kill(self.pid, signal.SIGTERM)

def graceful_shutdown_demo():
    header("2. Graceful Shutdown (SIGTERM handling)")
    
    """
    Когда ты делаешь `docker stop` или обновляешь под в K8s, процессу
    прилетает сигнал SIGTERM. У процесса есть 30 секунд (обычно), 
    чтобы доделать работу, закрыть соединения с БД и файлы.
    Если не обработать сигнал, процесс убьют жестко (SIGKILL).
    """
    
    # Флаг, который говорит потокам остановиться
    shutdown_flag = threading.Event()
    
    def worker_thread():
        print("[Worker] Started processing requests...")
        while not shutdown_flag.is_set():
            # Эмуляция работы
            print("[Worker] Working...", end="\r")
            time.sleep(0.5)
        print("\n[Worker] Shutdown signal received. Finishing last task...")
        time.sleep(1) # Доделываем работу
        print("[Worker] Cleanup complete. Database connections closed.")

    # Обработчик сигнала (выполняется в главном потоке)
    def handle_sigterm(signum, frame):
        print(f"\n[Main] Received signal {signum}. Starting graceful shutdown...")
        shutdown_flag.set() # Сообщаем потокам

    # Регистрируем сигнал
    signal.signal(signal.SIGTERM, handle_sigterm)
    
    # Запускаем воркер
    t = threading.Thread(target=worker_thread)
    t.start()
    
    # Эмулируем убийство процесса через 2 секунды
    killer = threading.Thread(target=ServiceKiller(os.getpid()).kill_softly)
    killer.start()
    
    # Главный поток ждет завершения воркера
    t.join()
    killer.join()
    print("[Main] Process exited successfully (Exit Code 0).")

# ============================================================================
# 3. АНАТОМИЯ ИДЕАЛЬНОГО DOCKERFILE
# ============================================================================
def dockerfile_anatomy():
    header("3. Идеальный Dockerfile (Multi-stage build)")
    
    dockerfile_content = r"""
# --- STAGE 1: Builder (Сборка зависимостей) ---
# Используем slim версию (меньше мусора, чем в full, но есть glibc, в отличие от alpine)
FROM python:3.11-slim as builder

# Отключаем создание .pyc файлов и буферизацию вывода
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# Сначала копируем ТОЛЬКО requirements.
# Это позволяет использовать кеш Docker: если код поменялся, а либы нет,
# pip install не будет выполняться заново.
COPY requirements.txt .

# Собираем wheels (бинарные пакеты), чтобы не компилировать их в рантайме
RUN pip wheel --no-cache-dir --no-deps --wheel-dir /app/wheels -r requirements.txt


# --- STAGE 2: Runner (Финальный образ) ---
FROM python:3.11-slim

WORKDIR /app

# Создаем непривилегированного пользователя.
# Запуск под root - дыра в безопасности!
RUN groupadd -r appuser && useradd -r -g appuser appuser

# Копируем скомпилированные пакеты из builder
COPY --from=builder /app/wheels /wheels
RUN pip install --no-cache /wheels/*

# Копируем код приложения
COPY . .

# Переключаемся на пользователя
USER appuser

# Healthcheck для Docker/K8s
HEALTHCHECK --interval=30s --timeout=5s --retries=3 \
  CMD curl -f http://localhost:8000/health || exit 1

# Запуск через Gunicorn (Production WSGI server)
# app:app - модуль:объект
CMD ["gunicorn", "--bind", "0.0.0.0:8000", "--workers", "4", "app:app"]
    """
    
    print(dockerfile_content)
    print("\nКЛЮЧЕВЫЕ МОМЕНТЫ:")
    print("1. Multi-stage: Финальный образ не содержит gcc, git и кэша pip.")
    print("2. User appuser: Если хакер взломает приложение, он не получит root на хосте.")
    print("3. COPY requirements ДО кода: Ускоряет CI/CD сборку в 10 раз.")
    print("4. PYTHONUNBUFFERED=1: Без этого логи в Docker не появятся в реальном времени.")

# ============================================================================
# 4. PYTHON VS ALPINE LINUX
# ============================================================================
def why_not_alpine():
    header("4. Почему НЕ стоит использовать Alpine Linux с Python")
    
    """
    Многие новички берут python:alpine, потому что он весит 50MB.
    Архитекторы знают, что это ловушка.
    """
    
    print("Проблема Alpine (musl libc) vs Python (glibc):")
    print("1. Binary Compatibility: Python колеса (wheels) компилируются под manylinux (glibc).")
    print("   Alpine использует musl. Pip не найдет бинарник и начнет КОМПИЛИРОВАТЬ всё из исходников.")
    print("   Итог: Образ собирается 10 минут вместо 30 секунд, и весит больше из-за gcc.")
    print("2. Performance: musl реализация malloc медленнее glibc в многопоточных задачах.")
    print("3. Bugs: Некоторые C-расширения (numpy, grpc) могут вести себя нестабильно.")
    print("\nВЕРДИКТ: Используйте python:3.x-slim (Debian based).")

# ============================================================================
# 5. HEALTHCHECKS & PROBES
# ============================================================================
def healthcheck_implementation():
    header("5. Healthchecks (Liveness vs Readiness)")

    """
    K8s использует две пробы:
    1. Liveness: "Ты жив?" Если нет -> Рестарт контейнера.
    2. Readiness: "Ты готов принимать трафик?" (например, БД подключилась).
       Если нет -> Не посылать трафик, но не убивать.
    """

    is_db_connected = False

    def health_endpoint():
        # Liveness: Простая проверка, что процесс Python не завис
        return 200, "OK"

    def ready_endpoint():
        # Readiness: Проверка зависимостей
        if is_db_connected:
            return 200, "Ready"
        else:
            return 503, "Database Connecting..."

    print("Симуляция старта...")
    print(f"GET /ready -> {ready_endpoint()}") # 503
    
    print("Подключение к БД...")
    is_db_connected = True
    print(f"GET /ready -> {ready_endpoint()}") # 200 (K8s начнет слать трафик)

# ============================================================================
# MAIN
# ============================================================================
if __name__ == "__main__":
    configuration_demo()
    graceful_shutdown_demo()
    dockerfile_anatomy()
    why_not_alpine()
    healthcheck_implementation()

    print("\n[END OF MODULE 9]")
    print("Твой код готов к продакшену.")
    print("Остался финальный этап: SYSTEM DESIGN.")
    print("Как соединить N контейнеров, очереди, кеши и базы в работающую систему.")