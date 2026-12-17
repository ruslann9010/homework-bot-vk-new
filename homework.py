"""Бот-ассистент для проверки статуса домашней работы через API Практикума."""

import logging
import os
import random
import time
from http import HTTPStatus
from typing import Any

import requests
import vk_api  # type: ignore
from dotenv import load_dotenv

from exeptions import APIRequestError, TokensError


load_dotenv()
logger = logging.getLogger(__name__)

PRACTICUM_TOKEN = os.getenv('PRACTICUM_TOKEN')
VK_TOKEN = os.getenv('VK_TOKEN')
VK_USER_ID = os.getenv('VK_USER_ID')

RETRY_PERIOD = 600
ENDPOINT = 'https://practicum.yandex.ru/api/user_api/homework_statuses/'
HEADERS = {'Authorization': f'OAuth {PRACTICUM_TOKEN}'}


HOMEWORK_VERDICTS = {
    'approved': 'Работа проверена: ревьюеру всё понравилось. Ура!',
    'reviewing': 'Работа взята на проверку ревьюером.',
    'rejected': 'Работа проверена: у ревьюера есть замечания.'
}


def check_tokens() -> list[str]:
    """Проверяет наличие обязательных переменных окружения."""
    tokens = (
        ('PRACTICUM_TOKEN', PRACTICUM_TOKEN),
        ('VK_TOKEN', VK_TOKEN),
        ('VK_USER_ID', VK_USER_ID),
    )
    value_tokens = [name for name, value in tokens if not value]
    if value_tokens:
        logger.critical(
            'Отсутствуют обязательные переменные окружения: '
            f'{", ".join(value_tokens)}'
        )
    return value_tokens


def send_message(vk: Any, message: str) -> bool:
    """Отправляет сообщение пользователю в VK."""
    try:
        vk.messages.send(
            user_id=VK_USER_ID,
            message=message,
            random_id=random.randint(0, 100000))
    except Exception as error:
        logger.error(f'Ошибка отправки: {error}')
        return False
    else:
        logger.debug(f'Сообщение {message} отправлено!')
        return True


def get_api_answer(timestamp: int) -> dict[str, Any]:
    """Делает запрос к эндпоинту API и возвращает ответ."""
    params = {'from_date': timestamp}
    try:
        response = requests.get(ENDPOINT, headers=HEADERS, params=params)
    except requests.RequestException as error:
        raise APIRequestError(
            f'Сбой при запросе к эндпоинту {ENDPOINT}: {error}')
    if response.status_code != HTTPStatus.OK:
        raise APIRequestError(
            f'Эндпоинт {ENDPOINT} недоступен.'
            f'Код ответа: {response.status_code}'
        )
    return response.json()


def check_response(response: dict[str, Any]) -> list[dict[str, Any]]:
    """Проверяет ответ API на соответствие ожидаемой структуре."""
    if not isinstance(response, dict):
        raise TypeError('Значение homeworc не является списком')
    if 'homeworks' not in response:
        raise KeyError('В ответе отсутствует ключ "homeworks".')
    homeworc = response['homeworks']
    if not isinstance(homeworc, list):
        raise TypeError('Значение по ключу "homeworks" не является списком.')
    return homeworc


def parse_status(homework: dict[str, Any]) -> str:
    """Извлекает статус домашней работы и формирует сообщение для отправки."""
    if 'homework_name' not in homework:
        raise KeyError('В ответе API отсутствует ключ "homework_name".')
    if 'status' not in homework:
        raise KeyError('В ответе API отсутствует ключ "status".')
    homework_name = homework['homework_name']
    status = homework['status']
    if status not in HOMEWORK_VERDICTS:
        raise ValueError(f'Неожиданный статус домашней работы: {status}')
    verdict = HOMEWORK_VERDICTS[status]
    return f'Изменился статус проверки работы "{homework_name}". {verdict}'


def main():
    """Запускает основной цикл проверки статусов и отправки уведомлений."""
    value_tokens = check_tokens()
    if value_tokens:
        raise TokensError(
            'Отсутствуют обязательные переменные окружения: '
            f'{", ".join(value_tokens)}'
        )

    vk_session = vk_api.VkApi(token=VK_TOKEN)
    vk = vk_session.get_api()
    timestamp = int(time.time())

    last_message = ''
    while True:
        try:
            response = get_api_answer(timestamp)
            homeworks = check_response(response)
            if homeworks:
                message = parse_status(homeworks[0])
            else:
                message = 'В ответе нет новых статусов.'
                logger.debug(message)
        except Exception as error:
            message = f'Сбой в работе программы: {error}'
            logger.error(message)
            if message != last_message and send_message(vk, message):
                last_message = message
        else:
            if message != last_message and send_message(vk, message):
                last_message = message
                timestamp = response.get('current_date', timestamp)
        finally:
            time.sleep(RETRY_PERIOD)


if __name__ == '__main__':
    main()
