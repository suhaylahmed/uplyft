# Define your item pipelines here
#
# Don't forget to add your pipeline to the ITEM_PIPELINES setting
# See: https://docs.scrapy.org/en/latest/topics/item-pipeline.html

import logging
import os
from typing import Dict, Any, List

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session

from app.db.crud import LearningItemCRUD
from app.db.models import LearningItemType

logger = logging.getLogger(__name__)


class LearningItemPipeline:
    """
    Pipeline for processing LearningItems and storing them in the database.
    
    Features:
    - Batched writes for performance
    - UPSERT based on URL uniqueness
    - Error handling with partial failure support
    - No dependency on FastAPI running
    """
    
    def __init__(self, db_url: str = None, batch_size: int = 50):
        self.db_url = db_url
        self.batch_size = batch_size
        self.batch: List[Dict[str, Any]] = []
        self.engine = None
        self.SessionLocal = None
        self.stats = {
            "processed": 0,
            "created": 0,
            "updated": 0,
            "errors": 0,
        }
    
    @classmethod
    def from_crawler(cls, crawler):
        """Create pipeline instance from crawler settings"""
        # Try to get DB URL from settings, then environment
        db_url = crawler.settings.get("LEARNING_ITEMS_PIPELINE_DB_URL")
        if not db_url:
            db_url = os.getenv("DATABASE_URL", "sqlite:///data/app.db")
        
        batch_size = crawler.settings.getint("LEARNING_ITEMS_BATCH_SIZE", 50)
        
        return cls(db_url=db_url, batch_size=batch_size)
    
    def open_spider(self, spider):
        """Initialize database connection when spider starts"""
        logger.info(f"Opening pipeline with DB: {self.db_url}")
        
        try:
            # Adjust path for SQLite relative to project root
            if self.db_url.startswith("sqlite:///") and not self.db_url.startswith("sqlite:////"):
                # Relative path - adjust to be from project root
                db_path = self.db_url.replace("sqlite:///", "")
                project_root = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
                abs_db_path = os.path.join(project_root, db_path)
                self.db_url = f"sqlite:///{abs_db_path}"
            
            self.engine = create_engine(self.db_url, pool_pre_ping=True)
            self.SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=self.engine)
            
            logger.info("Database connection established successfully")
        except Exception as e:
            logger.error(f"Failed to connect to database: {e}")
            raise
    
    def close_spider(self, spider):
        """Flush remaining batch and log stats when spider closes"""
        # Flush any remaining items
        if self.batch:
            self._flush_batch(spider)
        
        # Log final stats
        logger.info(
            f"Spider {spider.name} finished. "
            f"Stats: processed={self.stats['processed']}, "
            f"created={self.stats['created']}, "
            f"updated={self.stats['updated']}, "
            f"errors={self.stats['errors']}"
        )
    
    def process_item(self, item, spider):
        """Process a single item - add to batch and flush if needed"""
        try:
            # Convert item to dict for DB
            item_dict = self._item_to_dict(item)
            
            # Validate required fields
            if not self._validate_item(item_dict):
                logger.warning(f"Invalid item, skipping: {item_dict}")
                self.stats["errors"] += 1
                return item
            
            # Add to batch
            self.batch.append(item_dict)
            self.stats["processed"] += 1
            
            # Flush if batch is full
            if len(self.batch) >= self.batch_size:
                self._flush_batch(spider)
            
            return item
            
        except Exception as e:
            logger.error(f"Error processing item: {e}")
            self.stats["errors"] += 1
            return item
    
    def _item_to_dict(self, item) -> Dict[str, Any]:
        """Convert Scrapy item to database-ready dictionary"""
        # Handle LearningItem types
        if hasattr(item, "to_db_dict"):
            return item.to_db_dict()
        
        # Handle regular dict-like items
        return dict(item)
    
    def _validate_item(self, item_dict: Dict[str, Any]) -> bool:
        """Validate that item has required fields"""
        required_fields = ["item_type", "title", "provider", "url", "source_domain"]
        
        for field in required_fields:
            if not item_dict.get(field):
                logger.warning(f"Missing required field: {field}")
                return False
        
        # Validate item_type
        valid_types = ["certification", "resource", "project"]
        if item_dict.get("item_type") not in valid_types:
            logger.warning(f"Invalid item_type: {item_dict.get('item_type')}")
            return False
        
        return True
    
    def _flush_batch(self, spider):
        """Write batch of items to database"""
        if not self.batch:
            return
        
        db: Session = None
        try:
            db = self.SessionLocal()
            
            created_count = 0
            updated_count = 0
            
            for item_data in self.batch:
                try:
                    result = LearningItemCRUD.upsert_learning_item(db, item_data)
                    # Check if item was created or updated
                    existing = LearningItemCRUD.get_by_url(db, item_data["url"])
                    if existing.created_at == existing.last_verified_at:
                        created_count += 1
                    else:
                        updated_count += 1
                        
                except Exception as e:
                    logger.error(f"Error upserting item {item_data.get('title', 'unknown')}: {e}")
                    self.stats["errors"] += 1
                    continue
            
            self.stats["created"] += created_count
            self.stats["updated"] += updated_count
            
            logger.info(
                f"Flushed batch of {len(self.batch)} items. "
                f"Created: {created_count}, Updated: {updated_count}"
            )
            
        except Exception as e:
            logger.error(f"Error flushing batch: {e}")
            self.stats["errors"] += len(self.batch)
            
        finally:
            if db:
                db.close()
            
            # Clear batch regardless of success/failure
            self.batch = []


class DuplicateFilterPipeline:
    """
    Pipeline to filter out duplicate items based on URL.
    Uses in-memory set for performance - URLs seen in current spider run.
    """
    
    def __init__(self):
        self.seen_urls: set = set()
    
    def open_spider(self, spider):
        self.seen_urls = set()
    
    def process_item(self, item, spider):
        url = item.get("url", "")
        
        if not url:
            logger.warning("Item has no URL, allowing through")
            return item
        
        if url in self.seen_urls:
            logger.debug(f"Duplicate URL filtered: {url}")
            raise Exception(f"Duplicate item: {url}")
        
        self.seen_urls.add(url)
        return item
