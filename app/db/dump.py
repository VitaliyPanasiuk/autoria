"""Модуль для создания дампов базы данных"""
import os
import subprocess
import logging
from datetime import datetime
from pathlib import Path

logger = logging.getLogger(__name__)

# Путь к папке с дампами
# В Docker контейнере: /app/dumps (монтируется из ./dumps на хосте)
# Локально: в корне проекта /dumps
if Path("/app/dumps").exists():
    DUMP_DIR = Path("/app/dumps")
else:
    DUMP_DIR = Path(__file__).parent.parent.parent / "dumps"


def ensure_dump_dir():
    """Создает папку для дампов, если её нет"""
    DUMP_DIR.mkdir(exist_ok=True)
    logger.debug(f"Папка для дампов: {DUMP_DIR}")


async def create_dump():
    """
    Создает дамп базы данных PostgreSQL.
    Сохраняет файл в формате: autoria_YYYY-MM-DD_HH-MM-SS.sql
    """
    from app.db.config import db_config
    
    try:
        ensure_dump_dir()
        
        # Формируем имя файла с датой и временем
        timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        dump_filename = f"autoria_{timestamp}.sql"
        dump_path = DUMP_DIR / dump_filename
        
        logger.info(f"Начало создания дампа БД: {dump_filename}")
        
        # Используем docker exec для создания дампа (так как мы в Docker окружении)
        await create_dump_via_docker(dump_path, db_config)
        
        # Удаляем старые дампы (оставляем последние 30 дней)
        cleanup_old_dumps()
        
        return dump_path
        
    except Exception as e:
        logger.error(f"Ошибка при создании дампа БД: {e}", exc_info=True)
        raise


async def create_dump_via_docker(dump_path: Path, db_config):
    """
    Создает дамп через docker exec (основной метод в Docker окружении)
    """
    try:
        # Имя контейнера БД (может быть autoria-db-1 или другое)
        # Пробуем найти контейнер по имени образа
        container_name_candidates = ['autoria-db-1', 'autoria_db_1', 'db-1']
        container_name = None
        
        # Проверяем, какой контейнер существует
        for candidate in container_name_candidates:
            try:
                result = subprocess.run(
                    ['docker', 'ps', '--filter', f'name={candidate}', '--format', '{{.Names}}'],
                    capture_output=True,
                    text=True,
                    check=True
                )
                if result.stdout.strip():
                    container_name = candidate
                    break
            except:
                continue
        
        if not container_name:
            # Если не нашли по имени, пробуем найти по образу postgres
            result = subprocess.run(
                ['docker', 'ps', '--filter', 'ancestor=postgres:15-alpine', '--format', '{{.Names}}'],
                capture_output=True,
                text=True
            )
            if result.stdout.strip():
                container_name = result.stdout.strip().split('\n')[0]
        
        if not container_name:
            raise Exception("Не удалось найти контейнер с PostgreSQL")
        
        logger.info(f"Используется контейнер: {container_name}")
        
        # Команда для создания дампа внутри Docker контейнера
        cmd = [
            'docker', 'exec',
            container_name,
            'pg_dump',
            '-U', db_config.db_user,
            '-d', db_config.db_name,
            '-F', 'p'  # Plain text format (более универсальный)
        ]
        
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            check=True
        )
        
        # Сохраняем вывод в файл
        with open(dump_path, 'w', encoding='utf-8') as f:
            f.write(result.stdout)
        
        file_size_mb = dump_path.stat().st_size / 1024 / 1024
        logger.info(f"Дамп успешно создан через Docker: {dump_path}")
        logger.info(f"Размер файла: {file_size_mb:.2f} MB")
        
    except subprocess.CalledProcessError as e:
        error_msg = e.stderr if e.stderr else "Неизвестная ошибка"
        logger.error(f"Ошибка при создании дампа через Docker: {error_msg}")
        raise
    except Exception as e:
        logger.error(f"Неожиданная ошибка при создании дампа через Docker: {e}", exc_info=True)
        raise


def cleanup_old_dumps(days_to_keep=30):
    """
    Удаляет старые дампы, оставляя только последние N дней
    """
    try:
        if not DUMP_DIR.exists():
            return
        
        cutoff_date = datetime.now().timestamp() - (days_to_keep * 24 * 60 * 60)
        deleted_count = 0
        
        for dump_file in DUMP_DIR.glob("autoria_*.sql"):
            if dump_file.stat().st_mtime < cutoff_date:
                dump_file.unlink()
                deleted_count += 1
                logger.debug(f"Удален старый дамп: {dump_file.name}")
        
        if deleted_count > 0:
            logger.info(f"Удалено старых дампов: {deleted_count}")
            
    except Exception as e:
        logger.warning(f"Ошибка при очистке старых дампов: {e}")
