# -*- coding: utf-8 -*-
"""
PYTHON ARCHITECT GUIDE — MODULE 11: REDIS & KAFKA
=================================================
Уровень: Senior / Architect
Описание: 
1. Redis: Pipelining, Pub/Sub, Atomic Counters.
2. Kafka: Producer, Consumer Groups, Offset Management.
"""

import time
import json
import threading
import queue
import random
from typing import List, Dict

# --- MOCK INFRASTRUCTURE (Чтобы код работал без Docker) ---
# Если у тебя есть реальный Redis/Kafka, код можно легко переключить.

class MockRedis:
    """Эмуляция Redis в памяти процесса."""
    def __init__(self):
        self.store = {}
        self.lock = threading.Lock()
        print("[MockRedis] Initialized in-memory storage.")

    def set(self, key, value, ex=None):
        with self.lock:
            self.store[key] = value
            if ex: print(f"[Redis] SET {key}={value} (TTL={ex}s)")

    def get(self, key):
        with self.lock:
            return self.store.get(key)

    def incr(self, key, amount=1):
        with self.lock:
            val = self.store.get(key, 0)
            val += amount
            self.store[key] = val
            return val

    def pipeline(self):
        return MockRedisPipeline(self)

class MockRedisPipeline:
    def __init__(self, redis_instance):
        self.redis = redis_instance
        self.commands = []

    def set(self, key, value):
        self.commands.append(("set", key, value))

    def execute(self):
        print(f"[Redis Pipeline] Executing {len(self.commands)} commands in batch...")
        with self.redis.lock:
            for cmd, k, v in self.commands:
                if cmd == "set": self.redis.store[k] = v
        return True

# Попытка импорта реальных библиотек
try:
    import redis
    # client = redis.Redis(host='localhost', port=6379)
    # client.ping() 
    # REAL_REDIS_AVAILABLE = True
    REAL_REDIS_AVAILABLE = False # Отключено для демо, включи если есть Docker
except (ImportError, Exception):
    REAL_REDIS_AVAILABLE = False


def header(text):
    print(f"\n{'='*60}\n[MODULE 11] {text}\n{'='*60}")

# ============================================================================
# 1. REDIS: PIPELINING (ОПТИМИЗАЦИЯ СЕТИ)
# ============================================================================
def redis_pipelining_demo():
    header("1. Redis Pipelining (Batching)")

    """
    Проблема: Отправка 1000 команд SET по одной = 1000 сетевых запросов (RTT).
    Решение: Pipeline собирает команды в пачку и отправляет за 1 раз.
    Скорость возрастает в 10-50 раз.
    """
    
    r = redis.Redis() if REAL_REDIS_AVAILABLE else MockRedis()

    start = time.time()
    
    # Использование Pipeline
    pipe = r.pipeline()
    for i in range(10): # Представим, что тут 10000
        pipe.set(f"user:{i}", f"data_{i}")
    
    pipe.execute() # Один сетевой пакет
    
    print(f"Запись завершена за {time.time() - start:.4f} сек.")
    print(f"Проверка user:5 -> {r.get('user:5')}")

# ============================================================================
# 2. REDIS: ATOMIC COUNTERS & RATE LIMITING
# ============================================================================
def redis_atomicity_demo():
    header("2. Redis Atomicity (Счетчики и Rate Limiter)")

    """
    Redis однопоточен. Операция INCR (увеличить на 1) атомарна.
    Даже если 100 серверов одновременно шлют INCR, данные не потеряются.
    Это идеально для подсчета лайков, просмотров и лимитов API.
    """
    
    r = redis.Redis() if REAL_REDIS_AVAILABLE else MockRedis()
    
    # Сценарий: Rate Limiter (Ограничение запросов)
    # Разрешаем 5 запросов в секунду
    
    user_ip = "192.168.1.1"
    current_second = int(time.time())
    key = f"rate_limit:{user_ip}:{current_second}"
    
    def make_request(req_id):
        # INCR возвращает новое значение
        count = r.incr(key)
        
        # Если это первый запрос, ставим TTL (время жизни) 1 секунду
        if count == 1:
            if hasattr(r, 'expire'): r.expire(key, 1) # Только в реальном Redis
        
        if count > 5:
            print(f"[Req {req_id}] 429 Too Many Requests! ({count})")
        else:
            print(f"[Req {req_id}] 200 OK ({count}/5)")

    print("Симуляция бурста запросов...")
    threads = [threading.Thread(target=make_request, args=(i,)) for i in range(8)]
    for t in threads: t.start()
    for t in threads: t.join()

