import asyncio
import json
import logging
from app.scrapper.page import AutoRiaScraper

CAR_URL = "https://auto.ria.com/uk/auto_mercedes_benz_evito_39346065.html"

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


async def parse_single_car(url: str):
    scraper = AutoRiaScraper()
    
    try:
        logger.info(f"Starting parsing: {url}")
        result = await scraper.get_car_details(url)
        
        if result:
            logger.info("=" * 60)
            logger.info("PARSING RESULT:")
            logger.info("=" * 60)
            
            print("\n" + "=" * 60)
            print("JSON FORMAT:")
            print("=" * 60)
            json_result = result.copy()
            if json_result.get('datetime_found'):
                json_result['datetime_found'] = json_result['datetime_found'].isoformat()
            print(json.dumps(json_result, indent=2, ensure_ascii=False))
            print("=" * 60 + "\n")
            
        else:
            logger.error("Failed to get ad data")
            print("\n❌ Error: Failed to parse ad")
            print("Check URL correctness and page availability\n")
            
    except Exception as e:
        logger.error(f"Parsing error: {e}", exc_info=True)
        print(f"\n❌ Error occurred: {e}\n")
        
    finally:
        await scraper.close()


def main():
    if not CAR_URL or CAR_URL == "https://auto.ria.com/uk/auto_volkswagen_tiguan_12345678.html":
        print("=" * 60)
        print("⚠️  WARNING: Using test URL!")
        print("=" * 60)
        print("Change CAR_URL variable in file to desired link\n")
    
    if not CAR_URL.startswith("http"):
        print("❌ Error: URL must start with http:// or https://")
        return
    
    if "auto.ria.com" not in CAR_URL:
        print("⚠️  Warning: URL doesn't look like AutoRia link")
        response = input("Continue? (y/n): ")
        if response.lower() != 'y':
            return
    
    asyncio.run(parse_single_car(CAR_URL))


if __name__ == "__main__":
    main()
