# -*- coding: utf-8 -*-
"""
PYTHON ARCHITECT GUIDE — MODULE 6: TESTING, TYPING & QUALITY
============================================================
Уровень: Senior / Architect
Описание: Type Hinting (Generics, Protocols), Runtime Checking (Pydantic),
Unit Testing, Mocking strategies (patch, side_effect) и Property-based testing.
"""

import unittest
from unittest.mock import MagicMock, patch, call
from typing import List, Dict, Optional, Union, TypeVar, Generic, NewType, Callable
import sys

# Если pydantic не установлен, эмулируем его для демонстрации
try:
    from pydantic import BaseModel, ValidationError, Field
    HAS_PYDANTIC = True
except ImportError:
    HAS_PYDANTIC = False
    print("Warning: Pydantic не установлен. Часть демо будет пропущена.")
    print("pip install pydantic")

def header(text):
    print(f"\n{'='*60}\n[MODULE 6] {text}\n{'='*60}")

# ============================================================================
# 1. ADVANCED TYPE HINTING (СИСТЕМА ТИПОВ)
# ============================================================================
def advanced_typing_demo():
    header("1. Продвинутая типизация (Generics & NewType)")

    # --- A. Generics (Обобщенные типы) ---
    # Позволяют писать классы/функции, работающие с РАЗНЫМИ типами, 
    # сохраняя строгую типизацию.
    
    T = TypeVar('T') # Объявляем переменную типа

    class Stack(Generic[T]):
        def __init__(self):
            self._items: List[T] = []

        def push(self, item: T) -> None:
            self._items.append(item)

        def pop(self) -> T:
            return self._items.pop()

    # Стек чисел
    stack_int = Stack[int]()
    stack_int.push(10)
    # stack_int.push("str")  # Mypy (статический анализатор) здесь выдаст ошибку!
    
    # Стек строк
    stack_str = Stack[str]()
    stack_str.push("hello")
    
    print(f"Stack Pop: {stack_int.pop()}")

    # --- B. NewType (Защита от логических ошибок) ---
    # UserId и OrderId это просто int, но мы не хотим случайно их перепутать.
    
    UserId = NewType('UserId', int)
    OrderId = NewType('OrderId', int)

    def get_user_orders(user_id: UserId) -> List[OrderId]:
        return [OrderId(1001), OrderId(1002)]

    user_id = UserId(55)
    # get_user_orders(123) # Ошибка статического анализа (123 это int, не UserId)
    orders = get_user_orders(user_id)
    
    print(f"Type-safe ID: {user_id} (Runtime type: {type(user_id)})")

# ============================================================================
# 2. RUNTIME VALIDATION (PYDANTIC)
# ============================================================================
def pydantic_demo():
    header("2. Runtime Validation (Pydantic)")
    
    """
    Стандартный typing (п.1) работает только ДО запуска (в IDE/Mypy).
    Pydantic заставляет типы работать ВО ВРЕМЯ выполнения.
    Это стандарт для API (FastAPI) и парсинга конфигов.
    """
    
    if not HAS_PYDANTIC:
        return

    class UserSchema(BaseModel):
        id: int
        username: str
        email: str
        tags: List[str] = Field(default_factory=list)
        age: Optional[int] = None

    # 1. Успешный парсинг JSON
    raw_data = {
        "id": "123", # Строка автоматически приведется к int
        "username": "architect",
        "email": "arch@example.com",
        "tags": ["senior", "python"]
    }
    
    user = UserSchema(**raw_data)
    print(f"Pydantic User: {user}")
    print(f"ID type: {type(user.id)}") # <class 'int'> (Магия!)

    # 2. Валидация ошибочных данных
    invalid_data = {
        "id": "not-a-number",
        "username": "hacker"
    }
    
    try:
        UserSchema(**invalid_data)
    except ValidationError as e:
        print("\nОжидаемая ошибка валидации:")
        print(e.json(indent=2)) 
        # Вывод покажет, что 'id' не int и 'email' отсутствует

# ============================================================================
# 3. UNIT TESTING & MOCKING (ИЗОЛЯЦИЯ)
# ============================================================================

# --- Тестируемый код (Бизнес-логика) ---
class PaymentGateway:
    def charge(self, amount: float) -> bool:
        # Представим, что тут идет запрос в банк по HTTP
        raise RuntimeError("Network calls in tests are forbidden!")

class PaymentService:
    def __init__(self, gateway: PaymentGateway):
        self.gateway = gateway

    def process_payment(self, amount: float):
        if amount <= 0:
            raise ValueError("Amount must be positive")
        
        response = self.gateway.charge(amount)
        if response:
            return "Success"
        else:
            return "Failed"

