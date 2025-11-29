# -*- coding: utf-8 -*-
"""
PYTHON ARCHITECT GUIDE — MODULE 4: CONCURRENCY & ASYNCIO
========================================================
Уровень: Senior / Architect
Описание: GIL, Threading (потоки), Multiprocessing (процессы),
Asyncio (Event Loop) и сравнение производительности.
"""

import time
import threading
import multiprocessing
import asyncio
import os

def header(text):
    print(f"\n{'='*60}\n[MODULE 4] {text}\n{'='*60}")

# Утилита для замера времени
def measure_time(func):
    def wrapper(*args, **kwargs):
        start = time.perf_counter()
        result = func(*args, **kwargs)
        end = time.perf_counter()
        print(f"Время выполнения: {end - start:.4f} сек")
        return result
    return wrapper

# Тяжелая вычислительная задача (CPU-bound)
def heavy_computation(n):
    count = 0
    for i in range(n):
        count += i * i
    return count

# Задача ввода-вывода (I/O-bound) - имитация сети
def io_task(seconds):
    time.sleep(seconds) # Блокирующая операция
    return f"Slept {seconds}"

# ============================================================================
# 1. ПРОБЛЕМА GIL (GLOBAL INTERPRETER LOCK)
# ============================================================================
@measure_time
def run_sequential_cpu(n, count):
    print(f"--- Последовательный запуск (1 поток) ---")
    for _ in range(count):
        heavy_computation(n)

@measure_time
def run_threaded_cpu(n, count):
    print(f"--- Многопоточный запуск ({count} потоков) ---")
    threads = []
    for _ in range(count):
        t = threading.Thread(target=heavy_computation, args=(n,))
        threads.append(t)
        t.start()
    
    for t in threads:
        t.join()

def gil_demonstration():
    header("1. Демонстрация GIL (CPU-bound задачи)")
    
    """
    GIL разрешает работать с байт-кодом Python только одному потоку одновременно.
    Поэтому Threading НЕ УСКОРЯЕТ вычисления, а даже замедляет их (из-за переключения контекста).
    """
    
    N = 10_000_000
    COUNT = 4 # 4 ядра/задачи
    
    print("Запускаем вычисления...")
    run_sequential_cpu(N, COUNT)
    run_threaded_cpu(N, COUNT)
    
    print("\nВЫВОД: Потоки не дали прироста скорости (время почти одинаковое). Это GIL.")

# ============================================================================
# 2. MULTIPROCESSING (ОБХОД GIL)
# ============================================================================
@measure_time
def run_multiprocess_cpu(n, count):
    print(f"--- Мультипроцессный запуск ({count} процессов) ---")
    # Каждый процесс запускает свой экземпляр интерпретатора Python.
    # У каждого процесса СВОЯ память и СВОЙ GIL.
    processes = []
    for _ in range(count):
        p = multiprocessing.Process(target=heavy_computation, args=(n,))
        processes.append(p)
        p.start()
        
    for p in processes:
        p.join()

def multiprocessing_demo():
    header("2. Multiprocessing: Истинный параллелизм")
    
    N = 10_000_000
    COUNT = 4
    
    # Внимание: создание процессов "тяжелее", чем потоков.
    # Но для тяжелых вычислений выигрыш перекрывает издержки.
    run_multiprocess_cpu(N, COUNT)
    
    print("\nВЫВОД: Процессы работают параллельно на разных ядрах CPU.")

# ============================================================================
# 3. THREADING ДЛЯ I/O ЗАДАЧ
# ============================================================================
@measure_time
def run_threaded_io(count):
    print(f"--- Threading для I/O ({count} потоков) ---")
    threads = []
    for _ in range(count):
        t = threading.Thread(target=io_task, args=(1,)) # Спим 1 сек
        threads.append(t)
        t.start()
    for t in threads:
        t.join()

def threading_io_demo():
    header("3. Threading полезен для I/O")
    
    """
    Когда поток ждет ввода-вывода (сеть, диск, sleep), он ОТПУСКАЕТ GIL.
    В это время другой поток может работать.
    """
    
    COUNT = 4
    # Если бы запускали последовательно, заняло бы 4 секунды.
    run_threaded_io(COUNT) # Займет ~1 сек
    
    print("\nВЫВОД: Для сети/диска потоки работают отлично.")

# ============================================================================
# 4. ASYNCIO (EVENT LOOP)
# ============================================================================

