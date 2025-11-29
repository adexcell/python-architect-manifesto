# -*- coding: utf-8 -*-
"""
PYTHON ARCHITECT GUIDE — MODULE 8: DATABASES & PERSISTENCE
==========================================================
Уровень: Senior / Architect
Описание: DB-API 2.0, SQL Injection, Connection Pooling (пул соединений),
паттерн Repository, Unit of Work и проблема N+1.
"""

import sqlite3
import time
import threading
import random
from contextlib import contextmanager
from typing import List, Optional

def header(text):
    print(f"\n{'='*60}\n[MODULE 8] {text}\n{'='*60}")

# ============================================================================
# 1. DB-API 2.0 И SQL INJECTION (БАЗА)
# ============================================================================
def setup_db():
    """Создает тестовую БД в памяти."""
    conn = sqlite3.connect(":memory:")
    cur = conn.cursor()
    cur.execute("CREATE TABLE users (id INTEGER PRIMARY KEY, name TEXT, role TEXT)")
    cur.execute("INSERT INTO users (name, role) VALUES ('Alice', 'admin')")
    cur.execute("INSERT INTO users (name, role) VALUES ('Bob', 'user')")
    conn.commit()
    return conn

def sql_injection_demo():
    header("1. SQL Injection: Почему f-строки убивают")
    
    conn = setup_db()
    cursor = conn.cursor()
    
    user_input = "Alice' OR '1'='1" # Хакерский ввод
    
    print(f"Ввод пользователя: {user_input}")
    
    # --- ПЛОХО (Vulnerable) ---
    # Мы напрямую подставляем строку в запрос.
    query = f"SELECT * FROM users WHERE name = '{user_input}'"
    print(f"\n[BAD] Executing: {query}")
    cursor.execute(query)
    results = cursor.fetchall()
    print(f"Результат (утечка всех данных!): {results}")
    
    # --- ХОРОШО (Safe) ---
    # Используем параметры (Bind Variables). Драйвер сам экранирует данные.
    print("\n[GOOD] Executing with placeholders (?)")
    # В разных драйверах синтаксис разный: %s (psycopg2), ? (sqlite3), :1 (oracle)
    cursor.execute("SELECT * FROM users WHERE name = ?", (user_input,))
    results = cursor.fetchall()
    print(f"Результат (безопасно, ничего не найдено): {results}")
    
    conn.close()

# ============================================================================
# 2. CONNECTION POOLING (ПУЛ СОЕДИНЕНИЙ)
# ============================================================================
class SimpleConnectionPool:
    """
    Создание соединения с БД — дорогая операция (TCP handshake, Auth).
    Пул держит открытые соединения и переиспользует их.
    """
    def __init__(self, size=3):
        self.pool = []
        self.lock = threading.Lock()
        # Инициализируем пул
        for _ in range(size):
            conn = sqlite3.connect(":memory:")
            # Для демо создадим таблицу
            conn.execute("CREATE TABLE log (msg TEXT)")
            self.pool.append(conn)
        print(f"[Pool] Initialized with {size} connections")

    @contextmanager
    def get_connection(self):
        conn = None
        with self.lock:
            if self.pool:
                conn = self.pool.pop()
            else:
                raise RuntimeError("Pool exhausted!") # В реальности тут wait()
        
        print(f"[Pool] Connection leased. Remaining: {len(self.pool)}")
        try:
            yield conn
        finally:
            # Возвращаем соединение в пул
            with self.lock:
                self.pool.append(conn)
            print(f"[Pool] Connection returned. Available: {len(self.pool)}")

def connection_pooling_demo():
    header("2. Connection Pooling (Производительность)")
    
    pool = SimpleConnectionPool(size=2)
    
    def worker(task_id):
        with pool.get_connection() as conn:
            # Эмуляция работы
            time.sleep(random.uniform(0.1, 0.3))
            conn.execute("INSERT INTO log VALUES (?)", (f"Task {task_id}",))
            conn.commit()

    threads = [threading.Thread(target=worker, args=(i,)) for i in range(4)]
    
    print("Запуск 4 потоков на 2 соединениях...")
    for t in threads: t.start()
    for t in threads: t.join()

