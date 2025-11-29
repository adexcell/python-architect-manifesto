# -*- coding: utf-8 -*-
"""
PYTHON ARCHITECT GUIDE — MODULE 12: SPECIAL OPS
===============================================
Уровень: Senior / Architect
Описание:
1. GraphQL: Схемы, Резолверы и отличие от REST.
2. Kubernetes Operators: Паттерн Controller/Operator на Python.
3. AI Integration: RAG (Vector Search) и Mock LLM.
4. Chat Bots: FSM (Finite State Machine) для Telegram/WhatsApp.
"""

import time
import json
import math
import re
import asyncio
from typing import List, Dict, Any, Callable

def header(text):
    print(f"\n{'='*60}\n[MODULE 12] {text}\n{'='*60}")

# ============================================================================
# 1. GRAPHQL: QUERY LANGUAGE FOR APIs
# ============================================================================
class MockGraphQL:
    """
    Эмуляция работы библиотеки Graphene/Ariadne.
    Суть GraphQL: Клиент запрашивает ТОЛЬКО те поля, которые ему нужны.
    """
    def __init__(self):
        # База данных
        self.users_db = [
            {"id": 1, "name": "Alice", "email": "alice@corp.com", "age": 30},
            {"id": 2, "name": "Bob", "email": "bob@corp.com", "age": 25}
        ]

    def resolve_users(self, fields_requested: List[str]):
        """Резолвер: достает данные и фильтрует поля."""
        print(f"[GraphQL] Resolving users with fields: {fields_requested}")
        
        result = []
        for user in self.users_db:
            # Формируем ответ только из запрошенных полей
            node = {k: user[k] for k in fields_requested if k in user}
            result.append(node)
        return result

    def execute_query(self, query: str):
        # Парсинг запроса (очень упрощенно)
        # query { users { name email } }
        match = re.search(r"users\s*\{(.*?)\}", query)
        if match:
            fields_block = match.group(1)
            fields = [f.strip() for f in fields_block.split() if f.strip()]
            return {"data": {"users": self.resolve_users(fields)}}
        return {"error": "Invalid query"}

def graphql_demo():
    header("1. GraphQL Architecture")
    
    gql = MockGraphQL()
    
    # 1. Запрос Mobile App (нужно только имя)
    query_mobile = "query { users { name } }"
    print(f"Mobile Query: {query_mobile}")
    print(json.dumps(gql.execute_query(query_mobile), indent=2))
    
    # 2. Запрос Web Dashboard (нужно все)
    query_web = "query { users { name email age } }"
    print(f"Web Query: {query_web}")
    print(json.dumps(gql.execute_query(query_web), indent=2))
    
    print("\nИнсайт: В REST нам пришлось бы делать 2 разных эндпоинта")
    print("или отдавать лишние данные на мобилку. GraphQL решает это.")

# ============================================================================
# 2. KUBERNETES OPERATORS (PYTHONIC WAY)
# ============================================================================
def k8s_operator_demo():
    header("2. Kubernetes Operators (Pattern Controller)")
    
    """
    Оператор — это программа, которая следит за Custom Resources в K8s
    и приводит реальность к желаемому состоянию (Reconciliation Loop).
    Самая популярная библиотека: kopf (Kubernetes Operator Pythonic Framework).
    """
    
    # Эмуляция события из Kubernetes API
    # Пользователь применил YAML:
    # kind: MyDatabase
    # spec:
    #   storage: 10Gb
    mock_event = {
        "type": "ADDED",
        "object": {
            "kind": "MyDatabase",
            "metadata": {"name": "prod-db", "namespace": "default"},
            "spec": {"storage": "10Gb", "version": "14"}
        }
    }

    print("Симуляция K8s оператора (библиотека kopf)...")

    # Декоратор (как в kopf)
    def on_create(resource_kind):
        def decorator(func):
            # Регистрируем хендлер (упрощенно)
            if resource_kind == mock_event["object"]["kind"]:
                print(f"[K8s Operator] Detected creation of {resource_kind}")
                func(spec=mock_event["object"]["spec"], name=mock_event["object"]["metadata"]["name"])
            return func
        return decorator

    # --- Логика Оператора ---
    @on_create("MyDatabase")
    def create_fn(spec, name, **kwargs):
        print(f"--> Reconciling Database '{name}'...")
        print(f"--> Provisioning Storage: {spec['storage']}")
        print(f"--> Deploying PostgreSQL version: {spec['version']}")
        print(f"--> [Success] Database '{name}' is ready.")

    print("\nИнсайт: Операторы позволяют расширять K8s.")
    print("Вместо ручного деплоя БД, вы пишете свой ресурс kind: MyDatabase,")
    print("и ваш Python-код сам создает поды, сервисы и вольюмы.")