# --- Тесты ---
class TestPaymentService(unittest.TestCase):
    
    def test_process_payment_success(self):
        # 1. Создаем Mock (имитацию) внешнего сервиса
        mock_gateway = MagicMock(spec=PaymentGateway)
        
        # 2. Настраиваем поведение: "Когда вызовут charge, верни True"
        mock_gateway.charge.return_value = True
        
        # 3. Инициализируем сервис с моком
        service = PaymentService(mock_gateway)
        
        # 4. Выполняем действие
        result = service.process_payment(100.0)
        
        # 5. Проверяем результат (Assert)
        self.assertEqual(result, "Success")
        
        # 6. Проверяем, что mock был вызван с правильными аргументами
        mock_gateway.charge.assert_called_once_with(100.0)
        print("Test Success: Mock correctly called.")

    def test_process_payment_network_error(self):
        mock_gateway = MagicMock()
        # Настраиваем Mock на выброс исключения (side_effect)
        mock_gateway.charge.side_effect = TimeoutError("Bank is down")
        
        service = PaymentService(mock_gateway)
        
        # Проверяем, что исключение всплывает
        with self.assertRaises(TimeoutError):
            service.process_payment(50.0)
        print("Test Error: Exception correctly propagated.")

    def test_patch_context_manager(self):
        """Демонстрация patch для замены импортов."""
        # Представим, что мы тестируем функцию, использующую os.getcwd
        with patch('os.getcwd') as mock_getcwd:
            mock_getcwd.return_value = '/tmp/fake/dir'
            
            import os
            current_dir = os.getcwd()
            
            self.assertEqual(current_dir, '/tmp/fake/dir')
            print("Test Patch: os.getcwd mocked.")

def mocking_demo():
    header("3. Mocking & Isolation")
    print("Запуск unit-тестов с моками...")
    
    # Запускаем тесты вручную для демонстрации
    suite = unittest.TestLoader().loadTestsFromTestCase(TestPaymentService)
    unittest.TextTestRunner(verbosity=1).run(suite)

# ============================================================================
# 4. PYTEST FEATURES (ТЕОРИЯ И ПРИМЕРЫ)
# ============================================================================
def pytest_concepts():
    header("4. Концепции Pytest (Архитектура тестов)")
    
    """
    Примечание: Этот код нельзя запустить прямо здесь, так как pytest 
    требует своего runner'а. Но это то, как пишут профи.
    
    1. ФИКСТУРЫ (Fixtures):
       Замена setup/teardown. DI для тестов.
       
       @pytest.fixture(scope="module")
       def db_connection():
           conn = connect_db()
           yield conn  # Тесты работают здесь
           conn.close() # Teardown после всех тестов
           
       def test_query(db_connection): # Pytest сам передаст результат фикстуры
           assert db_connection.query("SELECT 1")
           
    2. ПАРАМЕТРИЗАЦИЯ (Parametrization):
       Запуск одного теста с разными данными. Убивает дублирование кода.
       
       @pytest.mark.parametrize("input,expected", [
           (1, 1),
           (2, 4),
           (10, 100),
       ])
       def test_square(input, expected):
           assert input**2 == expected
           
    3. CONFTEST.PY:
       Файл, где хранятся общие фикстуры для всего проекта.
    """
    print("См. комментарии в коде функции pytest_concepts().")
    print("Pytest > Unittest из-за лаконичности и мощных фикстур.")

# ============================================================================
# 5. PROPERTY-BASED TESTING (HYPOTHESIS)
# ============================================================================
def property_testing_info():
    header("5. Property-Based Testing (Hypothesis)")
    
    """
    Вместо того чтобы придумывать примеры (1, 2, 5), мы описываем ПРАВИЛА.
    Библиотека `hypothesis` сама генерирует 1000 примеров, пытаясь сломать код.
    
    Пример (псевдокод):
    
    from hypothesis import given, strategies as st
    
    @given(st.lists(st.integers()))
    def test_sorting_reversibility(some_list):
        # Если отсортировать, а потом перевернуть - это то же самое?
        # Hypothesis найдет краевые случаи (пустой список, список из 0, огромные числа)
        result = sorted(some_list, reverse=True)
        assert len(result) == len(some_list)
    """
    print("Hypothesis находит баги, о которых вы даже не думали (NaN, пустые строки, UTF-8 символы).")

# ============================================================================
# MAIN
# ============================================================================
if __name__ == "__main__":
    advanced_typing_demo()
    pydantic_demo()
    mocking_demo()
    pytest_concepts()
    property_testing_info()

    print("\n[END OF MODULE 6]")
    print("Теперь ты умеешь не только писать код, но и защищать его тестами и типами.")
    print("Следующий шаг - Модуль 7: Сети и Web (Sockets, HTTP, WSGI).")
    print("Готов?")