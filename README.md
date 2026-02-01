# AutoRia Scraper

Application for parsing car listings from AutoRia.com. The system automatically collects car data, saves it to a PostgreSQL database, and creates scheduled database backups (dumps).

## Project Structure

```
autoria/
├── app/                          # Main application folder
│   ├── main.py                   # Application entry point
│   ├── config.py                 # Application configuration (Redis, workers)
│   ├── scraper_service.py        # Scraper service launcher
│   ├── schedulers.py             # Task schedulers (APScheduler)
│   ├── workers.py                # Workers for processing queue tasks
│   ├── validators.py             # Car data validation
│   │
│   ├── db/                       # Database module
│   │   ├── __init__.py
│   │   ├── config.py             # Database connection configuration
│   │   ├── database.py           # Database and session initialization
│   │   ├── models.py             # SQLAlchemy models (Car model)
│   │   └── dump.py               # Database dump creation
│   │
│   └── scrapper/                 # Parsing module
│       ├── home_page.py          # Collecting listing links from homepage
│       └── page.py               # Parsing detailed car information
│
├── dumps/                        # Folder for database dumps
├── test_single_car.py            # Test script for parsing a single listing
├── requirements.txt              # Python dependencies
├── Dockerfile                    # Docker image for application
├── docker-compose.yml            # Docker Compose configuration
├── env.example                   # Example environment variables file
└── README.md                     # Project documentation
```

## Application Architecture

### Main Components

1. **Main (`app/main.py`)**
   - Application entry point
   - Initializes task schedulers
   - Launches scraper on startup and on schedule

2. **Scraper Service (`app/scraper_service.py`)**
   - Manages parsing process
   - Initializes database
   - Launches link collector and workers

3. **Workers (`app/workers.py`)**
   - Async workers for processing Redis queue tasks
   - Parse detailed car information
   - Save data to database

4. **Schedulers (`app/schedulers.py`)**
   - Scraper launch scheduler (daily)
   - Database dump creation scheduler (daily)

5. **Database (`app/db/`)**
   - `Car` model for storing car data
   - Async SQLAlchemy sessions
   - Automatic dump creation

6. **Scraper (`app/scrapper/`)**
   - `RiaLinkCollector` - collects listing links
   - `AutoRiaScraper` - parses detailed information

### Technology Stack

- **Python 3.12** - programming language
- **PostgreSQL** - database for storing listings
- **Redis** - task queue and cache
- **SQLAlchemy** - ORM for database operations
- **APScheduler** - task scheduler
- **httpx** - async HTTP requests
- **BeautifulSoup4** - HTML parsing
- **asyncpg** - async PostgreSQL driver

## Requirements

- Python 3.12+
- PostgreSQL 15+
- Redis 7+
- Docker and Docker Compose (for Docker deployment)

## Installation and Launch

### Launch via Docker Compose (Recommended)

1. **Clone the repository and navigate to the project directory:**
   ```bash
   cd autoria
   ```

2. **Create `.env` file based on `env.example`:**
   ```bash
   cp env.example .env
   ```

3. **Edit `.env` file if necessary:**
   ```env
   CONCURRENT_WORKERS=5
   REDIS_HOST=redis
   REDIS_PORT=6379
   SCRAPER_START_TIME=12:00
   DUMP_TIME=12:00
   DB_HOST=db
   DB_PORT=5432
   DB_USER=postgres
   DB_PASSWORD=2545
   DB_NAME=autoria
   ```

4. **Launch the application via Docker Compose:**
   ```bash
   docker-compose up --build
   ```

   The application will automatically:
   - Start PostgreSQL on port 5433
   - Start Redis on port 6379
   - Create and launch scraper container
   - Execute parsing on startup
   - Configure daily scheduled execution

## Application Workflow

### Parsing Process

1. **Link Collection** - `RiaLinkCollector` collects listing links from AutoRia homepage
2. **Task Queue** - links are added to Redis queue `task_queue`
3. **Processing** - workers process tasks from queue in parallel
4. **Parsing** - each worker parses detailed car information
5. **Validation** - data is checked for completeness and correctness
6. **Saving** - valid data is saved to PostgreSQL database
7. **Retry** - invalid data is returned to queue

### Schedulers

- **Scraper** - runs daily at specified time (`SCRAPER_START_TIME`)
- **DB Dump** - created daily at specified time (`DUMP_TIME`)

### Database Dumps

Dumps are saved to `dumps/` folder in SQL format. When running via Docker Compose, the folder is mounted to the host machine.

## Data Structure

### Car Model

```python
- url: str (PK)              # Listing URL
- title: str                 # Car title
- price_usd: Decimal         # Price in USD
- odometer: int              # Mileage in km
- username: str              # Seller name
- phone_number: BigInteger   # Phone number
- image_url: str             # Main image URL
- images_count: int          # Number of images
- car_number: str            # Car license plate number (may be not specified)
- car_vin: str               # VIN number (may be not specified)
- datetime_found: DateTime   # Record creation date and time
```

**Note:** Fields `car_vin` and `car_number` may not be specified in some listings. Examples:
- [Mercedes-Benz eVito listing](https://auto.ria.com/uk/auto_mercedes_benz_evito_39346065.html)
- [Example listing with VIN](https://auto.ria.com/uk/auto_volkswagen_tiguan_12345678.html)

## Stopping the Application

To stop the application, press `Ctrl+C`. The application will gracefully complete all tasks and stop schedulers.

When using Docker Compose:
```bash
docker-compose down
```

To stop with data removal:
```bash
docker-compose down -v
```

## Logging

The application uses standard Python logging. All events are written to console with INFO level and above.

Log format:
```
YYYY-MM-DD HH:MM:SS - LEVEL - MESSAGE
```

## Notes

- The application automatically creates database tables on first launch
- Redis is used to synchronize already processed URLs between runs
- On parsing errors, listings are returned to queue for retry
- Database dumps are created automatically on schedule in `dumps/` folder

## Support

If you encounter issues, check:
1. PostgreSQL and Redis availability
2. Correctness of settings in `.env` file
3. Application logs for errors
4. AutoRia.com website availability

## Known Issues and Performance Optimization

### Phone Number Retrieval

The most problematic aspect of the scraper is retrieving phone numbers. The AutoRia server may return rate limiting errors:

```
WARNING - Error getting phone: Client error '429 Too Many Requests'
```

This error significantly slows down the parsing process and reduces the amount of data collected. The server limits the number of requests from a single IP address, which causes delays and incomplete data collection.

### Solution: Proxy Support

To speed up the parsing process and avoid rate limiting, it is recommended to add proxy support to the application. Using proxies allows:

- Distributing requests across multiple IP addresses
- Reducing the likelihood of receiving 429 errors
- Increasing parsing speed and data collection efficiency
- Improving overall application stability

Consider implementing a proxy rotation mechanism in the scraper to handle phone number requests through different IP addresses.
