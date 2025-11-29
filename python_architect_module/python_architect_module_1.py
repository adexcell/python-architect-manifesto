# -*- coding: utf-8 -*-
"""
PYTHON ARCHITECT GUIDE — MODULE 1: CORE INTERNALS & MEMORY
==========================================================
Уровень: Senior / Architect
Описание: Внутреннее устройство CPython, управление памятью, 
оптимизации интерпретатора и фундаментальные механизмы объектов.
"""

import sys
import copy
import dis  # Disassembler - для просмотра байт-кода
import ctypes
import weakref

def header(text):
    print(f"\n{'='*60}\n[MODULE 1] {text}\n{'='*60}")

# ============================================================================
# 1. ОБЪЕКТНАЯ МОДЕЛЬ И ПЕРЕМЕННЫЕ
# ============================================================================
def understanding_variables_as_labels():
    header("1. Переменные как ссылки (Labels)")
    
    """
    В Python переменных "нет" в понимании C++. Есть ИМЕНА (labels), 
    которые ссылаются на ОБЪЕКТЫ в памяти.
    """
    
    # Создаем список. Переменная 'a' ссылается на объект списка по адресу X
    a = [1, 2, 3]
    
    # 'b' теперь ссылается на ТОТ ЖЕ объект по адресу X. Копирования не произошло.
    b = a 
    
    print(f"a: {a}, id(a): {id(a)}")
    print(f"b: {b}, id(b): {id(b)}")
    print(f"a is b: {a is b}")  # True, так как адреса памяти совпадают
    
    # Изменяем объект через ссылку 'a'
    a.append(4)
    print(f"b после изменения a: {b}")  # b тоже изменился!
    
    # Важное отличие присваивания от изменения
    a = [100]  # Теперь 'a' ссылается на НОВЫЙ объект по адресу Y.
    print(f"a переназначена: {a}, id(a): {id(a)}")
    print(f"b осталась старой: {b}, id(b): {id(b)}") # Связь разорвана

# ============================================================================
# 2. ОПТИМИЗАЦИИ CPYTHON: INTERNING
# ============================================================================
def cpython_optimizations():
    header("2. Оптимизации CPython: Интернирование (Interning)")
    
    """
    CPython экономит память, создавая синглтоны для часто используемых объектов.
    """
    
    # 2.1. Small Integer Caching
    # Python кэширует целые числа от -5 до 256. Они создаются при запуске интерпретатора.
    print("--- Small Integers ---")
    x = 256
    y = 256
    print(f"256 is 256: {x is y}")  # True (один и тот же объект в памяти)
    
    x = 257
    y = 257
    # В REPL или скрипте это может быть False, но в современных версиях компилятор
    # может оптимизировать это в одном блоке кода.
    # Если мы создадим их динамически, это будет видно лучше:
    a = int("257")
    b = int("257")
    print(f"257 is 257 (dynamic): {a is b}") # Скорее всего False
    
    # 2.2. String Interning
    # Короткие строки (идентификаторы) тоже интернируются автоматически.
    print("\n--- String Interning ---")
    s1 = "hello_world"
    s2 = "hello_world"
    print(f"Строки-идентификаторы совпадают: {s1 is s2}") # True
    
    # Строки с пробелами или спецсимволами обычно НЕ интернируются автоматически
    s3 = "hello world"
    s4 = "hello world"
    print(f"Строки с пробелами совпадают: {s3 is s4}") # Зависит от реализации, часто False
    
    # Ручное интернирование (sys.intern)
    # Полезно при парсинге огромных текстов/CSV с повторяющимися значениями
    s5 = sys.intern("very long dynamic string created at runtime")
    s6 = sys.intern("very long dynamic string created at runtime")
    print(f"Ручной intern: {s5 is s6}") # True. Экономит память O(1) сравнение.

# ============================================================================
# 3. МУТАБЕЛЬНОСТЬ, ХЕШИРУЕМОСТЬ И КЛЮЧИ DICT
# ============================================================================
def mutability_and_hashing():
    header("3. Мутабельность и Хеширование")
    
    """
    Hashable (Хешируемый) объект — это объект, у которого хеш-значение
    не меняется в течение жизни.
    Ключом словаря (dict key) или элементом множества (set) может быть
    ТОЛЬКО хешируемый объект.
    """
    
    # Неизменяемые (Immutable) -> Обычно Hashable: int, float, str, tuple, frozenset
    # Изменяемые (Mutable) -> Обычно NOT Hashable: list, dict, set
    
    t = (1, 2, 3) # Кортеж - неизменяем
    try:
        print(f"Hash кортежа: {hash(t)}")
        d = {t: "value"}
        print("Кортеж успешно стал ключом словаря")
    except TypeError as e:
        print(e)
        
    l = [1, 2, 3] # Список - изменяем
    try:
        print(f"Hash списка: {hash(l)}")
    except TypeError as e:
        print(f"Ошибка хеширования списка: {e}")
        
    # ЛОВУШКА: Кортеж, содержащий список
    # Сам кортеж неизменяем, но его содержимое - нет.
    t_tricky = (1, 2, [10, 20])
    try:
        hash(t_tricky)
    except TypeError as e:
        print(f"Кортеж с мутабельным элементом не хешируем: {e}")

