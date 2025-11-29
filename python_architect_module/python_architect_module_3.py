# -*- coding: utf-8 -*-
"""
PYTHON ARCHITECT GUIDE — MODULE 3: METAPROGRAMMING & MAGIC
==========================================================
Уровень: Senior / Architect
Описание: Декораторы с аргументами, Дескрипторы (основа ORM), 
Метаклассы (создание классов на лету) и Интроспекция.
"""

import functools
import inspect
import time
from typing import Any, Callable

def header(text):
    print(f"\n{'='*60}\n[MODULE 3] {text}\n{'='*60}")

# ============================================================================
# 1. ПРОДВИНУТЫЕ ДЕКОРАТОРЫ (С параметрами и состоянием)
# ============================================================================
def advanced_decorators():
    header("1. Декораторы с параметрами и Классы-декораторы")

    """
    Обычный декоратор - это функция, принимающая функцию.
    Декоратор с параметрами - это функция, принимающая аргументы и 
    ВОЗВРАЩАЮЩАЯ декоратор. (Тройная вложенность!)
    """

    # --- A. Декоратор с аргументами ---
    def retry(max_retries=3, delay=0.1):
        def actual_decorator(func):
            @functools.wraps(func) # Копирует имя и docstring оригинальной функции
            def wrapper(*args, **kwargs):
                last_error = None
                for i in range(max_retries):
                    try:
                        return func(*args, **kwargs)
                    except Exception as e:
                        print(f"[Retry] Попытка {i+1} провалилась: {e}")
                        last_error = e
                        time.sleep(delay)
                print("[Retry] Все попытки исчерпаны.")
                raise last_error
            return wrapper
        return actual_decorator

    @retry(max_retries=2, delay=0.01)
    def unstable_network_call():
        import random
        if random.random() < 0.7:
            raise ConnectionError("Сбой сети")
        return "Успех (200 OK)"

    # --- B. Класс-декоратор (для хранения состояния) ---
    class CountCalls:
        def __init__(self, func):
            functools.update_wrapper(self, func)
            self.func = func
            self.num_calls = 0

        def __call__(self, *args, **kwargs):
            self.num_calls += 1
            print(f"Вызов {self.num_calls} функции {self.func.__name__}")
            return self.func(*args, **kwargs)

    @CountCalls
    def greet(name):
        print(f"Привет, {name}")

    # Тестируем
    print("--- Test Retry ---")
    try:
        print(unstable_network_call())
    except ConnectionError:
        print("Операция не удалась.")

    print("\n--- Test Class Decorator ---")
    greet("Alex")
    greet("Bob")
    print(f"Всего вызовов: {greet.num_calls}")

# ============================================================================
# 2. ДЕСКРИПТОРЫ (DESCRIPTORS) — ДВИГАТЕЛЬ ORM
# ============================================================================
def descriptors_deep_dive():
    header("2. Дескрипторы: Как работают поля в Django/SQLAlchemy")

    """
    Дескриптор — это объект, который управляет доступом к атрибуту другого объекта.
    Нужно реализовать методы __get__, __set__ или __delete__.
    Это "магия" под капотом @property.
    """

    class IntegerField:
        """Дескриптор, разрешающий хранить только целые числа."""
        
        def __set_name__(self, owner, name):
            # Вызывается автоматически при создании класса (Python 3.6+)
            # owner - класс User, name - имя переменной ("age")
            self.public_name = name
            self.private_name = '_' + name

        def __get__(self, obj, objtype=None):
            # obj - это экземпляр (u), objtype - класс (User)
            if obj is None:
                return self # Если обратились через класс User.age
            return getattr(obj, self.private_name)

        def __set__(self, obj, value):
            print(f"[Descriptor] Установка {self.public_name} = {value}")
            if not isinstance(value, int):
                raise TypeError(f"{self.public_name} должно быть числом")
            if value < 0:
                raise ValueError(f"{self.public_name} не может быть отрицательным")
            setattr(obj, self.private_name, value)

    class User:
        age = IntegerField()  # Дескриптор управляет полем age
        height = IntegerField() # И полем height

        def __init__(self, name, age, height):
            self.name = name
            self.age = age       # Вызовет IntegerField.__set__
            self.height = height # Вызовет IntegerField.__set__

    print("--- Тест Дескриптора ---")
    u = User("Admin", 25, 180)
    print(f"Возраст: {u.age}")
    
    try:
        u.age = "двадцать" # Ошибка валидации
    except TypeError as e:
        print(f"Поймана ошибка: {e}")

