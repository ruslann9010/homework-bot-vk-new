"""Бот-ассистент для проверки статуса домашней работы через API Практикума."""
from dotenv import load_dotenv
import time
from http import HTTPStatus
import random

import logging
import requests
import os

import vk_api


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


def check_tokens():
    """Проверяет наличие обязательных переменных окружения."""
    message = "Отсутствуют обязательные переменные окружения:"
    for value in [PRACTICUM_TOKEN, VK_TOKEN, VK_USER_ID]:
        if not value:
            logger.critical(message)
            raise ValueError(message)


def send_message(vk, message):
    """Отправляет сообщение пользователю в VK."""
    try:
        vk.messages.send(
            user_id=VK_USER_ID,
            message=message,
            random_id=random.randint(0, 100000))
        logger.debug(f'Сообщение {message} отправлено!')
        return True
    except Exception as ex:
        logger.error(f'Ошибка отправки: {ex}')
        return False


def get_api_answer(timestamp):
    """Делает запрос к эндпоинту API и возвращает ответ."""
    params = {'from_date': timestamp}
    try:
        response = requests.get(ENDPOINT, headers=HEADERS, params=params)
    except requests.RequestException as error:
        raise ConnectionError(
            f'Сбой при запросе к эндпоинту {ENDPOINT}: {error}')
    if response.status_code != HTTPStatus.OK:
        raise RuntimeError(
            f'Эндпоинт {ENDPOINT} недоступен.'
            f'Код ответа: {response.status_code}'
        )
    return response.json()


def check_response(response):
    """Проверяет ответ API на соответствие ожидаемой структуре."""
    if not isinstance(response, dict):
        raise TypeError('Значение homeworc не является списком')
    if 'homeworks' not in response:
        raise KeyError('В ответе отсутствует ключ "homeworks".')
    homeworc = response['homeworks']
    if not isinstance(homeworc, list):
        raise TypeError('Значение по ключу "homeworks" не является списком.')
    return homeworc


def parse_status(homework):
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
    check_tokens()
    vk_session = vk_api.VkApi(token=VK_TOKEN)
    vk = vk_session.get_api()
    timestamp = int(time.time())

    while True:
        try:
            response = get_api_answer(timestamp)
            homeworks = check_response(response)
            if homeworks:
                message = parse_status(homeworks[0])
                if send_message(vk, message):
                    timestamp = response.get('current_date', timestamp)
            else:
                logger.debug('В ответе нет новых статусов.')
        except EnvironmentError as er:
            logger.critical(f"Ошибка: {er}")
        except Exception as error:
            message = f'Сбой в работе программы: {error}'
            logger.error(message)
        finally:
            time.sleep(RETRY_PERIOD)


if __name__ == '__main__':
    main()
