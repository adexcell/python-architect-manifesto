# -*- coding: utf-8 -*-
"""
PYTHON ARCHITECT GUIDE — MODULE 7: NETWORKING & WEB INTERNALS
=============================================================
Уровень: Senior / Architect
Описание: Работа с сокетами, устройство HTTP, реализация WSGI и ASGI с нуля,
опасности сериализации (Pickle).
"""

import socket
import threading
import time
import json
import pickle
import http.client
from io import BytesIO

def header(text):
    print(f"\n{'='*60}\n[MODULE 7] {text}\n{'='*60}")

# ============================================================================
# 1. SOCKETS: НИЗКОУРОВНЕВАЯ СЕТЬ
# ============================================================================
def start_tcp_server(port):
    """Простейший TCP сервер на чистых сокетах."""
    # AF_INET = IPv4, SOCK_STREAM = TCP
    server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    
    # SO_REUSEADDR позволяет перезапустить сервер сразу, не ожидая тайм-аута ОС
    server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    
    server_socket.bind(('127.0.0.1', port))
    server_socket.listen(1) # Слушаем (очередь из 1 соединения)
    # print(f"[Server] Listening on {port}...")

    conn, addr = server_socket.accept() # Блокирующая операция (ждет клиента)
    # print(f"[Server] Connected by {addr}")
    
    data = conn.recv(1024) # Читаем данные (до 1024 байт)
    conn.sendall(b"Server received: " + data) # Эхо-ответ
    
    conn.close()
    server_socket.close()

def socket_demo():
    header("1. Sockets (Основа всего)")
    
    """
    Все веб-фреймворки (Requests, Django, FastAPI) в конечном итоге 
    сводятся к этому коду: socket, connect, send, recv.
    """
    
    PORT = 9999
    
    # Запускаем сервер в отдельном потоке, чтобы не блокировать скрипт
    t = threading.Thread(target=start_tcp_server, args=(PORT,))
    t.start()
    time.sleep(0.1) # Даем серверу время на старт

    # --- Клиент ---
    client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    client_socket.connect(('127.0.0.1', PORT))
    
    message = b"Hello, Kernel!"
    client_socket.sendall(message)
    
    response = client_socket.recv(1024)
    print(f"Client got: {response.decode()}")
    
    client_socket.close()
    t.join()

# ============================================================================
# 2. HTTP UNDER THE HOOD
# ============================================================================
def http_internals():
    header("2. HTTP Протокол (Ручная сборка)")
    
    """
    HTTP - это просто текст, отправленный в сокет.
    Requests скрывает это, но http.client показывает структуру.
    """
    
    conn = http.client.HTTPSConnection("www.python.org")
    
    # Формируем запрос вручную
    # GET / HTTP/1.1
    # Host: www.python.org
    # Accept: */*
    conn.request("GET", "/")
    
    resp = conn.getresponse()
    print(f"Status: {resp.status} {resp.reason}")
    print(f"Headers: {resp.getheaders()[:2]}...") # Первые 2 заголовка
    
    # Чтение тела (первые 50 байт)
    data = resp.read(50)
    print(f"Body start: {data}...")
    conn.close()

# ============================================================================
# 3. WSGI: КАК РАБОТАЮТ DJANGO И FLASK
# ============================================================================
def simple_wsgi_app(environ, start_response):
    """
    Это и есть минимальное WSGI-приложение.
    Django, Flask, Pyramid - все они внутри выглядят так.
    
    :param environ: Словарь с данными запроса (PATH, METHOD, Headers)
    :param start_response: Функция для отправки заголовков
    :return: Итератор с телом ответа (байты)
    """
    # 1. Логика обработки
    path = environ.get('PATH_INFO', '/')
    method = environ.get('REQUEST_METHOD', 'GET')
    
    response_body = f"Hello from WSGI! You requested {path} via {method}".encode('utf-8')
    
    # 2. Отправка заголовков
    status = '200 OK'
    response_headers = [
        ('Content-Type', 'text/plain'),
        ('Content-Length', str(len(response_body)))
    ]
    start_response(status, response_headers)
    
    # 3. Возврат тела (список байтов)
    return [response_body]