# Асинхронная корутина (coroutine)
async def async_io_task(name, seconds):
    print(f"[{name}] Start sleeping...")
    # await передает управление обратно в Event Loop.
    # Это НЕ блокирует поток.
    await asyncio.sleep(seconds) 
    print(f"[{name}] Wake up!")
    return f"{name} done"

async def main_async():
    print("--- Asyncio Start ---")
    start = time.perf_counter()
    
    # Создаем задачи
    # asyncio.gather запускает их конкурентно
    task1 = async_io_task("Task 1", 1)
    task2 = async_io_task("Task 2", 1)
    task3 = async_io_task("Task 3", 1)
    
    results = await asyncio.gather(task1, task2, task3)
    
    end = time.perf_counter()
    print(f"Asyncio заняло: {end - start:.4f} сек")

def asyncio_demo():
    header("4. Asyncio: Кооперативная многозадачность")
    
    """
    Asyncio работает в ОДНОМ потоке.
    Здесь нет переключения контекста ОС (как в threading).
    Переключение происходит только в точках `await`.
    Это позволяет держать 10 000+ соединений (C10k problem).
    """
    
    asyncio.run(main_async())

# ============================================================================
# 5. ГЛАВНАЯ ОШИБКА ASYNCIO (BLOCKING THE LOOP)
# ============================================================================
async def bad_coroutine():
    print("Bad coroutine start")
    # ОШИБКА! time.sleep блокирует ВЕСЬ поток.
    # Event Loop останавливается. Никто больше не работает.
    time.sleep(2) 
    print("Bad coroutine end")

async def good_coroutine():
    print("Good coroutine trying to run...")
    await asyncio.sleep(0.1)
    print("Good coroutine finished")

async def blocking_demo_main():
    # Запускаем плохую и хорошую задачи одновременно
    await asyncio.gather(bad_coroutine(), good_coroutine())

def blocking_loop_demo():
    header("5. Ошибка: Блокировка Event Loop")
    print("Внимание! 'Good coroutine' не запустится, пока 'Bad' спит,")
    print("потому что time.sleep заблокировал единственный поток.")
    
    start = time.perf_counter()
    asyncio.run(blocking_demo_main())
    end = time.perf_counter()
    print(f"Время: {end - start:.4f} сек")

# ============================================================================
# 6. RACE CONDITIONS (ГОНКА ДАННЫХ)
# ============================================================================
shared_counter = 0
lock = threading.Lock()

def increment_unsafe():
    global shared_counter
    for _ in range(100000):
        # Операция += не атомарна!
        # Она состоит из: read, add, write.
        # Поток может быть прерван посередине.
        shared_counter += 1

def increment_safe():
    global shared_counter
    for _ in range(100000):
        with lock: # Захват мьютекса
            shared_counter += 1

def race_condition_demo():
    header("6. Race Condition (Гонка данных)")
    
    global shared_counter
    
    # 1. Unsafe
    shared_counter = 0
    t1 = threading.Thread(target=increment_unsafe)
    t2 = threading.Thread(target=increment_unsafe)
    t1.start(); t2.start()
    t1.join(); t2.join()
    print(f"Unsafe result (expected 200000): {shared_counter}")
    # Скорее всего будет меньше 200000
    
    # 2. Safe
    shared_counter = 0
    t1 = threading.Thread(target=increment_safe)
    t2 = threading.Thread(target=increment_safe)
    t1.start(); t2.start()
    t1.join(); t2.join()
    print(f"Safe result (expected 200000): {shared_counter}")

# ============================================================================
# MAIN
# ============================================================================
if __name__ == "__main__":
    # Для multiprocessing под Windows необходима конструкция if __name__ == "__main__"
    
    gil_demonstration()     # Почему потоки плохи для вычислений
    multiprocessing_demo()  # Решение для вычислений
    threading_io_demo()     # Где потоки хороши
    asyncio_demo()          # Современный подход к I/O
    blocking_loop_demo()    # Главная ловушка новичка
    race_condition_demo()   # Безопасность данных
    
    print("\n[END OF MODULE 4]")
    print("Запомни мантру:")
    print("1. CPU-bound (математика, ML, обработка фото) -> Multiprocessing")
    print("2. I/O-bound (сеть, базы данных, много запросов) -> Asyncio")
    print("3. Простые скрипты / старые либы -> Threading")