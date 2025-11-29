# -*- coding: utf-8 -*-
"""
PYTHON ARCHITECT GUIDE — MODULE 2: ADVANCED OOP & ARCHITECTURE
==============================================================
Уровень: Senior / Architect
Описание: MRO, C3 Linearization, Миксины, Протоколы, 
оптимизация классов (__slots__) и Dataclasses.
"""

import sys
from abc import ABC, abstractmethod
from typing import Protocol, runtime_checkable
from dataclasses import dataclass, field

def header(text):
    print(f"\n{'='*60}\n[MODULE 2] {text}\n{'='*60}")

# ============================================================================
# 1. МАГИЯ НАСЛЕДОВАНИЯ: MRO и C3 Linearization
# ============================================================================
def mro_deep_dive():
    header("1. MRO (Method Resolution Order) и super()")
    
    """
    Многие думают, что super() вызывает родителя. Это НЕПРАВДА.
    super() вызывает СЛЕДУЮЩИЙ класс в цепочке MRO.
    
    Python использует алгоритм C3 Linearization для построения этой цепочки,
    чтобы решить проблему "Ромбовидного наследования" (Diamond Problem).
    """
    
    class A:
        def speak(self):
            print("A говорит")
            
    class B(A):
        def speak(self):
            print("B говорит -> вызываю super()")
            super().speak() # Кто будет вызван? A? Не всегда.

    class C(A):
        def speak(self):
            print("C говорит -> вызываю super()")
            super().speak()

    # Ромбовидное наследование: D наследуется от B и C, которые наследуются от A
    class D(B, C):
        def speak(self):
            print("D говорит -> вызываю super()")
            super().speak()

    d = D()
    print(f"MRO класса D: {[cls.__name__ for cls in D.mro()]}")
    # Порядок: D -> B -> C -> A -> object
    
    print("\n--- Цепочка вызовов ---")
    d.speak()
    
    # АНАЛИЗ:
    # 1. D вызывает super() -> по MRO следующий B.
    # 2. B вызывает super() -> по MRO (для D!) следующий C.
    # ВНИМАНИЕ: B ничего не знает про C, но super() в B вызывает C.
    # Это называется "Dependency Injection" через наследование.

# ============================================================================
# 2. MIXINS (ПРИМЕСИ)
# ============================================================================
def mixin_pattern():
    header("2. Паттерн Mixin (Примесь)")
    
    """
    Миксин — это класс, который не предназначен для создания экземпляров.
    Он предоставляет только методы для расширения функционала других классов.
    Миксины позволяют избежать глубокой иерархии наследования.
    """
    
    class JsonSerializableMixin:
        """Добавляет метод to_json любому классу."""
        def to_json(self):
            import json
            # self.__dict__ работает только если нет __slots__
            return json.dumps(self.__dict__)

    class LoggerMixin:
        def log(self, message):
            print(f"[LOG] {self.__class__.__name__}: {message}")

    class User(JsonSerializableMixin, LoggerMixin):
        def __init__(self, name, age):
            self.name = name
            self.age = age
            self.log("User создан") # Метод от LoggerMixin

    u = User("Alex", 30)
    print(f"JSON представление: {u.to_json()}") # Метод от JsonSerializableMixin
    
    # Правило хорошего тона: Миксины перечисляются ПЕРВЫМИ в списке родителей.

# ============================================================================
# 3. NOMINAL VS STRUCTURAL TYPING (ABC vs Protocol)
# ============================================================================
def interfaces_comparison():
    header("3. Интерфейсы: ABC vs Protocols")
    
    """
    В Python есть два способа определить интерфейс:
    1. ABC (Abstract Base Classes) -> Nominal Typing (проверка по родству).
    2. Protocol (typing) -> Structural Typing (Duck Typing 2.0).
    """
    
    # --- A. ABC (Классический подход) ---
    class AnimalABC(ABC):
        @abstractmethod
        def voice(self):
            pass
            
    class Dog(AnimalABC):
        def voice(self):
            return "Гав"
            
    # class Cat(AnimalABC): pass # Ошибка TypeError при создании экземпляра: не реализован voice
    
    # --- B. Protocols (Современный подход, Python 3.8+) ---
    # Нам не нужно наследоваться от протокола! Достаточно реализовать его методы.
    
    @runtime_checkable # Позволяет использовать isinstance с протоколами
    class Flyer(Protocol):
        def fly(self) -> None:
            ...
            
    class Bird: # НЕ наследуется от Flyer
        def fly(self):
            print("Птица летит")
            
    class Airplane: # НЕ наследуется от Flyer
        def fly(self):
            print("Самолет летит")
            
    class Fish:
        def swim(self): ...

    def airport(obj: Flyer):
        # Статический анализатор (mypy) пропустит Bird и Airplane, но не Fish.
        # В runtime проверим с помощью isinstance (благодаря @runtime_checkable)
        if isinstance(obj, Flyer):
            obj.fly()
        else:
            print(f"{type(obj).__name__} не умеет летать")

    print("--- Protocol check ---")
    airport(Bird())
    airport(Airplane())
    airport(Fish())

