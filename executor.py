import argparse, socket, json

def send_to_server(payload):
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.connect(('127.0.0.1', 9999))
        sock.send(json.dumps(payload).encode('utf-8'))
        data = sock.recv(4096).decode('utf-8')
        return json.loads(data).get('result')
    except ConnectionRefusedError:
        return "ошибка: сервер не запущен"
    except json.JSONDecodeError:
        return f"ошибка: неверный ответ от сервера"

def run():
    parser = argparse.ArgumentParser(
        description="KV Storage Client with ABAC",
    )

    parser.add_argument('-s', '--set', nargs=2, metavar=('key', 'val'),
                        help='сохранить ключ-значение')
    parser.add_argument('-g', '--get', metavar='key',
                        help='получить значение по ключу')
    parser.add_argument('-l', '--list', action='store_true',
                        help='список всех доступных ключей')
    parser.add_argument('-p', '--prefix', metavar='prefix',
                        help='поиск ключей по префиксу (работает с --list)')
    parser.add_argument('-d', '--delete', metavar='key',
                        help='удалить ключ (только владелец)')

    parser.add_argument('--user', default='Guest',
                        help='имя пользователя (по умолчанию: Guest)')
    parser.add_argument('--private', action='store_true',
                        help='сделать ключ приватным (только для владельца)')

    args = parser.parse_args()

    if not (args.set or args.get or args.list or args.delete):
        parser.print_help()
        print("\nошибка: укажите хотя бы одну команду (--set, --get, --list или --delete)")
        return

    if args.set:
        res = send_to_server({
            'cmd': 'set',
            'key': args.set[0],
            'val': args.set[1],
            'user': args.user,
            'pub': not args.private
        })
        print(f"[SET] {res}")

    if args.get:
        res = send_to_server({
            'cmd': 'get',
            'key': args.get,
            'user': args.user
        })
        print(f"[GET] {args.get} = {res}")

    if args.list:
        payload = {
            'cmd': 'list',
            'user': args.user
        }
        if args.prefix:
            payload['prefix'] = args.prefix
            print(f"[LIST] поиск ключей с префиксом '{args.prefix}':")
        else:
            print("[LIST] все доступные ключи:")

        res = send_to_server(payload)
        print(f"  {res}")

    if args.delete:
        res = send_to_server({
            'cmd': 'delete',
            'key': args.delete,
            'user': args.user
        })
        print(f"[DELETE] {res}")

if __name__ == "__main__":
    run()