def mock_wsgi_server():
    header("3. WSGI (Web Server Gateway Interface)")
    
    """
    Эмуляция того, что делает сервер Gunicorn/uWSGI.
    """
    
    # 1. Подготовка окружения (как будто пришел HTTP запрос)
    environ = {
        'REQUEST_METHOD': 'GET',
        'PATH_INFO': '/api/users',
        'SERVER_PROTOCOL': 'HTTP/1.1',
        'wsgi.version': (1, 0),
    }
    
    print(f"Server: Received request to {environ['PATH_INFO']}")
    
    # 2. Функция обратного вызова (callback) для заголовков
    def start_response(status, headers):
        print(f"Server: Sending Headers -> Status: {status}")
        for k, v in headers:
            print(f"        {k}: {v}")
            
    # 3. Вызов приложения
    response_iter = simple_wsgi_app(environ, start_response)
    
    # 4. Получение тела
    for data in response_iter:
        print(f"Server: Sending Body -> {data.decode()}")

# ============================================================================
# 4. ASGI: КАК РАБОТАЕТ FASTAPI
# ============================================================================
async def simple_asgi_app(scope, receive, send):
    """
    Асинхронный стандарт (ASGI).
    :param scope: Словарь с метаданными (аналог environ)
    :param receive: Асинхронная функция получения сообщений
    :param send: Асинхронная функция отправки сообщений
    """
    assert scope['type'] == 'http'
    
    # Мы можем делать await внутри!
    # await asyncio.sleep(0.1)
    
    # 1. Отправляем начало ответа
    await send({
        'type': 'http.response.start',
        'status': 200,
        'headers': [
            [b'content-type', b'text/plain'],
        ],
    })
    
    # 2. Отправляем тело
    await send({
        'type': 'http.response.body',
        'body': b'Hello from ASGI (Async)!',
    })

def asgi_demo():
    header("4. ASGI (Asynchronous Server Gateway Interface)")
    
    import asyncio
    
    async def mock_asgi_server():
        scope = {'type': 'http', 'path': '/async'}
        
        async def receive():
            return {'type': 'http.request'}
            
        async def send(message):
            if message['type'] == 'http.response.start':
                print(f"ASGI Server: Status {message['status']}")
            elif message['type'] == 'http.response.body':
                print(f"ASGI Server: Body {message['body'].decode()}")
        
        print("ASGI Server: Running app...")
        await simple_asgi_app(scope, receive, send)

    asyncio.run(mock_asgi_server())

# ============================================================================
# 5. СЕРИАЛИЗАЦИЯ И БЕЗОПАСНОСТЬ (PICKLE)
# ============================================================================
def serialization_hazards():
    header("5. Сериализация: Pickle vs JSON")
    
    data = {"user": "admin", "role": "super"}
    
    # --- JSON (Безопасно) ---
    json_data = json.dumps(data)
    print(f"JSON: {json_data}")
    
    # --- Pickle (ОПАСНО!) ---
    # Pickle позволяет сериализовать произвольные Python-объекты.
    # При десериализации (load) он может выполнить ПРОИЗВОЛЬНЫЙ КОД.
    
    class Malicious:
        def __reduce__(self):
            # Эта команда выполнится при загрузке pickle!
            return (print, ("!!! ВЗЛОМ: Pickle выполнил произвольный код !!!",))
            
    # Хакер создает payload
    evil_pickle = pickle.dumps(Malicious())
    
    print("\nЗагружаем данные из ненадежного источника (Pickle)...")
    # Жертва делает load
    pickle.loads(evil_pickle)
    
    print("\nВывод: Никогда не используйте pickle для данных из сети/cookie!")
    print("Используйте JSON, Protocol Buffers или MsgPack.")

# ============================================================================
# MAIN
# ============================================================================
if __name__ == "__main__":
    socket_demo()
    http_internals()
    mock_wsgi_server()
    asgi_demo()
    serialization_hazards()
    
    print("\n" + "="*60)
    print("🎓 ПОЗДРАВЛЯЮ! ТЫ ПРОШЕЛ КУРС PYTHON ARCHITECT.")
    print("="*60)
    print("Ты прошел путь от байтов памяти и C3-линеаризации")
    print("до метаклассов, асинхронности и внутреннего устройства веб-серверов.")
    print("\nТеперь у тебя есть папка с модулями, которая глубже 95% курсов в интернете.")
    print("Используй эти знания мудро. Удачи в коде!")