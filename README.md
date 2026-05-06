[![Review Assignment Due Date](https://classroom.github.com/assets/deadline-readme-button-22041afd0340ce965d47ae6ef1cefeee28c7c493a6346c4f15d667ab976d596c.svg)](https://classroom.github.com/a/xR-tWBKa)

## Запуск
```bash
docker-compose up --build
```
Сервис доступен на `http://localhost:8080`

## Авторизация
```bash
# Получить токен админа
curl -X 'POST' \
  'http://localhost:8080/dummyLogin' \
  -H 'accept: application/json' \
  -H 'Content-Type: application/json' \
  -d '{
  "role": "admin"
}'

# Получить токен пользователя
curl -X 'POST' \
  'http://localhost:8080/dummyLogin' \
  -H 'accept: application/json' \
  -H 'Content-Type: application/json' \
  -d '{
  "role": "user"
}'
```
Swagger: `http://localhost:8080/docs`

## Тесты
```bash
docker-compose exec app pytest
```

## Команды из Makefile (у Вас должен быть установлен make!)

| Команда | Описание |
|---|---|
| `make down` | Остановить проект |
| `make up` | Запустить проект |
| `make seed` | Наполнить БД тестовыми данными |
| `make test` | Запустить тесты |
| `make lint` | Проверить код линтером |
| `make lint_fix` | Исправить ошибки линтером |

## Уточнения и пояснения
### Генерация слотов
При создании расписания система автоматически генерирует слоты на 7 дней вперёд
и сохраняет их в БД. Бронирование происходит по slotId — значит слот должен существовать в БД
до момента бронирования. Если генерировать слоты на лету при каждом запросе,
каждый раз будет создаваться новый UUID — и забронировать конкретный слот 
будет невозможно, так как его ID нигде не зафиксирован. Сохранение в БД решает эту проблему — каждый слот получает UUID один раз
при создании и больше не меняется. Пользователь видит слот, берёт его ID
и бронирует именно его.

### Используемый стек
Python, FastAPI, Sqlalchemy, PostgreSQL, Redis, Pytest, Pydantic

### Структура проекта

| Папка | Описание |
|---|---|
| `src` | Весь код приложения |
| `src/controllers` | Контроллеры (роуты, валидация) |
| `src/dependencies` | Зависимости для роутов (Проверка токена и доступа) |
| `src/dto` | Схемы данных, которые ожидаем от клиента и которые клиент ожидает от нас |
| `src/entities` | Сущности для БД |
| `src/lib` | Настроенные внешние библиотеки (логер, кэш, база) |
| `src/repositories` | Репозитории (работа с базой) |
| `src/service` | Сервисы (вся бизнес-логика) |
| `src/tests` | Тесты (unit, e2e) |
| `src/worker` | Работа с очередями redis (генерация слотов) |
| `src/config.py` | Настройки проекта |
| `src/exception.py` | Глобальная обработка ошибок (одинаковый формат вывода) |
| `src/main.py` | Главный fastapi файл (вход в апи) |