# ============================================================================
# 4. ОПТИМИЗАЦИЯ ПАМЯТИ: __SLOTS__
# ============================================================================
def slots_optimization():
    header("4. __slots__: Экономим память")
    
    """
    По умолчанию Python хранит атрибуты в словаре __dict__.
    Словарь жрет много памяти и имеет оверхед.
    __slots__ говорит интерпретатору: "У этого класса будут ТОЛЬКО эти атрибуты".
    __dict__ не создается.
    """
    
    class RegularClass:
        def __init__(self, x, y):
            self.x = x
            self.y = y

    class SlottedClass:
        __slots__ = ('x', 'y') # Фиксированный список атрибутов
        def __init__(self, x, y):
            self.x = x
            self.y = y

    obj_reg = RegularClass(1, 2)
    obj_slot = SlottedClass(1, 2)
    
    # Проверка наличия __dict__
    print(f"Regular has dict: {hasattr(obj_reg, '__dict__')}") # True
    print(f"Slotted has dict: {hasattr(obj_slot, '__dict__')}") # False
    
    # Попытка добавить новый атрибут
    try:
        obj_slot.z = 3
    except AttributeError as e:
        print(f"Ошибка добавления атрибута в Slotted: {e}")
        
    # Размер в памяти (приблизительно)
    # sys.getsizeof не показывает размер ссылочных объектов глубоко, 
    # но разница в самих структурах очевидна на миллионах объектов.
    print(f"Size of Regular: {sys.getsizeof(obj_reg) + sys.getsizeof(obj_reg.__dict__)} bytes (approx)")
    print(f"Size of Slotted: {sys.getsizeof(obj_slot)} bytes (significant saving)")

# ============================================================================
# 5. DATACLASSES UNDER THE HOOD
# ============================================================================
def dataclasses_internals():
    header("5. Dataclasses: Современные структуры")
    
    """
    Dataclasses - это кодогенератор. Декоратор @dataclass автоматически
    создает методы __init__, __repr__, __eq__ и другие.
    """
    
    @dataclass(order=True) # order=True добавляет __lt__, __le__, __gt__...
    class Person:
        name: str
        age: int = field(default=18, compare=False) # Исключаем age из сравнения
        skills: list = field(default_factory=list) # ВАЖНО: для мутабельных типов нужна фабрика
        
        def __post_init__(self):
            # Вызывается сразу после сгенерированного __init__
            self.is_adult = self.age >= 18

    p1 = Person("Alice", 25)
    p2 = Person("Bob", 30)
    p3 = Person("Alice", 99) # Имя то же, возраст разный

    print(f"Repr: {p1}")
    # Сравнение идет только по name, т.к. age исключен из compare
    print(f"Alice(25) == Alice(99): {p1 == p3}") # True!
    
    # Сортировка работает
    people = [p2, p1]
    print(f"Sorted: {sorted(people)}") # Alice будет первой

# ============================================================================
# 6. ПАТТЕРН SINGLETON (Через __new__)
# ============================================================================
def singleton_via_new():
    header("6. Singleton через переопределение __new__")
    
    """
    __new__ - это статический метод, который создает экземпляр.
    __init__ - инициализирует уже созданный экземпляр.
    Чтобы сделать Singleton, нужно контролировать именно __new__.
    """
    
    class DatabaseConnection:
        _instance = None
        
        def __new__(cls, *args, **kwargs):
            if cls._instance is None:
                print("Создание реального соединения с БД...")
                cls._instance = super().__new__(cls)
            return cls._instance
            
        def __init__(self):
            # Внимание: __init__ вызывается каждый раз при вызове Класса()!
            # Для синглтона логику инициализации лучше выносить или проверять флаг.
            pass

    db1 = DatabaseConnection()
    db2 = DatabaseConnection()
    
    print(f"db1 is db2: {db1 is db2}") # True

# ============================================================================
# MAIN
# ============================================================================
if __name__ == "__main__":
    mro_deep_dive()
    mixin_pattern()
    interfaces_comparison()
    slots_optimization()
    dataclasses_internals()
    singleton_via_new()
    
    print("\n[END OF MODULE 2]")
    print("В следующем модуле мы коснемся 'Черной магии': Метаклассы и Дескрипторы.")