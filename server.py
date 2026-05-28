import socket
import json
import logging
import os
import threading
from app.kv_storage import KVStorage
import config


def handle_client(conn: socket.socket, addr: tuple,
                  storage: KVStorage) -> None:
    """
    Обрабатывает входящее сетевое соединение, парсит JSON-запрос.

    Args:
        conn: Сокет соединения с клиентом.
        addr: IP, порт клиента.
        storage: Экземпляр KVStorage для выполнения операций.
    """
    try:
        data = conn.recv(config.BUFFER_SIZE).decode('utf-8')
        if not data:
            return

        request = json.loads(data)
        user = request.get('user', {'name': 'Гость'})
        command = request.get('command')

        if command not in config.ALLOWED_COMMANDS:
            response = config.ERROR_UNKNOWN_COMMAND
        elif command == config.CMD_SET:
            response = storage.set_val(
                request['key'], request['value'], user,
                request.get('public', config.DEFAULT_PUBLIC),
                request.get('usage_limit', config.DEFAULT_USAGE_LIMIT),
                request.get('ttl', config.DEFAULT_TTL_SECONDS)
            )
        elif command == config.CMD_GET:
            response = storage.get_val(request['key'], user)
        elif command == config.CMD_LIST:
            response = storage.list_by_prefix(request['key'], user)
        elif command == config.CMD_DELETE:
            response = storage.delete_key(request['key'], user)
        else:
            response = config.ERROR_UNKNOWN_COMMAND

        conn.sendall(json.dumps({"result": response}).encode('utf-8'))
        logging.info(f"клиент {addr}: {command} - успешно")
    except json.JSONDecodeError:
        error_msg = json.dumps({"result": "неверный формат json"})
        conn.sendall(error_msg.encode('utf-8'))
        logging.error(f"клиент {addr}: неверный json")
    except Exception as e:
        logging.error(f"клиент {addr}: ошибка - {e}")
        try:
            error_response = json.dumps(
                {"result": config.ERROR_INTERNAL}
            ).encode('utf-8')
            conn.sendall(error_response)
        except Exception:
            pass


def start_server() -> None:
    """Инициализирует директории и запускает TCP-сервер."""
    os.makedirs(config.DATA_DIR, exist_ok=True)

    db_name = input("введите имя хранилища: ").strip()
    if not db_name:
        db_name = config.DEFAULT_DB_NAME
    storage_path = os.path.join(config.DATA_DIR, f"{db_name}.json")
    storage = KVStorage(storage_path)

    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind((config.SERVER_HOST, config.SERVER_PORT))
    server.listen(config.BACKLOG)

    logging.info(
        f"сервер запущен на {config.SERVER_HOST}:{config.SERVER_PORT}"
    )
    logging.info(f"хранилище: {db_name}")

    try:
        while True:
            conn, addr = server.accept()
            client_thread = threading.Thread(
                target=handle_client,
                args=(conn, addr, storage)
            )
            client_thread.daemon = True
            client_thread.start()
    except KeyboardInterrupt:
        logging.info("сервер завершает работу...")
    finally:
        server.close()


if __name__ == "__main__":
    start_server()
