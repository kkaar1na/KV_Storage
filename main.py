import argparse
import socket
import json
import config


def recv_all(sock: socket.socket, buffer_size: int = 4096) -> bytes:
    """Считывает все байты из сокета до его закрытия или окончания буфера.

    Args:
        sock: Сокет соединения.
        buffer_size: Размер буфера для чтения.

    Returns:
        Собранные байты.
    """
    chunks = []
    while True:
        chunk = sock.recv(buffer_size)
        if not chunk:
            break
        chunks.append(chunk)
        if len(chunk) < buffer_size:
            break
    return b''.join(chunks)


def send_request(request: dict) -> any:
    """Выполняет подключение к серверу, отправляет JSON-запрос.

    Args:
        request: Словарь-запрос (содержит команду, ключ, user и т.д.).

    Returns:
        Десериализованный ответ сервера или сообщение об ошибке.
    """
    try:
        with socket.create_connection(
            (config.SERVER_HOST, config.SERVER_PORT)
        ) as sock:
            sock.sendall(json.dumps(request).encode('utf-8'))
            response_data = recv_all(
                sock, config.BUFFER_SIZE
            ).decode('utf-8')
            if not response_data:
                return "пустой ответ от сервера"
            return json.loads(response_data).get(
                "result", "неверный формат ответа"
            )
    except json.JSONDecodeError:
        return "ошибка: сервер вернул неверный JSON"
    except ConnectionRefusedError:
        return "ошибка: сервер не запущен"
    except Exception as e:
        return f"ошибка: {str(e)}"


def main() -> None:
    """Парсит аргументы командной строки и отправляет RPC-запрос."""
    parser = argparse.ArgumentParser(
        description="Клиент для работы с ключ-значение хранилищем"
    )
    parser.add_argument(
        "--set", nargs=2, metavar=('КЛЮЧ', 'ЗНАЧЕНИЕ'),
        help="сохранить значение по ключу"
    )
    parser.add_argument(
        "--get", metavar='КЛЮЧ',
        help="получить значение по ключу"
    )
    parser.add_argument(
        "--delete", metavar='КЛЮЧ',
        help="удалить ключ"
    )
    parser.add_argument(
        "--list", metavar='ПРЕФИКС',
        help="найти все ключи по префиксу"
    )
    parser.add_argument(
        "--user", default="Гость",
        help="имя пользователя (по умолчанию: Гость)"
    )
    parser.add_argument(
        "--private", action="store_false", dest="public", default=True,
        help="сделать ключ приватным (только для владельца)"
    )
    parser.add_argument(
        "--limit", type=int,
        help="лимит количества чтений"
    )
    parser.add_argument(
        "--ttl", type=int,
        help="время жизни ключа в секундах"
    )

    args = parser.parse_args()
    user_info = {"name": args.user}

    if args.set:
        req = {
            "command": config.CMD_SET,
            "key": args.set[0],
            "value": args.set[1],
            "user": user_info,
            "public": args.public,
            "usage_limit": args.limit,
            "ttl": args.ttl
        }
        result = send_request(req)
        print(f"[SET] {result}")

    elif args.get:
        req = {
            "command": config.CMD_GET,
            "key": args.get,
            "user": user_info
        }
        result = send_request(req)
        print(f"[GET] ключ '{args.get}' = {result}")

    elif args.list:
        req = {
            "command": config.CMD_LIST,
            "key": args.list,
            "user": user_info
        }
        result = send_request(req)
        print(
            f"[LIST] Результаты для префикса '{args.list}': {result}"
        )

    elif args.delete:
        req = {
            "command": config.CMD_DELETE,
            "key": args.delete,
            "user": user_info
        }
        result = send_request(req)
        print(f"[DELETE] {result}")

    else:
        parser.print_help()


if __name__ == "__main__":
    main()
