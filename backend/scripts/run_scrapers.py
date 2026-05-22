#!/usr/bin/env python3
"""
Scheduled scraper runner for ResumeX Learning Items.

This script runs Scrapy spiders to ingest learning items into the database.
It is designed to be run via cron and does NOT depend on FastAPI running.

Usage:
    python run_scrapers.py                    # Run all spiders
    python run_scrapers.py --spider aws       # Run specific spider
    python run_scrapers.py --dry-run          # Test without saving
    python run_scrapers.py --list             # List available spiders

Cron setup (daily at 2 AM):
    0 2 * * * cd /path/to/backend && python scripts/run_scrapers.py >> logs/scrapers.log 2>&1
"""

import argparse
import logging
import os
import sys
from datetime import datetime
from pathlib import Path

# Add parent directory to path for imports
backend_dir = Path(__file__).parent.parent
sys.path.insert(0, str(backend_dir))

from scrapy.crawler import CrawlerProcess
from scrapy.utils.project import get_project_settings

# Import spiders
from scraping.resumex_scraper.spiders.aws_certifications import AWSCertificationsSpider
from scraping.resumex_scraper.spiders.mdn_docs import MDNDocsSpider
from scraping.resumex_scraper.spiders.github_projects import GitHubProjectsSpider

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[
        logging.StreamHandler(sys.stdout),
    ],
)
logger = logging.getLogger(__name__)

# Available spiders registry
SPIDERS = {
    "aws": AWSCertificationsSpider,
    "mdn": MDNDocsSpider,
    "github": GitHubProjectsSpider,
}


def setup_crawler_settings():
    """Setup Scrapy crawler settings with DB connection"""
    settings = get_project_settings()
    
    # Override settings for production
    settings.set("ROBOTSTXT_OBEY", True)
    settings.set("DOWNLOAD_DELAY", 2)
    settings.set("CONCURRENT_REQUESTS_PER_DOMAIN", 1)
    settings.set("AUTOTHROTTLE_ENABLED", True)
    
    # Set database URL from environment or default
    db_url = os.getenv("DATABASE_URL", "sqlite:///data/app.db")
    settings.set("LEARNING_ITEMS_PIPELINE_DB_URL", db_url)
    
    # Reduce log noise
    settings.set("LOG_LEVEL", "INFO")
    
    return settings


def run_spider(spider_name: str, dry_run: bool = False):
    """Run a single spider"""
    if spider_name not in SPIDERS:
        logger.error(f"Unknown spider: {spider_name}")
        logger.info(f"Available spiders: {', '.join(SPIDERS.keys())}")
        return False
    
    spider_class = SPIDERS[spider_name]
    settings = setup_crawler_settings()
    
    if dry_run:
        logger.info(f"[DRY RUN] Would run spider: {spider_name}")
        # Disable pipeline in dry run
        settings.set("ITEM_PIPELINES", {})
    else:
        logger.info(f"Starting spider: {spider_name}")
    
    try:
        process = CrawlerProcess(settings)
        process.crawl(spider_class)
        process.start()
        logger.info(f"Completed spider: {spider_name}")
        return True
        
    except Exception as e:
        logger.error(f"Error running spider {spider_name}: {e}")
        return False


def run_all_spiders(dry_run: bool = False):
    """Run all spiders sequentially"""
    logger.info("=" * 60)
    logger.info(f"Starting scraper run at {datetime.now().isoformat()}")
    logger.info("=" * 60)
    
    results = {}
    
    for spider_name in SPIDERS.keys():
        logger.info(f"\n--- Running {spider_name} ---")
        success = run_spider(spider_name, dry_run)
        results[spider_name] = "success" if success else "failed"
        
        if not success:
            logger.warning(f"Spider {spider_name} failed, continuing with others...")
    
    # Summary
    logger.info("\n" + "=" * 60)
    logger.info("SCRAPER RUN SUMMARY")
    logger.info("=" * 60)
    for spider_name, status in results.items():
        logger.info(f"  {spider_name}: {status}")
    
    success_count = sum(1 for s in results.values() if s == "success")
    logger.info(f"\nTotal: {success_count}/{len(results)} spiders succeeded")
    
    return success_count == len(results)


