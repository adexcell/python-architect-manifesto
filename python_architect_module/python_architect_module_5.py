# -*- coding: utf-8 -*-
"""
PYTHON ARCHITECT GUIDE — MODULE 5: STANDARD LIBRARY GEMS
======================================================
Уровень: Senior / Architect
Описание: Collections, Itertools, Functools, Heapq, Bisect.
Инструменты для оптимизации алгоритмов и структур данных без pip install.
"""

import time
import collections
import itertools
import functools
import heapq
import bisect
import contextlib
import os
from pathlib import Path

def header(text):
    print(f"\n{'='*60}\n[MODULE 5] {text}\n{'='*60}")

# ============================================================================
# 1. COLLECTIONS: ВЫХОДИМ ЗА РАМКИ LIST И DICT
# ============================================================================
def collections_gems():
    header("1. Collections: Deque, ChainMap, Counter")

    # --- A. Deque (Двусторонняя очередь) ---
    # List: вставка/удаление в начале O(n) (сдвиг памяти)
    # Deque: вставка/удаление в начале/конце O(1) (связный список блоков)
    
    dq = collections.deque([1, 2, 3], maxlen=5) # Кольцевой буфер!
    dq.append(4); dq.append(5); dq.append(6)
    print(f"Deque (maxlen=5): {dq}") 
    # [2, 3, 4, 5, 6] -> 1 вытеснилась автоматически. Идеально для логов.
    
    dq.appendleft(99) # O(1)
    print(f"Append Left: {dq}")

    # --- B. ChainMap (Слияние словарей без копирования) ---
    # Полезно для конфигов: (CLI args > Env Vars > Defaults)
    
    defaults = {"theme": "dark", "port": 8080}
    env_vars = {"port": 9000} # Переопределяет порт
    cli_args = {} # Пусто
    
    # ChainMap ищет ключ последовательно в каждом словаре
    config = collections.ChainMap(cli_args, env_vars, defaults)
    
    print(f"Config Port: {config['port']}") # 9000 (из env_vars)
    print(f"Config Theme: {config['theme']}") # dark (из defaults)
    
    # Изменения пишутся только в ПЕРВЫЙ словарь (cli_args)
    config["debug"] = True
    print(f"CLI Args changed: {cli_args}") 

# ============================================================================
# 2. ITERTOOLS: ЭКОНОМИЯ ПАМЯТИ
# ============================================================================
def itertools_magic():
    header("2. Itertools: Ленивые вычисления")

    # --- A. Islice (Срез итератора без загрузки в память) ---
    # Представьте, что это генератор на 1 ТБ данных
    gen = (x**2 for x in range(1_000_000))
    
    # gen[100:105] - ОШИБКА, генераторы не поддерживают индексы
    # list(gen)[100:105] - ПЛОХО, загрузит миллион чисел в память
    
    slice_gen = itertools.islice(gen, 100, 105)
    print(f"Islice result: {list(slice_gen)}") # Загрузил только 5 чисел

    # --- B. Groupby (Группировка данных) ---
    # ВАЖНО: Данные должны быть предварительно отсортированы!
    data = [
        {"role": "admin", "user": "alice"},
        {"role": "admin", "user": "bob"},
        {"role": "user", "user": "charlie"},
    ]
    
    print("\nГруппировка по ролям:")
    for key, group in itertools.groupby(data, key=lambda x: x["role"]):
        print(f"Role: {key}, Users: {list(group)}")

    # --- C. Cycle & Chain ---
    colors = itertools.cycle(["red", "green"]) # Бесконечный повтор
    limited = itertools.islice(colors, 5)
    print(f"Cycle: {list(limited)}")
    
    merged = itertools.chain([1, 2], [3, 4]) # O(1) слияние итераторов
    print(f"Chain: {list(merged)}")

