import logging
import os

SERVER_HOST = '127.0.0.1'
SERVER_PORT = 9999
BUFFER_SIZE = 4096
BACKLOG = 5

DATA_DIR = "data"
DEFAULT_DB_NAME = "default"

LOG_FILE = "server.log"
LOG_FORMAT = "%(asctime)s - [%(levelname)s] - %(name)s - %(message)s"
LOG_LEVEL = logging.INFO

DEFAULT_PUBLIC = True
DEFAULT_USAGE_LIMIT = None
DEFAULT_TTL_SECONDS = None

CMD_SET = 'SET'
CMD_GET = 'GET'
CMD_DELETE = 'DELETE'
CMD_LIST = 'LIST'

ALLOWED_COMMANDS = {CMD_SET, CMD_GET, CMD_DELETE, CMD_LIST}

ERROR_KEY_NOT_FOUND = "ключ не найден"
ERROR_ACCESS_DENIED = "ошибка: доступ запрещён или лимит исчерпан"
ERROR_OWNER_ONLY = "ошибка: доступ запрещён (только владелец)"
ERROR_INTERNAL = "внутренняя ошибка сервера"
ERROR_UNKNOWN_COMMAND = "неизвестная команда"

CONNECTION_TIMEOUT = 30
SAVE_TIMEOUT = 5