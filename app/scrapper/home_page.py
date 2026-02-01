import asyncio
import httpx
import logging
from bs4 import BeautifulSoup
import re

logger = logging.getLogger(__name__)


class RiaLinkCollector:
    def __init__(self, redis_client):
        self.db = redis_client
        self.base_url = "https://auto.ria.com/uk/search/"
        self.params = {
            "indexName": "auto",
            "country.import.usa.not": "-1",
            "price.currency": "1",
            "abroad.not": "0",
            "custom.not": "-1",
            "size": 100
        }
        self.headers = {
            "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36",
            "accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8",
        }
        self.cookies = {"back_to_old_version": "1", "u_v": "1"}

    def _extract_links_from_soup(self, soup: BeautifulSoup) -> list:
        found_urls = set()
        selectors = [
            "a.address", 
            "a.m-link", 
            "a.proposition_link", 
            ".ticket-item a.address",
            "a[href*='/auto_']"
        ]
        
        for selector in selectors:
            for anchor in soup.select(selector):
                url = anchor.get("href")
                if not url: continue
                
                clean_url = url.split('?')[0].split('#')[0]
                
                if "/auto_" in clean_url and clean_url.endswith(".html"):
                    if clean_url.startswith("/"):
                        clean_url = f"https://auto.ria.com{clean_url}"
                    found_urls.add(clean_url)
        
        return list(found_urls)

    async def collect_links(self):
        """
        Собирает ссылки со всех страниц, пока не закончатся ссылки.
        Проходит по всем страницам от начала до конца.
        """
        total_added = 0
        page = 0
        consecutive_empty_pages = 0
        max_consecutive_empty = 3  # Останавливаемся после 3 пустых страниц подряд
        
        async with httpx.AsyncClient(headers=self.headers, cookies=self.cookies, timeout=30) as client:
            while True:
                self.params["page"] = page
                try:
                    logger.info(f"Обработка страницы {page + 1}")
                    res = await client.get(self.base_url, params=self.params)
                    soup = BeautifulSoup(res.text, "html.parser")
                    
                    # Извлекаем ссылки с правильной обработкой относительных и абсолютных URL
                    links = []
                    for a in soup.select("a.address"):
                        href = a.get("href")
                        if not href:
                            continue
                        
                        # Очищаем от параметров и якорей
                        clean_href = href.split('?')[0].split('#')[0]
                        
                        # Если уже полный URL, используем как есть
                        if clean_href.startswith("http://") or clean_href.startswith("https://"):
                            links.append(clean_href)
                        # Если относительный путь, добавляем домен
                        elif clean_href.startswith("/"):
                            links.append(f"https://auto.ria.com{clean_href}")
                        # Если относительный без слеша, добавляем домен со слешем
                        else:
                            links.append(f"https://auto.ria.com/{clean_href}")
                    
                    if not links:
                        consecutive_empty_pages += 1
                        logger.warning(f"На странице {page + 1} не найдено ссылок (пустых подряд: {consecutive_empty_pages})")
                        
                        if consecutive_empty_pages >= max_consecutive_empty:
                            logger.info(f"Достигнуто {max_consecutive_empty} пустых страниц подряд, завершение сбора")
                            break
                    else:
                        consecutive_empty_pages = 0  # Сбрасываем счетчик при наличии ссылок
                        
                        page_added = 0
                        for url in links:
                            # ВАЖНО: Redis в Python async требует await
                            if not await self.db.sismember("already_scanned", url):
                                await self.db.lpush("task_queue", url)
                                page_added += 1
                        
                        total_added += page_added
                        logger.info(f"Страница {page + 1}: найдено {len(links)} ссылок, добавлено в очередь {page_added} новых")
                            
                except Exception as e:
                    logger.error(f"Ошибка при обработке страницы {page + 1}: {e}", exc_info=True)
                    consecutive_empty_pages += 1
                    if consecutive_empty_pages >= max_consecutive_empty:
                        logger.error("Слишком много ошибок подряд, завершение сбора")
                        break
                
                page += 1
                await asyncio.sleep(0.5)
            
            logger.info(f"Сбор ссылок завершен. Всего обработано страниц: {page}, добавлено в очередь: {total_added} ссылок")