# ============================================================================
# 3. FUNCTOOLS: ФУНКЦИОНАЛЬНАЯ МОЩЬ
# ============================================================================
def functools_power():
    header("3. Functools: LRU Cache и Partial")

    # --- A. lru_cache (Мемоизация) ---
    # Превращает O(2^n) в O(n) для рекурсии
    
    @functools.lru_cache(maxsize=None)
    def fib(n):
        if n < 2: return n
        return fib(n-1) + fib(n-2)

    start = time.perf_counter()
    print(f"Fib(35): {fib(35)}")
    print(f"Время с кэшем: {time.perf_counter() - start:.6f} сек")
    print(f"Stat: {fib.cache_info()}")

    # --- B. Partial (Замораживание аргументов) ---
    def power(base, exponent):
        return base ** exponent
    
    square = functools.partial(power, exponent=2)
    cube = functools.partial(power, exponent=3)
    
    print(f"Square(5): {square(5)}")
    print(f"Cube(5): {cube(5)}")

    # --- C. Single Dispatch (Перегрузка функций) ---
    @functools.singledispatch
    def process(obj):
        print(f"Generic process: {obj}")

    @process.register(int)
    def _(obj):
        print(f"Processing Integer: {obj * 2}")

    @process.register(list)
    def _(obj):
        print(f"Processing List: len={len(obj)}")

    process("hello") # Generic
    process(10)      # Int implementation
    process([1, 2])  # List implementation

# ============================================================================
# 4. HEAPQ & BISECT: АЛГОРИТМЫ
# ============================================================================
def algorithmic_tools():
    header("4. Heapq & Bisect: Алгоритмические примитивы")

    # --- A. Heapq (Priority Queue / Min-Heap) ---
    # Позволяет всегда иметь доступ к минимальному элементу за O(1)
    # Вставка/Удаление за O(log n)
    
    tasks = []
    # (priority, task_name)
    heapq.heappush(tasks, (3, "Write docs"))
    heapq.heappush(tasks, (1, "Fix critical bug"))
    heapq.heappush(tasks, (2, "Refactor code"))
    
    print("Выполнение задач по приоритету:")
    while tasks:
        priority, task = heapq.heappop(tasks)
        print(f"Doing: {task} (prio {priority})")

    # Top-K элементов (очень эффективно для больших списков)
    nums = [5, 1, 8, 3, 2, 9, 10]
    print(f"3 Largest: {heapq.nlargest(3, nums)}")

    # --- B. Bisect (Binary Search) ---
    # Работает только с ОТСОРТИРОВАННЫМИ списками. O(log n)
    
    sorted_data = [10, 20, 30, 40, 50]
    position = bisect.bisect_left(sorted_data, 25)
    print(f"\nКуда вставить 25? Индекс: {position}")
    
    # Вставка с сохранением сортировки
    bisect.insort(sorted_data, 25)
    print(f"После вставки: {sorted_data}")

# ============================================================================
# 5. CONTEXTLIB: УПРАВЛЕНИЕ РЕСУРСАМИ
# ============================================================================
def contextlib_tricks():
    header("5. Contextlib: ExitStack и Suppress")

    # --- A. Suppress (Игнорирование ошибок) ---
    # Замена try-except pass
    with contextlib.suppress(FileNotFoundError):
        os.remove("non_existent_file.txt")
    print("Файл не найден, но мы не упали (Suppress сработал).")

    # --- B. ExitStack (Динамическое кол-во контекстных менеджеров) ---
    # Как открыть N файлов одновременно, если N неизвестно заранее?
    
    filenames = ["temp1.txt", "temp2.txt"]
    # Создадим файлы для теста
    for f in filenames: 
        with open(f, "w") as x: x.write("test")

    print("\nОткрываем переменное кол-во файлов:")
    with contextlib.ExitStack() as stack:
        files = [stack.enter_context(open(f)) for f in filenames]
        # Все файлы открыты здесь
        for f in files:
            print(f"Read {f.name}: {f.read()}")
    
    # Все файлы закрыты автоматически здесь
    
    # Чистка
    with contextlib.suppress(OSError):
        for f in filenames: os.remove(f)

# ============================================================================
# MAIN
# ============================================================================
if __name__ == "__main__":
    collections_gems()
    itertools_magic()
    functools_power()
    algorithmic_tools()
    contextlib_tricks()

    print("\n[END OF MODULE 5]")
    print("Эти модули — твое секретное оружие.")
    print("Используй deque вместо list для очередей.")
    print("Используй bisect вместо sort() для поддержания порядка.")
    print("Используй lru_cache везде, где есть повторяющиеся вычисления.")