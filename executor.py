import argparse
from kv_storage import KVStorage


def run():
    parser = argparse.ArgumentParser(description='KV-Storage')

    parser.add_argument('-s', '--set', nargs='+', metavar=('key value'))
    parser.add_argument('-g', '--get', nargs='+', metavar='key')

    parser.add_argument('-d', '--delete', metavar='key')
    parser.add_argument('-c', '--clear', action='store_true')
    parser.add_argument('-l', '--list', action='store_true')
    parser.add_argument('-v', '--values', action='store_true')
    parser.add_argument('-i', '--info', action='store_true')
    parser.add_argument('-f', '--file', default='data/kv_storage.json')

    args = parser.parse_args()
    storage = KVStorage(args.file)

    if args.set:
        if len(args.set) % 2 != 0:
            print("ошибка: аргументы для --set должны идти парами (ключ значение)")
            return
        storage.set_many(args.set)
        print(f'сохранено записей: {len(args.set) // 2}')
        return

    if args.get:
        results = storage.get_many(args.get)
        if not results:
            print('ключи не найдены')
        else:
            for key in args.get:
                if key in results:
                    if args.values:
                        print(f'{key} = {results[key]}')
                    else:
                        print(results[key])
                else:
                    print(f'{key}: Не найден')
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
            print('отмена')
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