# homework_bot-vk

Бот-ассистент Python, который периодически опрашивает API Яндекс Практикума и отправляет пользователю в VK уведомления об изменении статуса проверки домашней работы (а также сообщения о сбоях в работе).

## технологии

- Python 3
- `requests` — HTTP-запросы к API Практикума
- `vk_api` — отправка сообщений через API VK
- `python-dotenv` — загрузка переменных окружения из файла `.env`
- `logging` — логирование работы и ошибок бота

## запуск

1. Клонируйте репозиторий и перейдите в папку проекта:

```bash
git clone URL_репозитория
cd homework_bot-vk
```

2. Создайте и активируйте виртуальное окружение:

```bash
python -m venv venv
# Linux / macOS:
source venv/bin/activate
# Windows (PowerShell):
venv\Scripts\Activate.ps1
```

3. Установите зависимости:

```bash
pip install -r requirements.txt
```

4. Создайте файл `.env` в корне проекта и укажите обязательные переменные окружения:

```env
PRACTICUM_TOKEN=<токен_API_Практикума>
VK_TOKEN=<токен_VK
VK_USER_ID=<ID_получателя_в_VK>
```