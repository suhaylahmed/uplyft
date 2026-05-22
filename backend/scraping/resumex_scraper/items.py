# Define here the models for your scraped items
#
# See documentation in:
# https://docs.scrapy.org/en/latest/topics/items.html

import scrapy


class LearningItem(scrapy.Item):
    """
    Item representing a learning resource, certification, or project idea.
    Maps directly to the learning_items database table.
    """
    
    # Required fields
    item_type = scrapy.Field()  # "certification" | "resource" | "project"
    title = scrapy.Field()
    provider = scrapy.Field()
    url = scrapy.Field()
    source_domain = scrapy.Field()
    
    # Optional content fields
    summary = scrapy.Field()
    tags = scrapy.Field()  # List of strings
    level = scrapy.Field()  # "beginner" | "intermediate" | "advanced"
    
    # Practical info
    cost = scrapy.Field()  # "free" | "paid" | "freemium"
    duration = scrapy.Field()  # e.g., "3 months", "40 hours"
    
    # Quality signals
    popularity_signals = scrapy.Field()  # Dict with stars, forks, enrollments, etc.
    
    def to_db_dict(self) -> dict:
        """Convert item to dictionary suitable for database insertion"""
        return {
            "item_type": self.get("item_type"),
            "title": self.get("title"),
            "provider": self.get("provider"),
            "url": self.get("url"),
            "summary": self.get("summary"),
            "tags": self.get("tags", []),
            "level": self.get("level"),
            "cost": self.get("cost"),
            "duration": self.get("duration"),
            "popularity_signals": self.get("popularity_signals", {}),
            "source_domain": self.get("source_domain"),
        }


class CertificationItem(LearningItem):
    """Specialized item for certifications"""
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self["item_type"] = "certification"


class ResourceItem(LearningItem):
    """Specialized item for learning resources (docs, tutorials)"""
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self["item_type"] = "resource"


class ProjectItem(LearningItem):
    """Specialized item for project ideas"""
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self["item_type"] = "project"