# ============================================================================
# 3. МЕТАКЛАССЫ (METACLASSES) — ФАБРИКИ КЛАССОВ
# ============================================================================
def metaclasses_explained():
    header("3. Метаклассы: Классы создают объекты, Метаклассы создают классы")

    """
    По умолчанию в Python классы создает метакласс 'type'.
    Мы можем перехватить этот процесс, чтобы автоматически модифицировать класс
    или регистрировать его (Паттерн 'Registry').
    """

    # Пример: Автоматическая регистрация плагинов
    
    registry = {}

    class PluginMeta(type):
        def __new__(cls, name, bases, attrs):
            print(f"[Meta] Создание класса: {name}")
            
            # 1. Создаем сам класс
            new_class = super().__new__(cls, name, bases, attrs)
            
            # 2. Регистрируем его, если это не базовый класс
            if attrs.get('register', True): 
                 # Простая логика: если имя не BasePlugin, регистрируем
                if name != 'BasePlugin':
                    registry[name] = new_class
            
            return new_class

    class BasePlugin(metaclass=PluginMeta):
        register = False # Флаг для метакласса
        def run(self):
            pass

    # Как только Python читает это определение, срабатывает PluginMeta.__new__
    class AudioPlugin(BasePlugin):
        def run(self):
            return "Playing Audio"

    class VideoPlugin(BasePlugin):
        def run(self):
            return "Playing Video"

    print("\n--- Реестр плагинов (автоматически заполнен) ---")
    print(registry)
    # {'AudioPlugin': <class ...>, 'VideoPlugin': <class ...>}
    
    # Это позволяет добавлять новые плагины, не меняя код основного приложения.

# ============================================================================
# 4. ДИНАМИЧЕСКИЕ АТРИБУТЫ И ИНТРОСПЕКЦИЯ
# ============================================================================
def dynamic_attributes_and_introspection():
    header("4. Динамические атрибуты и Интроспекция")

    """
    Python позволяет перехватывать обращение к несуществующим атрибутам.
    Это используется в RPC-клиентах (вызов удаленных методов как локальных).
    """

    class DynamicConfig:
        def __init__(self, data):
            self._data = data

        def __getattr__(self, item):
            # Вызывается ТОЛЬКО если атрибут не найден обычным способом
            if item in self._data:
                return self._data[item]
            # Можно динамически генерировать логику
            if item.startswith("is_"):
                key = item[3:]
                return key in self._data
            raise AttributeError(f"Config has no attribute '{item}'")

    conf = DynamicConfig({"debug": True, "db_host": "localhost"})
    
    print(f"Debug: {conf.debug}")       # Через __getattr__
    print(f"Is Debug?: {conf.is_debug}") # Динамическая логика
    
    print("\n--- Интроспекция (Inspect) ---")
    
    def example_func(a: int, b: str = "default") -> bool:
        """Docstring."""
        pass
        
    sig = inspect.signature(example_func)
    print(f"Сигнатура функции: {sig}")
    print(f"Параметры: {list(sig.parameters.keys())}")
    
    # Получение исходного кода функции прямо в runtime
    # (работает только если исходник доступен файловой системе)
    try:
        src = inspect.getsource(advanced_decorators)
        print(f"Первая строка исходника advanced_decorators: {src.splitlines()[0]}")
    except OSError:
        print("Исходный код недоступен (например, в интерактивной оболочке)")

# ============================================================================
# 5. MONKEY PATCHING (ОПАСНАЯ МАГИЯ)
# ============================================================================
def monkey_patching_demo():
    header("5. Monkey Patching (Патчинг на лету)")

    """
    Изменение поведения классов или модулей во время выполнения.
    Часто используется в ТЕСТАХ (mocking), но опасно в продакшене.
    """
    
    class Dog:
        def bark(self):
            return "Woof!"

    d = Dog()
    print(f"До патча: {d.bark()}")

    # Патчим класс
    def new_bark(self):
        return "MEOW! (I am a hacked dog)"

    Dog.bark = new_bark # Подменяем метод класса
    
    print(f"После патча: {d.bark()}")
    
    # Важно: это влияет на ВСЕ экземпляры, даже созданные ранее!

# ============================================================================
# MAIN
# ============================================================================
if __name__ == "__main__":
    advanced_decorators()
    descriptors_deep_dive()
    metaclasses_explained()
    dynamic_attributes_and_introspection()
    monkey_patching_demo()

    print("\n[END OF MODULE 3]")
    print("Тим Питерс (автор Zen of Python) сказал про Метаклассы:")
    print("'Метаклассы — это магия, о которой 99% пользователей не стоит беспокоиться.")
    print("Если вы думаете, нужны ли они вам — значит, они вам не нужны.'")
    print("Но теперь ты входишь в тот самый 1%.")