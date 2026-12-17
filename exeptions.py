"""Пользовательские исключения для бота."""


class BotError(Exception):
    """Базовое исключение для ошибок бота."""


class TokensError(BotError):
    """Отсутствуют обязательные переменные окружения."""


class APIRequestError(BotError):
    """Ошибка при выполнении запроса к эндпоинту API."""
