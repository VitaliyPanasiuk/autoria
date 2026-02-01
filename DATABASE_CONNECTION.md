# Подключение к базе данных PostgreSQL из DataGrip

## Параметры подключения

Используйте следующие параметры для подключения к базе данных в Docker:

### Основные параметры:
- **Host**: `localhost` (или `127.0.0.1`)
- **Port**: `5433` ⚠️ (изменен на 5433, так как порт 5432 занят локальным PostgreSQL)
- **Database**: `autoria`
- **User**: `postgres`
- **Password**: `2545`

### Дополнительные настройки:
- **Driver**: PostgreSQL
- **URL**: `jdbc:postgresql://localhost:5433/autoria`

## Инструкция по подключению в DataGrip:

1. Откройте DataGrip
2. Нажмите `+` → `Data Source` → `PostgreSQL`
3. Заполните поля:
   - **Host**: `localhost`
   - **Port**: `5433` ⚠️ (изменен на 5433)
   - **Database**: `autoria`
   - **User**: `postgres`
   - **Password**: `2545`
4. Нажмите `Test Connection` для проверки подключения
5. Если подключение успешно, нажмите `OK`

## Проверка подключения через командную строку:

Если хотите проверить подключение через psql:

```bash
psql -h localhost -p 5433 -U postgres -d autoria
```

Пароль: `2545`

## Просмотр данных:

После подключения вы сможете:
- Просматривать таблицу `cars` с распарсенными данными
- Выполнять SQL запросы
- Анализировать структуру базы данных

### Пример запроса для просмотра данных:

```sql
SELECT * FROM cars ORDER BY datetime_found DESC LIMIT 100;
```

### Статистика по данным:

```sql
SELECT 
    COUNT(*) as total_cars,
    COUNT(DISTINCT username) as unique_sellers,
    AVG(price_usd) as avg_price,
    MIN(price_usd) as min_price,
    MAX(price_usd) as max_price
FROM cars;
```