# ============================================================================
# 3. KAFKA: ARCHITECTURE EXPLAINED
# ============================================================================
def kafka_theory():
    header("3. Kafka Architecture: Теория")
    
    print("""
    В отличие от RabbitMQ, Kafka — это не очередь, а LOG (Журнал).
    
    1. TOPIC (Топик): Именованный поток данных (например, "orders").
       Он делится на PARTITIONS (Партиции).
       
    2. PARTITION (Партиция): Упорядоченный лог. 
       - Гарантия порядка событий есть ТОЛЬКО внутри партиции.
       - Сообщения хранятся на диске и не удаляются после прочтения (до Retention limit).
       
    3. CONSUMER GROUP (Группа читателей): Самое важное понятие.
       - Если у вас 3 партиции и 3 консьюмера в группе "billing_service",
         Kafka распределит их поровну: 1 консьюмер на 1 партицию.
       - Это позволяет масштабировать чтение горизонтально.
       
    4. OFFSET (Смещение): Указатель "докуда мы дочитали".
       Хранится в специальном топике __consumer_offsets.
    """)

# ============================================================================
# 4. KAFKA: PRODUCER & CONSUMER (SIMULATION)
# ============================================================================
class MockKafkaBroker:
    """Простая эмуляция Kafka для понимания логики."""
    def __init__(self):
        # Topic -> [Messages]
        self.topics = {"events": []}
        self.lock = threading.Lock()

    def produce(self, topic, value):
        with self.lock:
            offset = len(self.topics[topic])
            self.topics[topic].append(value)
            print(f"[Kafka Broker] Received msg on '{topic}': {value} (Offset {offset})")

    def consume(self, topic, offset):
        with self.lock:
            if offset < len(self.topics[topic]):
                return self.topics[topic][offset]
            return None

def kafka_demo():
    header("4. Kafka Producer & Consumer Pattern")

    broker = MockKafkaBroker()
    
    # --- PRODUCER (Пишет данные) ---
    def producer_job():
        events = ["UserCreated", "EmailSent", "UserLoggedIn", "ItemPurchased"]
        for evt in events:
            time.sleep(0.5)
            # В реальности данные сериализуют в JSON или Avro/Protobuf
            msg = json.dumps({"event": evt, "ts": time.time()})
            broker.produce("events", msg)

    # --- CONSUMER (Читает данные) ---
    def consumer_job(group_id):
        offset = 0 # В реальности offset берется из Zookeeper/Kafka
        print(f"[Consumer-{group_id}] Started listening...")
        
        while offset < 4: # Читаем 4 сообщения
            msg = broker.consume("events", offset)
            if msg:
                data = json.loads(msg)
                print(f"[Consumer-{group_id}] Processing: {data['event']}")
                # Commit offset (мы подтверждаем, что обработали)
                offset += 1 
            else:
                time.sleep(0.5)

    p = threading.Thread(target=producer_job)
    c = threading.Thread(target=consumer_job, args=("Analytics",))
    
    p.start()
    c.start()
    p.join()
    c.join()

# ============================================================================
# 5. REAL KAFKA CODE (TEMPLATE)
# ============================================================================
def real_kafka_code_template():
    header("5. Реальный код для confluent-kafka (Справочник)")
    
    code = r"""
    # Для запуска в продакшене: pip install confluent-kafka
    
    from confluent_kafka import Producer, Consumer
    
    # --- PRODUCER ---
    p = Producer({'bootstrap.servers': 'localhost:9092'})
    
    def delivery_report(err, msg):
        if err: print(f'Message failed: {err}')
        else: print(f'Message delivered to {msg.topic()} [{msg.partition()}]')

    p.produce('mytopic', key='user_1', value='hello', callback=delivery_report)
    p.flush() # Ждем отправки

    # --- CONSUMER ---
    c = Consumer({
        'bootstrap.servers': 'localhost:9092',
        'group.id': 'mygroup', # ВАЖНО: Группа балансировки
        'auto.offset.reset': 'earliest'
    })

    c.subscribe(['mytopic'])

    while True:
        msg = c.poll(1.0)
        if msg is None: continue
        if msg.error():
            print(f"Consumer error: {msg.error()}")
            continue

        print(f"Received message: {msg.value().decode('utf-8')}")
        # c.commit() # Если auto.commit = False
    
    c.close()
    """
    print(code)
    print("\nСовет: Используйте confluent-kafka (основана на C-библиотеке librdkafka).")
    print("Она быстрее и надежнее, чем kafka-python.")

# ============================================================================
# MAIN
# ============================================================================
if __name__ == "__main__":
    redis_pipelining_demo()
    redis_atomicity_demo()
    kafka_theory()
    kafka_demo()
    real_kafka_code_template()

    print("\n[END OF MODULE 11]")
    print("Теперь ты знаешь:")
    print("1. Redis - для быстрого состояния, кешей и счетчиков.")
    print("2. Kafka - для надежной передачи событий между микросервисами.")