def delete_stale_items(days: int = 30):
    """Delete items not updated within specified days"""
    logger.info(f"Deleting items older than {days} days...")
    
    try:
        from sqlalchemy import create_engine
        from sqlalchemy.orm import sessionmaker
        from app.db.crud import LearningItemCRUD
        
        db_url = os.getenv("DATABASE_URL", "sqlite:///data/app.db")
        
        # Adjust path for SQLite
        if db_url.startswith("sqlite:///") and not db_url.startswith("sqlite:////"):
            db_path = db_url.replace("sqlite:///", "")
            abs_db_path = os.path.join(backend_dir, db_path)
            db_url = f"sqlite:///{abs_db_path}"
        
        engine = create_engine(db_url)
        SessionLocal = sessionmaker(bind=engine)
        db = SessionLocal()
        
        deleted = LearningItemCRUD.delete_stale_items(db, older_than_days=days)
        logger.info(f"Deleted {deleted} stale items")
        
        db.close()
        return deleted
        
    except Exception as e:
        logger.error(f"Error deleting stale items: {e}")
        return 0


def get_stats():
    """Get current learning items statistics"""
    logger.info("Getting learning items statistics...")
    
    try:
        from sqlalchemy import create_engine
        from sqlalchemy.orm import sessionmaker
        from app.db.crud import LearningItemCRUD
        
        db_url = os.getenv("DATABASE_URL", "sqlite:///data/app.db")
        
        # Adjust path for SQLite
        if db_url.startswith("sqlite:///") and not db_url.startswith("sqlite:////"):
            db_path = db_url.replace("sqlite:///", "")
            abs_db_path = os.path.join(backend_dir, db_path)
            db_url = f"sqlite:///{abs_db_path}"
        
        engine = create_engine(db_url)
        SessionLocal = sessionmaker(bind=engine)
        db = SessionLocal()
        
        counts = LearningItemCRUD.count_by_type(db)
        
        logger.info("Current learning items in database:")
        for item_type, count in counts.items():
            logger.info(f"  {item_type}: {count}")
        logger.info(f"  Total: {sum(counts.values())}")
        
        db.close()
        return counts
        
    except Exception as e:
        logger.error(f"Error getting stats: {e}")
        return {}


def main():
    parser = argparse.ArgumentParser(
        description="Run Scrapy spiders for ResumeX learning items",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python run_scrapers.py              # Run all spiders
  python run_scrapers.py -s aws       # Run AWS certifications spider only
  python run_scrapers.py --dry-run    # Test run without saving
  python run_scrapers.py --stats      # Show current statistics
  python run_scrapers.py --clean      # Delete stale items (30+ days)
        """,
    )
    
    parser.add_argument(
        "-s", "--spider",
        choices=list(SPIDERS.keys()),
        help="Run specific spider only",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Run without saving to database",
    )
    parser.add_argument(
        "--list",
        action="store_true",
        help="List available spiders",
    )
    parser.add_argument(
        "--stats",
        action="store_true",
        help="Show statistics and exit",
    )
    parser.add_argument(
        "--clean",
        action="store_true",
        help="Delete stale items (30+ days old)",
    )
    parser.add_argument(
        "--clean-days",
        type=int,
        default=30,
        help="Days threshold for cleaning stale items (default: 30)",
    )
    
    args = parser.parse_args()
    
    # Change to scraping directory for proper Scrapy project detection
    scraping_dir = backend_dir / "scraping"
    os.chdir(scraping_dir)
    
    if args.list:
        print("Available spiders:")
        for name in SPIDERS.keys():
            print(f"  - {name}")
        return
    
    if args.stats:
        get_stats()
        return
    
    if args.clean:
        delete_stale_items(args.clean_days)
        return
    
    # Run spiders
    if args.spider:
        success = run_spider(args.spider, args.dry_run)
        sys.exit(0 if success else 1)
    else:
        success = run_all_spiders(args.dry_run)
        sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
