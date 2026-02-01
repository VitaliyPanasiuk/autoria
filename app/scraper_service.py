import asyncio
import logging
import redis.asyncio as redis
from app.config import app_config
from app.db.database import init_db
from app.scrapper.home_page import RiaLinkCollector
from app.workers import worker, setup_redis_sync

logger = logging.getLogger(__name__)


async def run_scraper():
    logger.info("=" * 60)
    logger.info("SCRAPER START")
    logger.info("=" * 60)
    
    await asyncio.sleep(5)
    await init_db()
    logger.info("Database initialized")
    
    r = redis.Redis(
        host=app_config.redis_host,
        port=app_config.redis_port,
        decode_responses=True
    )
    
    await setup_redis_sync(r)
    
    await r.delete("task_queue")
    logger.info("Task queue cleared")

    collector = RiaLinkCollector(r)
    
    collector_done = asyncio.Event()
    
    async def collector_with_event():
        try:
            await collector.collect_links()
        finally:
            collector_done.set()
            logger.info("Link collector finished")
    
    tasks = [
        asyncio.create_task(collector_with_event())
    ]
    
    for i in range(app_config.concurrent_workers):
        tasks.append(asyncio.create_task(worker(i, r, collector_done)))

    logger.info(f"Started {app_config.concurrent_workers} workers and link collector")
    
    try:
        await asyncio.gather(*tasks)
    except KeyboardInterrupt:
        logger.info("Stop signal received")
    finally:
        logger.info("=" * 60)
        logger.info("SCRAPER FINISHED")
        logger.info("=" * 60)