# ============================================================================
# 4. УПРАВЛЕНИЕ ПАМЯТЬЮ: REF COUNTING & GC
# ============================================================================
def memory_management_details():
    header("4. Управление памятью: Reference Counting")
    
    """
    Главный механизм: Подсчет ссылок (Reference Counting).
    Как только ref_count == 0, память освобождается МГНОВЕННО.
    Вспомогательный: Garbage Collector (GC) - удаляет циклические ссылки.
    """
    
    # sys.getrefcount показывает кол-во ссылок.
    # ВАЖНО: при передаче аргумента в getrefcount создается временная ссылка,
    # поэтому счетчик всегда на 1 больше ожидаемого.
    
    obj = [1, 2, 3, 4, 5]
    print(f"Ref count (initial): {sys.getrefcount(obj) - 1}") # Обычно 1
    
    ref2 = obj
    print(f"Ref count (after assignment): {sys.getrefcount(obj) - 1}") # 2
    
    del ref2
    print(f"Ref count (after del): {sys.getrefcount(obj) - 1}") # 1
    
    # ЦИКЛИЧЕСКИЕ ССЫЛКИ
    print("\n--- Cyclic References ---")
    class Node:
        def __init__(self, name):
            self.name = name
            self.parent = None
            print(f"Node {name} created")
        def __del__(self):
            print(f"Node {self.name} destroyed")
            
    node_a = Node("A")
    node_b = Node("B")
    
    # Создаем цикл
    node_a.parent = node_b
    node_b.parent = node_a
    
    print("Удаляем ссылки из области видимости...")
    del node_a
    del node_b
    # В этот момент счетчики ссылок у объектов НЕ равны 0 (они ссылаются друг на друга).
    # Reference Counting их не удалит.
    # Здесь вступает в игру Garbage Collector (обычно срабатывает автоматически).
    
    print("Принудительный запуск GC...")
    import gc
    n = gc.collect()
    print(f"GC собрал объектов: {n}") # Должен найти и удалить циклический мусор

# ============================================================================
# 5. КОПИРОВАНИЕ: SHALLOW VS DEEP
# ============================================================================
def copy_mechanics():
    header("5. Глубокое и Поверхностное копирование")
    
    original = [[1, 2], [3, 4]]
    
    # 1. Поверхностная копия (Shallow Copy)
    # Создает новый список, но элементы внутри - это ССЫЛКИ на те же объекты.
    shallow = list(original) # или copy.copy(original) или original[:]
    
    shallow[0][0] = 999
    print(f"Original after shallow mod: {original}") 
    # Original изменился! [[999, 2], [3, 4]]
    
    # 2. Глубокая копия (Deep Copy)
    # Рекурсивно копирует всё дерево объектов.
    original = [[1, 2], [3, 4]] # сброс
    deep = copy.deepcopy(original)
    
    deep[0][0] = 888
    print(f"Original after deep mod: {original}")
    # Original не изменился! [[1, 2], [3, 4]]

# ============================================================================
# 6. БАЙТ-КОД (DISASSEMBLY)
# ============================================================================
def bytecode_inspection():
    header("6. Инспекция байт-кода (DIS)")
    
    """
    Python компилирует исходный код в байт-код (.pyc), который исполняется
    виртуальной машиной стекового типа (Python Virtual Machine).
    Модуль `dis` позволяет увидеть эти инструкции.
    """
    
    def my_func(x, y):
        return x + y * 10
    
    print(f"Анализ функции: {my_func.__name__}")
    dis.dis(my_func)
    
    # Пример вывода объяснение:
    # LOAD_FAST (загрузка переменной в стек)
    # LOAD_CONST (загрузка константы 10)
    # BINARY_MULTIPLY (умножение верхних элементов стека)
    # BINARY_ADD (сложение)
    # RETURN_VALUE

# ============================================================================
# 7. WEAK REFERENCES (Слабые ссылки)
# ============================================================================
def weak_references_demo():
    header("7. Слабые ссылки (Weakref)")
    
    """
    Слабая ссылка позволяет ссылаться на объект, НЕ увеличивая его счетчик ссылок.
    Если на объект остаются только слабые ссылки, он удаляется GC.
    Используется для кеширования, чтобы объекты не "застревали" в памяти.
    """
    
    class BigObject:
        pass
        
    obj = BigObject()
    r = weakref.ref(obj) # Создаем слабую ссылку
    
    print(f"Weakref is alive: {r() is obj}") # r() возвращает объект
    
    del obj # Удаляем сильную ссылку
    print("Объект удален")
    
    print(f"Weakref after delete: {r()}") # None, так как объект уничтожен

# ============================================================================
# 8. ЛОВУШКИ АРГУМЕНТОВ ПО УМОЛЧАНИЮ
# ============================================================================
def default_args_trap():
    header("8. Ловушка Default Mutable Arguments")
    
    """
    Аргументы по умолчанию вычисляются ОДИН РАЗ при определении функции,
    а не при каждом вызове.
    """
    
    def append_to(element, target=[]):
        target.append(element)
        return target
        
    print(append_to(1)) # [1]
    print(append_to(2)) # [1, 2] - Ой! Мы ожидали [2], но список тот же самый!
    
    # Правильный паттерн:
    def append_correct(element, target=None):
        if target is None:
            target = []
        target.append(element)
        return target
        
    print(append_correct(1)) # [1]
    print(append_correct(2)) # [2] - Теперь правильно.

# ============================================================================
# MAIN EXECUTION
# ============================================================================
if __name__ == "__main__":
    print("ЗАПУСК МОДУЛЯ 1: CORE INTERNALS")
    
    understanding_variables_as_labels()
    cpython_optimizations()
    mutability_and_hashing()
    memory_management_details()
    copy_mechanics()
    bytecode_inspection()
    weak_references_demo()
    default_args_trap()
    
    print("\n[END OF MODULE 1]")
    print("Теперь изучи код и комментарии. Когда будешь готов, запроси Модуль 2.")