# ============================================================================
# 3. TRANSACTION MANAGEMENT (ACID & ATOMICITY)
# ============================================================================
def transaction_management_demo():
    header("3. Управление транзакциями (Unit of Work)")
    
    conn = setup_db()
    
    def transfer_money(conn, amount, crash=False):
        print(f"Попытка перевода {amount}...")
        try:
            # Начинаем транзакцию (в sqlite3 она неявная, но мы управляем commit/rollback)
            cur = conn.cursor()
            
            # 1. Снимаем деньги
            cur.execute("UPDATE users SET role = 'debited' WHERE name = 'Alice'")
            
            if crash:
                raise Exception("Сбой в дата-центре!")
            
            # 2. Начисляем деньги
            cur.execute("UPDATE users SET role = 'credited' WHERE name = 'Bob'")
            
            # Если все ок - фиксируем
            conn.commit()
            print("Транзакция успешна (COMMIT)")
            
        except Exception as e:
            conn.rollback()
            print(f"ОШИБКА: {e} -> Откат изменений (ROLLBACK)")

    # Успешный кейс
    transfer_money(conn, 100, crash=False)
    
    # Сбойный кейс
    transfer_money(conn, 100, crash=True)
    
    # Проверка, что данные Alice не повредились
    cur = conn.cursor()
    cur.execute("SELECT name, role FROM users WHERE name = 'Alice'")
    print(f"Alice status: {cur.fetchone()}") # Должна остаться admin/debited (от первого вызова)

# ============================================================================
# 4. PATTERN: REPOSITORY (СЛОИСТАЯ АРХИТЕКТУРА)
# ============================================================================
class UserRepository:
    """
    Репозиторий изолирует бизнес-логику от SQL.
    Бизнес-логика не должна знать про 'SELECT *'.
    """
    def __init__(self, connection):
        self.conn = connection

    def get_by_id(self, user_id: int):
        cur = self.conn.cursor()
        cur.execute("SELECT id, name, role FROM users WHERE id = ?", (user_id,))
        row = cur.fetchone()
        if row:
            return {"id": row[0], "name": row[1], "role": row[2]}
        return None

    def add(self, name: str, role: str):
        cur = self.conn.cursor()
        cur.execute("INSERT INTO users (name, role) VALUES (?, ?)", (name, role))
        self.conn.commit()
        return cur.lastrowid

def repository_pattern_demo():
    header("4. Паттерн Repository")
    
    conn = setup_db()
    repo = UserRepository(conn)
    
    # Бизнес-логика выглядит чисто:
    new_id = repo.add("Charlie", "guest")
    user = repo.get_by_id(new_id)
    
    print(f"User via Repository: {user}")

# ============================================================================
# 5. ПРОБЛЕМА N+1 (УБИЙЦА ПРОИЗВОДИТЕЛЬНОСТИ)
# ============================================================================
def n_plus_one_demo():
    header("5. Проблема N+1 запросов")
    
    """
    Ситуация: У нас есть Авторы и Книги.
    Мы хотим вывести список авторов и их книг.
    """
    conn = sqlite3.connect(":memory:")
    cur = conn.cursor()
    cur.execute("CREATE TABLE authors (id INTEGER, name TEXT)")
    cur.execute("CREATE TABLE books (id INTEGER, author_id INTEGER, title TEXT)")
    
    # Заполняем (5 авторов, у каждого по 2 книги)
    authors = [(i, f"Author {i}") for i in range(5)]
    cur.executemany("INSERT INTO authors VALUES (?, ?)", authors)
    
    books = []
    for i in range(5):
        books.append((i*2, i, f"Book A of {i}"))
        books.append((i*2+1, i, f"Book B of {i}"))
    cur.executemany("INSERT INTO books VALUES (?, ?, ?)", books)
    
    # --- СЦЕНАРИЙ N+1 (Плохо) ---
    print("--- [BAD] N+1 Scenario ---")
    start_ops = 0
    
    # 1 запрос (Get all authors)
    cur.execute("SELECT id, name FROM authors") 
    all_authors = cur.fetchall()
    start_ops += 1
    
    for auth_id, name in all_authors:
        # +N запросов (по одному на каждого автора)
        cur.execute("SELECT title FROM books WHERE author_id = ?", (auth_id,))
        start_ops += 1
        _ = cur.fetchall()
        
    print(f"Всего авторов: {len(all_authors)}")
    print(f"Сделано SQL-запросов: {start_ops} (1 select authors + 5 select books)")
    
    # --- СЦЕНАРИЙ JOIN (Хорошо) ---
    print("\n--- [GOOD] Eager Loading (JOIN) ---")
    start_ops = 0
    
    # 1 запрос вытаскивает ВСЕ данные сразу
    query = """
        SELECT a.name, b.title 
        FROM authors a 
        LEFT JOIN books b ON a.id = b.author_id
    """
    cur.execute(query)
    rows = cur.fetchall()
    start_ops += 1
    
    print(f"Получено строк: {len(rows)}")
    print(f"Сделано SQL-запросов: {start_ops}")

# ============================================================================
# MAIN
# ============================================================================
if __name__ == "__main__":
    sql_injection_demo()
    connection_pooling_demo()
    transaction_management_demo()
    repository_pattern_demo()
    n_plus_one_demo()

    print("\n[END OF MODULE 8]")
    print("Теперь ты понимаешь, что скрывает ORM.")
    print("В реальных проектах (SQLAlchemy/Django) используй 'select_related' (JOIN),")
    print("чтобы избежать проблемы N+1.")