# ============================================================================
# 3. AI INTEGRATION: RAG (RETRIEVAL AUGMENTED GENERATION)
# ============================================================================
class SimpleVectorStore:
    """
    Простейшая векторная база данных (как Pinecone/Chroma, но на списках).
    Использует косинусное сходство для поиска похожих текстов.
    """
    def __init__(self):
        self.documents = []
        self.vectors = []

    def _mock_embedding(self, text: str) -> List[float]:
        # В реальности тут вызов OpenAI ADA-002.
        # Для демо: делаем "вектор" на основе хешей слов (псевдо-эмбеддинг)
        vec = [0.0] * 3
        if "python" in text.lower(): vec[0] = 1.0
        if "docker" in text.lower(): vec[1] = 1.0
        if "deploy" in text.lower(): vec[2] = 1.0
        return vec

    def add_document(self, text: str):
        self.documents.append(text)
        self.vectors.append(self._mock_embedding(text))

    def search(self, query: str):
        query_vec = self._mock_embedding(query)
        best_score = -1
        best_doc = None
        
        # Cosine Similarity (упрощенно)
        for i, doc_vec in enumerate(self.vectors):
            dot_product = sum(a*b for a, b in zip(query_vec, doc_vec))
            if dot_product > best_score:
                best_score = dot_product
                best_doc = self.documents[i]
        
        return best_doc

class MockLLM:
    """Эмуляция ChatGPT."""
    def generate(self, prompt):
        return f"[GPT Response based on context]: {prompt[-50:]}..."

def ai_rag_demo():
    header("3. AI Integration: RAG Pattern")
    
    # 1. Knowledge Base
    store = SimpleVectorStore()
    store.add_document("Python is a programming language. Use pip to install packages.")
    store.add_document("Docker is a containerization tool. Use Dockerfile to build.")
    
    # 2. User Query
    user_query = "How to package app?"
    print(f"User asks: '{user_query}'")
    
    # 3. Retrieval (Поиск контекста)
    context = store.search(user_query)
    print(f"Found Context: '{context}'")
    
    # 4. Augmentation (Формирование промпта)
    prompt = f"""
    You are a helpful assistant. Answer the question using ONLY the context below.
    Context: {context}
    Question: {user_query}
    """
    
    # 5. Generation
    llm = MockLLM()
    response = llm.generate(prompt)
    print(f"LLM Answer: {response}")

# ============================================================================
# 4. CHAT BOTS: FINITE STATE MACHINE (FSM)
# ============================================================================
class BotFSM:
    """
    Конечный автомат для бота.
    Нельзя писать бота на if/else. Нужны состояния.
    """
    def __init__(self):
        self.state = "START"
        self.data = {}

    def handle_update(self, text: str, user_id: int):
        print(f"[Bot] User {user_id} says: '{text}' | Current State: {self.state}")
        
        if text == "/cancel":
            self.state = "START"
            return "Operation cancelled."

        # Логика переходов
        if self.state == "START":
            if text == "/order":
                self.state = "WAITING_FOR_FOOD"
                return "What do you want to eat?"
            return "Type /order to start."

        elif self.state == "WAITING_FOR_FOOD":
            self.data['food'] = text
            self.state = "WAITING_FOR_ADDRESS"
            return f"Ok, {text}. Where to deliver?"

        elif self.state == "WAITING_FOR_ADDRESS":
            self.data['address'] = text
            # Финализация
            summary = f"Order: {self.data['food']} to {self.data['address']}"
            self.state = "START"
            self.data = {}
            return f"Done! {summary}"
            
        return "Unknown state."

def bot_architecture_demo():
    header("4. Bot Architecture (State Machine)")
    
    """
    Telegram (aiogram) и WhatsApp (Twilio) работают одинаково:
    1. Receive Update (Webhook or Polling).
    2. Get User State from Redis/DB.
    3. Process logic.
    4. Save new State.
    5. Send Response.
    """
    
    bot = BotFSM()
    
    # Эмуляция диалога
    print(f"Bot: {bot.handle_update('/start', 101)}")
    print(f"Bot: {bot.handle_update('/order', 101)}")
    print(f"Bot: {bot.handle_update('Pizza', 101)}")
    print(f"Bot: {bot.handle_update('Wall St, 55', 101)}")
    print(f"Bot: {bot.handle_update('Hello', 101)}") # Сбросилось в START

# ============================================================================
# MAIN
# ============================================================================
if __name__ == "__main__":
    graphql_demo()
    k8s_operator_demo()
    ai_rag_demo()
    bot_architecture_demo()

    print("\n" + "="*60)
    print("MODULE 12 COMPLETE. SPECIAL OPS UNLOCKED.")
    print("="*60)
    print("Советы:")
    print("1. GraphQL: Используй библиотеку 'strawberry' (современная, на типах).")
    print("2. K8s: Используй 'kopf' для простых операторов.")
    print("3. AI: Изучи 'LangChain' — это фреймворк, который делает то, что мы сделали в п.3, но профессионально.")
    print("4. Bots: Используй 'aiogram' для Telegram. И обязательно Redis для FSM.")