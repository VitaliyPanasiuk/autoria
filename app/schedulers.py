import logging
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from app.config import app_config
from app.db.dump import create_dump
from app.scraper_service import run_scraper

logger = logging.getLogger(__name__)


async def scheduled_dump():
    try:
        logger.info("Starting scheduled DB dump")
        await create_dump()
        logger.info("Scheduled DB dump completed successfully")
    except Exception as e:
        logger.error(f"Error during scheduled dump: {e}", exc_info=True)


def setup_dump_scheduler():
    scheduler = AsyncIOScheduler()
    
    try:
        hour, minute = map(int, app_config.db_config.dump_time.split(':'))
    except (ValueError, AttributeError):
        logger.warning(f"Invalid dump time format: {app_config.db_config.dump_time}, using 12:00")
        hour, minute = 12, 0
    
    trigger = CronTrigger(hour=hour, minute=minute)
    scheduler.add_job(
        scheduled_dump,
        trigger=trigger,
        id='daily_db_dump',
        name='Daily DB dump',
        replace_existing=True
    )
    
    scheduler.start()
    logger.info(f"DB dump scheduler configured. Execution time: {app_config.db_config.dump_time}")
    return scheduler


def setup_scraper_scheduler():
    scheduler = AsyncIOScheduler()
    
    try:
        hour, minute = map(int, app_config.db_config.scraper_start_time.split(':'))
    except (ValueError, AttributeError):
        logger.warning(f"Invalid scraper start time format: {app_config.db_config.scraper_start_time}, using 12:00")
        hour, minute = 12, 0
    
    trigger = CronTrigger(hour=hour, minute=minute)
    scheduler.add_job(
        run_scraper,
        trigger=trigger,
        id='daily_scraper_run',
        name='Daily scraper run',
        replace_existing=True
    )
    
    scheduler.start()
    logger.info(f"Scraper scheduler configured. Execution time: {app_config.db_config.scraper_start_time}")
    return scheduler
