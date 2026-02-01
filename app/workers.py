import asyncio
import logging
import redis.asyncio as redis
from sqlalchemy import select
from app.db.database import AsyncSessionLocal
from app.db.models import Car
from app.scrapper.page import AutoRiaScraper
from app.validators import validate_car_data

logger = logging.getLogger(__name__)


async def get_existing_urls_from_db():
    async with AsyncSessionLocal() as session:
        try:
            result = await session.execute(select(Car.url))
            return [row[0] for row in result.all()]
        except Exception:
            return []


async def worker(worker_id: int, redis_client: redis.Redis, collector_done_event: asyncio.Event):
    scraper = AutoRiaScraper()
    logger.info(f"Worker-{worker_id} started")
    processed_count = 0
    try:
        while True:
            task = await redis_client.brpop("task_queue", timeout=5)
            
            if task:
                url = task[1]
                logger.debug(f"Worker-{worker_id}: processing {url}")
                
                data = await scraper.get_car_details(url)
                
                if data:
                    is_valid, missing_fields = validate_car_data(data)
                    
                    if not is_valid:
                        logger.warning(
                            f"Worker-{worker_id}: Data validation failed for {url}. "
                            f"Missing/invalid fields: {', '.join(missing_fields)}. "
                            f"Returning to queue for re-parsing."
                        )
                        await asyncio.sleep(1)
                        await redis_client.lpush("task_queue", url)
                        continue
                    
                    try:
                        async with AsyncSessionLocal() as session:
                            car_data = {k: v for k, v in data.items() if k != 'auto_id'}
                            car = Car(**car_data)
                            session.add(car)
                            await session.commit()
                        await redis_client.sadd("already_scanned", url)
                        processed_count += 1
                        logger.info(f"Worker-{worker_id}: Saved to DB ({processed_count}): {url[:80]}...")
                    except Exception as db_error:
                        logger.error(f"Worker-{worker_id}: DB save error for {url}: {db_error}", exc_info=True)
                        await redis_client.lpush("task_queue", url)
                else:
                    logger.warning(f"Worker-{worker_id}: Failed to parse {url}. Returning to queue for re-parsing.")
                    await asyncio.sleep(1)
                    await redis_client.lpush("task_queue", url)
            else:
                if collector_done_event.is_set():
                    queue_length = await redis_client.llen("task_queue")
                    if queue_length == 0:
                        logger.info(f"Worker-{worker_id}: Queue is empty and collector finished, exiting")
                        break
                    else:
                        logger.debug(f"Worker-{worker_id}: Collector finished, but {queue_length} tasks still in queue")
                else:
                    logger.debug(f"Worker-{worker_id}: Queue temporarily empty, waiting...")
    except Exception as e:
        logger.error(f"Worker-{worker_id} error: {e}", exc_info=True)
    finally:
        await scraper.close()
        logger.info(f"Worker-{worker_id} finished. Processed cars: {processed_count}")


async def setup_redis_sync(redis_client: redis.Redis):
    await redis_client.flushdb()
    logger.info("Redis cleared")
    
    urls = await get_existing_urls_from_db()
    if urls:
        batch_size = 1000
        for i in range(0, len(urls), batch_size):
            batch = urls[i:i + batch_size]
            await redis_client.sadd("already_scanned", *batch)
        logger.info(f"Sync: {len(urls)} URLs from DB loaded into Redis")
    else:
        logger.info("No saved URLs in DB")
