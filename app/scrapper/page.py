import asyncio
import httpx
import re
import logging
from datetime import datetime
from typing import Optional, Dict, Any
from bs4 import BeautifulSoup
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type

logger = logging.getLogger(__name__)


class AutoRiaParser:
    
    @staticmethod
    def extract_username(soup: BeautifulSoup) -> str:
        script_tag = soup.find("script", string=re.compile(r"window\.__PINIA__"))
        if script_tag:
            match = re.search(r'"userName":"(.*?)"', script_tag.string)
            if match and match.group(1):
                return match.group(1)
        
        selectors = [
            ("div", "seller_info_name"),
            ("h4", "seller_info_name"),
            ("div", "name"),
            ("span", "name")
        ]
        for tag, cls in selectors:
            el = soup.find(tag, class_=cls)
            if el:
                return el.get_text(strip=True)
        return "Unknown"

    @staticmethod
    def extract_phone_params(soup: BeautifulSoup) -> Dict[str, str]:
        el = soup.find(attrs={"data-hash": True})
        if el:
            return {
                "hash": el.get("data-hash", ""),
                "expires": el.get("data-expires", ""),
                "auto_id": el.get("data-auto-id", "")
            }
        return {}


class AutoRiaScraper:
    def __init__(self):
        self.base_headers = {
            "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36",
            "accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8",
            "accept-language": "uk-UA,uk;q=0.9,en-US;q=0.8,en;q=0.7",
            "x-requested-with": "XMLHttpRequest"
        }
        self.cookies = {
            "back_to_old_version": "1",
            "ab_redesign": "1",
            "u_v": "1"
        }
        self.client = httpx.AsyncClient(
            headers=self.base_headers,
            cookies=self.cookies,
            follow_redirects=True,
            timeout=15,
            limits=httpx.Limits(max_connections=10, max_keepalive_connections=5)
        )

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        retry=retry_if_exception_type((httpx.RequestError, httpx.TimeoutException)),
        reraise=True
    )
    async def _make_request(self, url: str, method: str = "GET", **kwargs) -> httpx.Response:
        response = await self.client.request(method, url, **kwargs)
        response.raise_for_status()
        return response

    def _get_api_url(self, auto_id: str) -> str:
        return f"https://auto.ria.com/uk/bu/blocks/json/{auto_id[:4]}/{auto_id[:6]}/{auto_id}?lang_id=4"

    async def get_car_details(self, url: str) -> Optional[Dict[str, Any]]:
        try:
            logger.info(f"Parsing page: {url}")
            page_res = await self._make_request(url)
            soup = BeautifulSoup(page_res.text, "html.parser")
            parser = AutoRiaParser()
            
            id_match = re.search(r'auto_.*?_(\d+)\.html', url)
            auto_id = id_match.group(1) if id_match else ""
            logger.debug(f"Extracted auto_id from URL: {auto_id}")
            
            username = parser.extract_username(soup)
            logger.debug(f"Extracted username: {username}")
            
            phone_params = parser.extract_phone_params(soup)
            logger.debug(f"Phone parameters: {phone_params}")
            
            final_auto_id = phone_params.get("auto_id") or auto_id
            logger.debug(f"Final auto_id: {final_auto_id}")
            
            api_task = self._make_request(self._get_api_url(final_auto_id))
            
            phone_number = 0
            if phone_params.get("hash") and final_auto_id:
                phone_url = f"https://auto.ria.com/users/phones/{final_auto_id}?hash={phone_params['hash']}&expires={phone_params['expires']}"
                phone_task = self._make_request(phone_url, headers={"Referer": url})
                logger.debug(f"Phone request for auto_id: {final_auto_id}")
                
                responses = await asyncio.gather(api_task, phone_task, return_exceptions=True)
                api_res, phone_res = responses[0], responses[1]
            else:
                api_res = await api_task
                phone_res = None
            
            api_data = api_res.json() if not isinstance(api_res, Exception) else {}
            
            if isinstance(api_res, Exception):
                logger.error(f"Error getting API data: {api_res}")
            else:
                logger.debug(f"Got API data for {url}")
            
            phone_number = None
            if phone_res and not isinstance(phone_res, Exception):
                p_json = phone_res.json()
                raw_phone = p_json.get("formattedPhoneNumber") or p_json.get("phones", [{}])[0].get("phoneFormatted")
                if raw_phone:
                    digits = re.sub(r"\D", "", raw_phone)
                    if digits:
                        phone_number = int("38" + digits.lstrip("38")) if digits else None
                    logger.debug(f"Extracted phone number: {phone_number}")
            elif isinstance(phone_res, Exception):
                logger.warning(f"Error getting phone: {phone_res}")

            image_url = None
            images_count = None
            
            photo_data = api_data.get("photoData") or api_data.get("photos")
            
            if isinstance(photo_data, dict):
                image_url = (
                    photo_data.get("seoLinkF") or 
                    photo_data.get("seoLinkB") or 
                    photo_data.get("seoLinkM") or 
                    photo_data.get("seoLinkSX") or
                    photo_data.get("url") or 
                    photo_data.get("link") or 
                    photo_data.get("src")
                )
                images_count = photo_data.get("count") or photo_data.get("photoCount")
                if images_count is None and isinstance(photo_data.get("all"), list):
                    images_count = len(photo_data["all"])
            elif isinstance(photo_data, list) and len(photo_data) > 0:
                first_photo = photo_data[0]
                if isinstance(first_photo, dict):
                    image_url = (
                        first_photo.get("seoLinkF") or 
                        first_photo.get("seoLinkB") or 
                        first_photo.get("seoLinkM") or 
                        first_photo.get("seoLinkSX") or
                        first_photo.get("url") or 
                        first_photo.get("link") or 
                        first_photo.get("src")
                    )
                elif isinstance(first_photo, str):
                    image_url = first_photo
                images_count = len(photo_data)
            
            if not image_url:
                image_url = (
                    api_data.get("photo") or 
                    api_data.get("mainPhoto") or 
                    api_data.get("photoLink") or
                    api_data.get("photoUrl") or
                    api_data.get("seoLinkF") or
                    api_data.get("seoLinkB") or
                    api_data.get("seoLinkM")
                )
            
            if images_count is None:
                images_count = (
                    api_data.get("photoCount") or 
                    api_data.get("photosCount") or
                    api_data.get("count")
                )
            
            if images_count is not None and not isinstance(images_count, int):
                try:
                    images_count = int(images_count)
                except (ValueError, TypeError):
                    images_count = None
            
            logger.debug(f"Extracted image: {image_url}, count: {images_count}")

            result = {
                "url": url,
                "auto_id": final_auto_id,
                "title": api_data.get("title", "No Title"),
                "price_usd": int(api_data.get("USD", 0)),
                "odometer": int(api_data.get("autoData", {}).get("raceInt", 0)) * 1000,
                "username": username,
                "phone_number": phone_number,
                "image_url": image_url,
                "images_count": images_count,
                "car_number": api_data.get("plateNumber") or api_data.get("plateNumberData", {}).get("text", ""),
                "car_vin": api_data.get("VIN") or api_data.get("checkedVin", {}).get("vin", ""),
                "datetime_found": datetime.utcnow()
            }
            
            logger.info(f"Successfully parsed: {url} - {result.get('title', 'No Title')} - ${result.get('price_usd', 0)}")
            return result

        except Exception as e:
            logger.error(f"Error parsing {url}: {e}", exc_info=True)
            return None

    async def close(self):
        await self.client.aclose()
