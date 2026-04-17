import argparse
from kv_storage import KVStorage


def run():
    parser = argparse.ArgumentParser(description='KV-Storage')

    parser.add_argument('-s', '--set', nargs=2, metavar=('key', 'value'))
    parser.add_argument('-g', '--get', metavar='key')
    parser.add_argument('-d', '--delete', metavar='key')
    parser.add_argument('-c', '--clear', action='store_true')
    parser.add_argument('-l', '--list', action='store_true')
    parser.add_argument('-v', '--values', action='store_true')
    parser.add_argument('-i', '--info', action='store_true')
    parser.add_argument('-f', '--file', default='data/kv_storage.json')

    args = parser.parse_args()
    storage = KVStorage(args.file)

    if args.set:
        key = args.set[0]
        value = args.set[1]
        storage.set(key, value)
        print('Сохранено')
        return

    if args.get:
        result = storage.get(args.get)
        if result is None:
            print('Ключ не найден')
        else:
            print(result)
        return

    if args.delete:
        if storage.delete(args.delete):
            print('Удалено')
        else:
            print('Ключ не найден')
        return

    if args.clear:
        answer = input('Очистить хранилище? (yes/no): ')
        if answer == 'yes':
            storage.clear()
            print('Хранилище очищено')
        else:
            print('Отмена')
        return

    if args.list:
        items = storage.list_keys(args.values)
        for item in items:
            print(item)
        return

    if args.info:
        print('Количество записей:', storage.info())
        return

    parser.print_help()