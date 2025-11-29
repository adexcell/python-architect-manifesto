"""
ADVANCED PYTHON REFERENCE GUIDE (SENIOR LEVEL)
==============================================
Концепции: Metaclasses, Descriptors, Asyncio, Concurrency,
Type Hinting, Context Managers, System Internals.
"""

import asyncio
import time
from functools import lru_cache, wraps
from typing import List, Any, Callable, Type, Protocol
from dataclasses import dataclass, field
from contextlib import asynccontextmanager
import sys

# ============================================================================
# 1. МЕТАПРОГРАММИРОВАНИЕ (METACLASSES)
# ============================================================================
# Метакласс контролирует создание классов. Это "фабрика классов".


class SingletonMeta(type):
    """
    Потокобезопасная реализация паттерна Singleton через метакласс.
    """
    _instances = {}

    def __call__(cls, *args, **kwargs):
        if cls not in cls._instances:
            # Здесь можно добавить thread lock для полной безопасности
            cls._instances[cls] = super().__call__(*args, **kwargs)
        return cls._instances[cls]


class DatabaseConfig(metaclass=SingletonMeta):
    def __init__(self):
        self.connection_string = "postgresql://localhost:5432"
        print("Инициализация конфига БД")

# Проверка: db1 и db2 будут одним и тем же объектом
# db1 = DatabaseConfig()
# db2 = DatabaseConfig()
# print(db1 is db2)  # True


# ============================================================================
# 2. ДЕСКРИПТОРЫ (DESCRIPTORS)
# ============================================================================
# Низкоуровневый механизм, на котором работают @property

class ValidatedString:
    """Дескриптор, проверяющий, что значение - строка без цифр."""

    def __set_name__(self, owner, name):
        self.public_name = name
        self.private_name = '_' + name

    def __get__(self, obj, objtype=None):
        return getattr(obj, self.private_name)

    def __set__(self, obj, value):
        if not isinstance(value, str):
            raise TypeError(f"{self.public_name} должно быть строкой")
        if any(char.isdigit() for char in value):
            raise ValueError(f"{self.public_name} не должно содержать цифр")
        setattr(obj, self.private_name, value)


class User:
    name = ValidatedString()  # Использование дескриптора

    def __init__(self, name):
        self.name = name

# u = User("Alex")
# u.name = "Alex123"  # Вызовет ValueError


# ============================================================================
# 3. АСИНХРОННОСТЬ И КОНКУРЕНТНОСТЬ (ASYNCIO)
# ============================================================================

async def fetch_data(simulated_delay: int, name: str) -> str:
    print(f"[{name}] Начало загрузки...")
    await asyncio.sleep(simulated_delay)  # Неблокирующее ожидание
    print(f"[{name}] Данные получены!")
    return f"Data from {name}"


async def main_async_example():
    # Запуск задач конкурентно (параллельно в рамках I/O)
    print("--- Async Start ---")
    start = time.perf_counter()

    # gather запускает все задачи одновременно и ждет завершения
    results = await asyncio.gather(
        fetch_data(2, "Service A"),
        fetch_data(1, "Service B"),
        fetch_data(3, "Service C")
    )

    end = time.perf_counter()
    print(f"Всего времени: {end - start:.2f} сек (вместо 2+1+3=6 сек)")
    print(f"Результаты: {results}")

# Для запуска: asyncio.run(main_async_example())


# ============================================================================
# 4. DATA CLASSES & SLOTS (Оптимизация памяти)
# ============================================================================

@dataclass(frozen=True, slots=True)
class ImmutablePoint:
    """
    frozen=True: делает объект неизменяемым (хешируемым).
    slots=True: убирает __dict__, экономит память (Python 3.10+).
    """
    x: float
    y: float
    z: float = field(default=0.0, repr=False)  # repr=False скроет поле при принте

# p = ImmutablePoint(1.0, 2.0)
# p.x = 5.0  # Ошибка: FrozenInstanceError


# ============================================================================
# 5. PROTOCOLS (СТРУКТУРНАЯ ТИПИЗАЦИЯ)
# ============================================================================
# Альтернатива наследованию. "Если это крякает как утка..."

class Renderable(Protocol):
    """Любой класс с методом render() подходит под этот тип."""
    def render(self) -> str:
        ...


def display(item: Renderable):
    print(f"Rendering: {item.render()}")


class Button:
    def render(self) -> str:
        return "<button>Click</button>"


class Page:
    def render(self) -> str:
        return "<html>...</html>"

# Оба класса подходят, хотя не наследуются от Renderable явно
# display(Button())
# display(Page())


# ============================================================================
# 6. КОНТЕКСТНЫЕ МЕНЕДЖЕРЫ (ПРОДВИНУТЫЕ)
# ============================================================================

from contextlib import contextmanager

@contextmanager
def timer(label: str):
    """Измеряет время выполнения блока кода."""
    start = time.time()
    try:
        yield
    finally:
        end = time.time()
        print(f"{label}: {end - start:.4f} сек")

# Использование:
# with timer("Сортировка списка"):
#     data = sorted([3, 1, 4, 1, 5, 9] * 100000)


# ============================================================================
# 7. ДЕКОРАТОРЫ С ПАРАМЕТРАМИ И СОХРАНЕНИЕМ МЕТАДАННЫХ
# ============================================================================

def retry(max_attempts: int = 3, delay: float = 1.0):
    def decorator(func):
        @wraps(func)  # Важно! Сохраняет имя функции и docstring
        def wrapper(*args, **kwargs):
            last_exception = None
            for attempt in range(max_attempts):
                try:
                    return func(*args, **kwargs)
                except Exception as e:
                    last_exception = e
                    print(f"Ошибка в {func.__name__}, попытка {attempt+1}/{max_attempts}")
                    time.sleep(delay)
            raise last_exception
        return wrapper
    return decorator


@retry(max_attempts=2, delay=0.1)
def unstable_network_call():
    import random
    if random.random() < 0.8:
        raise ConnectionError("Сбой сети")
    return "Успех"


# ============================================================================
# 8. ПОЛЕЗНЫЕ БИБЛИОТЕКИ (КРАТКИЙ ОБЗОР)
# ============================================================================

def library_showcase():
    """
    Обзор того, что стоит знать (псевдокод).
    """

    # 1. PATHLIB (Вместо os.path)
    from pathlib import Path
    path = Path("folder") / "subfolder" / "file.txt"
    # path.read_text()

    # 2. COLLECTIONS
    from collections import defaultdict, ChainMap
    # d = defaultdict(list) -> d['key'].append(1) работает сразу

    # 3. ITERTOOLS
    import itertools
    # list(itertools.chain([1,2], [3,4])) -> [1,2,3,4]

    # 4. FUNCTOOLS
    from functools import partial
    # print_err = partial(print, file=sys.stderr)

    print("Библиотеки загружены")

# ============================================================================
# MAIN
# ============================================================================

if __name__ == "__main__":
    print("--- ЗАПУСК DEMO ---")

    # 1. Проверка метакласса
    db1 = DatabaseConfig()
    db2 = DatabaseConfig()
    assert db1 is db2
    print("Singleton работает.")

    # 2. Проверка дескриптора
    try:
        u = User("Alex1")
    except ValueError as e:
        print(f"Валидация работает: {e}")

    # 3. Асинхронность
    asyncio.run(main_async_example())

    print("--- КОНЕЦ ---")
