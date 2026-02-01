import asyncio
import logging
from app.config import app_config
from app.schedulers import setup_dump_scheduler, setup_scraper_scheduler
from app.scraper_service import run_scraper

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


async def main():
    logger.info("Application initialization...")
    
    dump_scheduler = setup_dump_scheduler()
    scraper_scheduler = setup_scraper_scheduler()
    
    logger.info("All schedulers configured.")
    logger.info(f"Scraper will run daily at {app_config.db_config.scraper_start_time}")
    logger.info(f"DB dump will be created daily at {app_config.db_config.dump_time}")
    logger.info("Running scraper immediately on startup...")
    
    await run_scraper()
    
    logger.info("Initial scraper run completed. Waiting for scheduled runs...")
    
    try:
        while True:
            await asyncio.sleep(3600)
    except KeyboardInterrupt:
        logger.info("Stop signal received")
    finally:
        dump_scheduler.shutdown()
        scraper_scheduler.shutdown()
        logger.info("All schedulers stopped")
        logger.info("Application finished")


if __name__ == "__main__":
    asyncio.run(main())
