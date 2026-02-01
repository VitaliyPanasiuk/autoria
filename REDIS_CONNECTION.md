# Подключение к Redis из Redis Insight

## Параметры подключения

Redis в Docker настроен и доступен для подключения извне.

### Основные параметры:
- **Host**: `localhost` (или `127.0.0.1`)
- **Port**: `6379`
- **Username**: (не требуется, оставьте пустым)
- **Password**: (не требуется, оставьте пустым)
- **Database Alias**: `autoria-redis` (любое имя для удобства)

## Инструкция по подключению в Redis Insight:

1. Откройте Redis Insight
2. Нажмите **"Add Redis Database"** или **"+"**
3. Выберите **"Add Database Manually"**
4. Заполните поля:
   - **Host**: `localhost`
   - **Port**: `6379`
   - **Database Alias**: `autoria-redis` (или любое удобное имя)
   - **Username**: (оставьте пустым)
   - **Password**: (оставьте пустым)
5. Нажмите **"Add Redis Database"** или **"Test Connection"**
6. Если подключение успешно, база данных появится в списке

## Проверка подключения через командную строку:

Если хотите проверить подключение через redis-cli:

```bash
docker-compose exec redis redis-cli
```

Или если у вас установлен redis-cli локально:

```bash
redis-cli -h localhost -p 6379
```

## Полезные команды Redis:

После подключения вы сможете:

### Просмотр всех ключей:
```redis
KEYS *
```

### Просмотр ключей по паттерну:
```redis
KEYS task_queue
KEYS already_scanned
```

### Просмотр длины очереди задач:
```redis
LLEN task_queue
```

### Просмотр количества отсканированных URL:
```redis
SCARD already_scanned
```

### Просмотр первых элементов очереди:
```redis
LRANGE task_queue 0 10
```

### Очистка всех данных (⚠️ осторожно!):
```redis
FLUSHALL
```

## Структура данных в Redis:

- **`task_queue`** (List) - очередь задач (URL машин для парсинга)
- **`already_scanned`** (Set) - множество уже обработанных URL

## Важно:

- Redis в Docker не требует пароля по умолчанию
- Данные Redis хранятся в памяти и могут быть потеряны при перезапуске контейнера
- Для персистентности можно добавить volume в docker-compose.yml (если нужно)
