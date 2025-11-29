# -*- coding: utf-8 -*-
"""
PYTHON ARCHITECT GUIDE — MODULE 10: SYSTEM DESIGN PATTERNS
==========================================================
Уровень: Senior / Architect
Описание: Circuit Breaker, Caching Strategies (Cache-Aside),
Eventual Consistency simulation, Message Queues (Broker pattern).
"""

import time
import random
import threading
import queue
from functools import wraps
from typing import Dict, Any, Optional

def header(text):
    print(f"\n{'='*60}\n[MODULE 10] {text}\n{'='*60}")

# ============================================================================
# 1. CIRCUIT BREAKER (ПРЕДОХРАНИТЕЛЬ)
# ============================================================================
class CircuitBreakerOpenException(Exception):
    pass

class CircuitBreaker:
    """
    Если внешний сервис (БД, API) начинает падать, Circuit Breaker
    размыкает цепь и мгновенно возвращает ошибку, не нагружая сервис.
    Через timeout он пропускает 1 запрос (Half-Open), чтобы проверить, ожил ли сервис.
    """
    def __init__(self, failure_threshold=3, recovery_timeout=2):
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        
        self.failures = 0
        self.state = "CLOSED" # CLOSED (работает), OPEN (сломан), HALF-OPEN (проверка)
        self.last_failure_time = 0

    def call(self, func, *args, **kwargs):
        if self.state == "OPEN":
            # Проверяем, прошло ли время восстановления
            if time.time() - self.last_failure_time > self.recovery_timeout:
                print("[Circuit] Switching to HALF-OPEN. Trying one request...")
                self.state = "HALF-OPEN"
            else:
                # Мгновенный отказ (Fail Fast)
                raise CircuitBreakerOpenException("Circuit is OPEN. Fail fast.")

        try:
            result = func(*args, **kwargs)
            # Если успех в HALF-OPEN, закрываем цепь
            if self.state == "HALF-OPEN":
                print("[Circuit] Success! Switching back to CLOSED.")
                self.reset()
            return result
        except Exception as e:
            self.record_failure()
            raise e

    def record_failure(self):
        self.failures += 1
        self.last_failure_time = time.time()
        print(f"[Circuit] Failure detected ({self.failures}/{self.failure_threshold})")
        
        if self.failures >= self.failure_threshold:
            self.state = "OPEN"
            print("[Circuit] Threshold reached! STATE -> OPEN")

    def reset(self):
        self.failures = 0
        self.state = "CLOSED"

def circuit_breaker_demo():
    header("1. Circuit Breaker Pattern")
    
    cb = CircuitBreaker(failure_threshold=2, recovery_timeout=2)
    
    def unstable_api():
        # Эмуляция API, который падает
        if random.random() < 0.7:
            raise ConnectionError("Service unavailable")
        return "200 OK"

    print("--- Start Requests ---")
    for i in range(10):
        try:
            time.sleep(0.5)
            res = cb.call(unstable_api)
            print(f"Req {i}: Success")
        except CircuitBreakerOpenException:
            print(f"Req {i}: BLOCKED by Circuit Breaker (Fail Fast)")
        except ConnectionError:
            print(f"Req {i}: API Error")

# ============================================================================
# 2. CACHING STRATEGIES (CACHE-ASIDE)
# ============================================================================
class MockRedis:
    def __init__(self):
        self.store = {}
    def get(self, key): return self.store.get(key)
    def set(self, key, value, ttl=None): self.store[key] = value

class MockDB:
    def get_user(self, user_id):
        print(f"[DB] SELECT * FROM users WHERE id={user_id} (Slow...)")
        time.sleep(0.5) # Имитация задержки БД
        return {"id": user_id, "name": "Architect"}

def cache_aside_pattern():
    header("2. Cache-Aside Pattern (Lazy Loading)")
    
    """
    Самый популярный паттерн.
    1. Приложение идет в Кеш.
    2. Если промах (Miss) -> Идем в БД.
    3. Кладем ответ БД в Кеш.
    4. Возвращаем ответ.
    """
    
    cache = MockRedis()
    db = MockDB()
    
    def get_user_data(user_id):
        # 1. Читаем из кеша
        val = cache.get(user_id)
        if val:
            print("[Cache] HIT! Returning fast.")
            return val
        
        print("[Cache] MISS. Going to DB...")
        # 2. Читаем из БД
        val = db.get_user(user_id)
        
        # 3. Пишем в кеш
        cache.set(user_id, val, ttl=60)
        
        return val

    print("Request 1 (Cold cache):")
    get_user_data(1) # Пойдет в БД
    
    print("\nRequest 2 (Warm cache):")
    get_user_data(1) # Вернет из памяти

# ============================================================================
# 3. MESSAGE QUEUES: PRODUCER / CONSUMER
# ============================================================================
def message_queue_demo():
    header("3. Message Queues (Async Processing)")
    
    """
    RabbitMQ/Celery style.
    Позволяет развязать (decouple) тяжелую обработку от веб-запроса.
    """
    
    # Брокер сообщений
    msg_queue = queue.Queue()
    
    def producer():
        """Веб-сервер, принимающий заказы."""
        for i in range(3):
            task = f"Resize Image #{i}"
            print(f"[Producer] Sending task: {task}")
            msg_queue.put(task)
            time.sleep(0.2)
    
    def consumer(worker_id):
        """Воркер (Celery), обрабатывающий задачи."""
        while True:
            try:
                # Ждем задачу 2 секунды, если нет - выходим
                task = msg_queue.get(timeout=2)
                print(f"[Worker-{worker_id}] Processing: {task}")
                time.sleep(1) # Имитация работы
                msg_queue.task_done()
            except queue.Empty:
                break

    # Запускаем фонового воркера
    worker = threading.Thread(target=consumer, args=(1,))
    worker.start()
    
    # Запускаем продюсера
    producer()
    
    worker.join()
    print("All tasks processed.")

# ============================================================================
# 4. EVENTUAL CONSISTENCY (СОГЛАСОВАННОСТЬ В КОНЕЧНОМ СЧЕТЕ)
# ============================================================================
class DistributedStore:
    """
    Имитация Master-Slave репликации с задержкой (Replication Lag).
    """
    def __init__(self):
        self.master_data = {}
        self.replica_data = {}
        self.replication_delay = 1.0 # 1 секунда лага

    def write_master(self, key, value):
        print(f"[Master] Writing {key}={value}")
        self.master_data[key] = value
        # Асинхронная репликация
        threading.Thread(target=self._replicate, args=(key, value)).start()

    def _replicate(self, key, value):
        time.sleep(self.replication_delay)
        self.replica_data[key] = value
        print(f"\n[Replica] Synced {key}={value}")

    def read_replica(self, key):
        val = self.replica_data.get(key, None)
        print(f"[Replica Read] {key} = {val}")
        return val

def consistency_demo():
    header("4. Eventual Consistency (Replication Lag)")
    
    store = DistributedStore()
    
    # Пользователь обновил профиль
    store.write_master("avatar", "new_image.png")
    
    # И сразу же перезагрузил страницу (читает с реплики)
    print("User reads immediately:")
    store.read_replica("avatar") # Скорее всего None (старые данные)
    
    print("Waiting for replication...")
    time.sleep(1.5)
    
    print("User reads again:")
    store.read_replica("avatar") # Данные появились

# ============================================================================
# MAIN
# ============================================================================
if __name__ == "__main__":
    circuit_breaker_demo()
    cache_aside_pattern()
    message_queue_demo()
    consistency_demo()

    print("\n" + "="*60)
    print("🎉 MISSION COMPLETE. PYTHON ARCHITECT GUIDE FINISHED.")
    print("="*60)
    print("Мы прошли путь от управления памятью (Mod 1) до распределенных систем (Mod 10).")
    print("У тебя есть фундаментальные знания и код для каждого слоя архитектуры.")
    print("Следующий шаг — практика. Построй что-нибудь великое.")