"""
Diverse Platform Resource Catalog for Gap Analysis

Provides platform-diverse learning resources across:
- LinkedIn Learning
- edX
- Udemy
- Coursera
- Official Documentation

Uses search URLs when exact course URLs cannot be guaranteed.
Enforces platform diversity and credibility guardrails.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Set, Tuple
from enum import Enum
import re
from urllib.parse import urlparse


class PlatformType(str, Enum):
    """Learning platforms"""
    LINKEDIN_LEARNING = "linkedin_learning"
    EDX = "edx"
    UDEMY = "udemy"
    COURSERA = "coursera"
    OFFICIAL_DOCS = "official_docs"
    OTHER = "other"


class ContentLevel(str, Enum):
    """Content difficulty level"""
    BEGINNER = "beginner"
    INTERMEDIATE = "intermediate"
    ADVANCED = "advanced"


class ContentType(str, Enum):
    """Type of learning content"""
    COURSE = "course"
    DOCS = "docs"
    LAB = "lab"
    TUTORIAL = "tutorial"
    SPECIALIZATION = "specialization"


@dataclass
class DiverseResource:
    """A learning resource from a specific platform"""
    skill_tag: str
    title: str
    platform: PlatformType
    url: str
    content_type: ContentType
    level: ContentLevel
    credibility_reason: str
    is_search_url: bool = False
    estimated_duration: str = ""
    
    def to_dict(self) -> Dict:
        return {
            "skill_tag": self.skill_tag,
            "title": self.title,
            "platform": self.platform.value,
            "url": self.url,
            "content_type": self.content_type.value,
            "level": self.level.value,
            "credibility_reason": self.credibility_reason,
            "is_search_url": self.is_search_url,
            "estimated_duration": self.estimated_duration,
        }


# ═══════════════════════════════════════════════════════════════════════════════
# CREDIBLE DOMAIN WHITELIST
# ═══════════════════════════════════════════════════════════════════════════════

ALLOWED_DOMAINS: Set[str] = {
    # Official Documentation
    "docs.python.org", "python.org",
    "developer.mozilla.org", "mdn.dev",
    "docs.microsoft.com", "learn.microsoft.com",
    "cloud.google.com", "developers.google.com",
    "docs.aws.amazon.com", "aws.amazon.com",
    "kubernetes.io", "docs.docker.com",
    "react.dev", "nextjs.org", "vuejs.org", "angular.io",
    "nodejs.org", "typescriptlang.org",
    "docs.github.com", "git-scm.com",
    "postgresql.org", "mysql.com", "mongodb.com", "redis.io",
    "tensorflow.org", "pytorch.org", "scikit-learn.org",
    "pandas.pydata.org", "numpy.org",
    "huggingface.co", "langchain.com", "docs.llamaindex.ai",
    "help.tableau.com", "tableau.com",
    "learn.microsoft.com", "powerbi.microsoft.com",
    "go.dev", "rust-lang.org",
    
    # Course Platforms
    "coursera.org", "www.coursera.org",
    "edx.org", "www.edx.org", "learning.edx.org",
    "udemy.com", "www.udemy.com",
    "linkedin.com", "www.linkedin.com", "learning.linkedin.com",
    
    # Supplementary
    "kaggle.com", "colab.research.google.com",
    "freecodecamp.org", "codecademy.com",
    "w3schools.com", "tutorialspoint.com",
    "realpython.com", "fireship.io",
}


# ═══════════════════════════════════════════════════════════════════════════════
# PLATFORM SEARCH URL BUILDERS
# ═══════════════════════════════════════════════════════════════════════════════

def build_search_url(platform: PlatformType, query: str) -> Tuple[str, bool]:
    """
    Build a search URL for a platform.
    Returns (url, is_search_url).
    """
    encoded_query = query.replace(" ", "%20")
    
    if platform == PlatformType.LINKEDIN_LEARNING:
        return f"https://www.linkedin.com/learning/search?keywords={encoded_query}", True
    
    elif platform == PlatformType.EDX:
        return f"https://www.edx.org/search?q={encoded_query}", True
    
    elif platform == PlatformType.UDEMY:
        # Udemy uses + for spaces in search
        udemy_query = query.replace(" ", "%20")
        return f"https://www.udemy.com/courses/search/?q={udemy_query}&sort=relevance", True
    
    elif platform == PlatformType.COURSERA:
        return f"https://www.coursera.org/courses?query={encoded_query}", True
    
    return "", False


def get_official_docs_url(skill: str) -> Optional[str]:
    """Get official documentation URL for known skills/tools."""
    docs_map = {
        # Programming Languages
        "python": "https://docs.python.org/3/",
        "javascript": "https://developer.mozilla.org/en-US/docs/Web/JavaScript",
        "typescript": "https://www.typescriptlang.org/docs/",
        "java": "https://docs.oracle.com/en/java/",
        "go": "https://go.dev/doc/",
        "rust": "https://www.rust-lang.org/learn",
        
        # Web Frameworks
        "react": "https://react.dev/",
        "next.js": "https://nextjs.org/docs",
        "vue": "https://vuejs.org/guide/",
        "angular": "https://angular.io/docs",
        "svelte": "https://svelte.dev/docs",
        "node.js": "https://nodejs.org/docs/",
        "express": "https://expressjs.com/en/api.html",
        "django": "https://docs.djangoproject.com/",
        "flask": "https://flask.palletsprojects.com/",
        
        # Databases
        "sql": "https://dev.mysql.com/doc/",
        "postgresql": "https://www.postgresql.org/docs/",
        "mongodb": "https://www.mongodb.com/docs/",
        "redis": "https://redis.io/docs/",
        
        # Cloud & DevOps
        "aws": "https://docs.aws.amazon.com/",
        "azure": "https://learn.microsoft.com/en-us/azure/",
        "gcp": "https://cloud.google.com/docs",
        "docker": "https://docs.docker.com/",
        "kubernetes": "https://kubernetes.io/docs/",
        "terraform": "https://developer.hashicorp.com/terraform/docs",
        
        # Data & ML
        "pandas": "https://pandas.pydata.org/docs/",
        "numpy": "https://numpy.org/doc/",
        "tensorflow": "https://www.tensorflow.org/api_docs",
        "pytorch": "https://pytorch.org/docs/",
        "scikit-learn": "https://scikit-learn.org/stable/",
        "tableau": "https://help.tableau.com/",
        "power bi": "https://learn.microsoft.com/en-us/power-bi/",
        
        # AI/ML Modern
        "langchain": "https://python.langchain.com/docs/",
        "huggingface": "https://huggingface.co/docs",
        "openai": "https://platform.openai.com/docs",
        "vector db": "https://weaviate.io/developers/",
    }
    
    skill_lower = skill.lower()
    return docs_map.get(skill_lower)


# ═══════════════════════════════════════════════════════════════════════════════
# CURATED RESOURCE CATALOG BY SKILL
# ═══════════════════════════════════════════════════════════════════════════════

DIVERSE_RESOURCES_CATALOG: Dict[str, List[DiverseResource]] = {
    # Data Analysis & Visualization
    "tableau": [
        DiverseResource(
            skill_tag="tableau",
            title="Tableau Essential Training",
            platform=PlatformType.LINKEDIN_LEARNING,
            url="https://www.linkedin.com/learning/search?keywords=tableau%20essential",
            content_type=ContentType.COURSE,
            level=ContentLevel.BEGINNER,
            credibility_reason="LinkedIn Learning official Tableau curriculum",
            is_search_url=True,
            estimated_duration="4-6 hours",
        ),
        DiverseResource(
            skill_tag="tableau",
            title="Data Visualization with Tableau",
            platform=PlatformType.COURSERA,
            url="https://www.coursera.org/courses?query=tableau%20visualization",
            content_type=ContentType.SPECIALIZATION,
            level=ContentLevel.INTERMEDIATE,
            credibility_reason="University-backed data viz curriculum",
            is_search_url=True,
            estimated_duration="3-6 months",
        ),
        DiverseResource(
            skill_tag="tableau",
            title="Tableau Desktop Certified Associate Prep",
            platform=PlatformType.UDEMY,
            url="https://www.udemy.com/courses/search/?q=tableau%20certified&sort=relevance",
            content_type=ContentType.COURSE,
            level=ContentLevel.INTERMEDIATE,
            credibility_reason="Exam prep from top-rated instructors",
            is_search_url=True,
            estimated_duration="10-15 hours",
        ),
        DiverseResource(
            skill_tag="tableau",
            title="Tableau Help & Documentation",
            platform=PlatformType.OFFICIAL_DOCS,
            url="https://help.tableau.com/",
            content_type=ContentType.DOCS,
            level=ContentLevel.BEGINNER,
            credibility_reason="Official Tableau documentation",
            is_search_url=False,
        ),
    ],
    
    "power bi": [
        DiverseResource(
            skill_tag="power bi",
            title="Power BI Essential Training",
            platform=PlatformType.LINKEDIN_LEARNING,
            url="https://www.linkedin.com/learning/search?keywords=power%20bi",
            content_type=ContentType.COURSE,
            level=ContentLevel.BEGINNER,
            credibility_reason="Microsoft-aligned curriculum",
            is_search_url=True,
            estimated_duration="4-5 hours",
        ),
        DiverseResource(
            skill_tag="power bi",
            title="Analyzing and Visualizing Data with Power BI",
            platform=PlatformType.EDX,
            url="https://www.edx.org/search?q=power%20bi",
            content_type=ContentType.COURSE,
            level=ContentLevel.INTERMEDIATE,
            credibility_reason="Microsoft official course on edX",
            is_search_url=True,
            estimated_duration="6 weeks",
        ),
        DiverseResource(
            skill_tag="power bi",
            title="Microsoft Power BI Desktop for Business Intelligence",
            platform=PlatformType.UDEMY,
            url="https://www.udemy.com/courses/search/?q=power%20bi%20business%20intelligence",
            content_type=ContentType.COURSE,
            level=ContentLevel.INTERMEDIATE,
            credibility_reason="Bestseller BI course",
            is_search_url=True,
            estimated_duration="18 hours",
        ),
        DiverseResource(
            skill_tag="power bi",
            title="Power BI Documentation",
            platform=PlatformType.OFFICIAL_DOCS,
            url="https://learn.microsoft.com/en-us/power-bi/",
            content_type=ContentType.DOCS,
            level=ContentLevel.BEGINNER,
            credibility_reason="Official Microsoft documentation",
            is_search_url=False,
        ),
    ],
    
    "sql": [
        DiverseResource(
            skill_tag="sql",
            title="SQL Essential Training",
            platform=PlatformType.LINKEDIN_LEARNING,
            url="https://www.linkedin.com/learning/search?keywords=sql%20essential",
            content_type=ContentType.COURSE,
            level=ContentLevel.BEGINNER,
            credibility_reason="Comprehensive SQL fundamentals",
            is_search_url=True,
            estimated_duration="3-4 hours",
        ),
        DiverseResource(
            skill_tag="sql",
            title="SQL for Data Science",
            platform=PlatformType.COURSERA,
            url="https://www.coursera.org/learn/sql-for-data-science",
            content_type=ContentType.COURSE,
            level=ContentLevel.BEGINNER,
            credibility_reason="UC Davis course, highly rated",
            is_search_url=False,
            estimated_duration="4 weeks",
        ),
        DiverseResource(
            skill_tag="sql",
            title="The Complete SQL Bootcamp",
            platform=PlatformType.UDEMY,
            url="https://www.udemy.com/course/the-complete-sql-bootcamp/",
            content_type=ContentType.COURSE,
            level=ContentLevel.BEGINNER,
            credibility_reason="Jose Portilla's bestseller",
            is_search_url=False,
            estimated_duration="9 hours",
        ),
        DiverseResource(
            skill_tag="sql",
            title="MySQL Documentation",
            platform=PlatformType.OFFICIAL_DOCS,
            url="https://dev.mysql.com/doc/",
            content_type=ContentType.DOCS,
            level=ContentLevel.INTERMEDIATE,
            credibility_reason="Official MySQL reference",
            is_search_url=False,
        ),
    ],
    
    "python": [
        DiverseResource(
            skill_tag="python",
            title="Python Essential Training",
            platform=PlatformType.LINKEDIN_LEARNING,
            url="https://www.linkedin.com/learning/search?keywords=python%20essential",
            content_type=ContentType.COURSE,
            level=ContentLevel.BEGINNER,
            credibility_reason="Bill Weinman's comprehensive intro",
            is_search_url=True,
            estimated_duration="5 hours",
        ),
        DiverseResource(
            skill_tag="python",
            title="Python for Everybody Specialization",
            platform=PlatformType.COURSERA,
            url="https://www.coursera.org/specializations/python",
            content_type=ContentType.SPECIALIZATION,
            level=ContentLevel.BEGINNER,
            credibility_reason="University of Michigan, Dr. Chuck",
            is_search_url=False,
            estimated_duration="8 months",
        ),
        DiverseResource(
            skill_tag="python",
            title="Introduction to Computer Science and Programming Using Python",
            platform=PlatformType.EDX,
            url="https://www.edx.org/course/introduction-to-computer-science-and-programming-7",
            content_type=ContentType.COURSE,
            level=ContentLevel.INTERMEDIATE,
            credibility_reason="MIT 6.00.1x, rigorous CS foundation",
            is_search_url=False,
            estimated_duration="9 weeks",
        ),
        DiverseResource(
            skill_tag="python",
            title="Python Documentation",
            platform=PlatformType.OFFICIAL_DOCS,
            url="https://docs.python.org/3/",
            content_type=ContentType.DOCS,
            level=ContentLevel.INTERMEDIATE,
            credibility_reason="Official Python docs",
            is_search_url=False,
        ),
    ],
    
    "machine learning": [
        DiverseResource(
            skill_tag="machine learning",
            title="Machine Learning",
            platform=PlatformType.COURSERA,
            url="https://www.coursera.org/learn/machine-learning",
            content_type=ContentType.COURSE,
            level=ContentLevel.BEGINNER,
            credibility_reason="Andrew Ng's Stanford classic",
            is_search_url=False,
            estimated_duration="11 weeks",
        ),
        DiverseResource(
            skill_tag="machine learning",
            title="Machine Learning A-Z",
            platform=PlatformType.UDEMY,
            url="https://www.udemy.com/course/machinelearning/",
            content_type=ContentType.COURSE,
            level=ContentLevel.BEGINNER,
            credibility_reason="Kirill Eremenko's bestseller",
            is_search_url=False,
            estimated_duration="42 hours",
        ),
        DiverseResource(
            skill_tag="machine learning",
            title="Machine Learning with Python: A Practical Introduction",
            platform=PlatformType.EDX,
            url="https://www.edx.org/search?q=machine%20learning%20python",
            content_type=ContentType.COURSE,
            level=ContentLevel.INTERMEDIATE,
            credibility_reason="IBM course on edX",
            is_search_url=True,
            estimated_duration="5 weeks",
        ),
        DiverseResource(
            skill_tag="machine learning",
            title="Machine Learning Crash Course",
            platform=PlatformType.OFFICIAL_DOCS,
            url="https://developers.google.com/machine-learning/crash-course",
            content_type=ContentType.TUTORIAL,
            level=ContentLevel.BEGINNER,
            credibility_reason="Google's free ML course",
            is_search_url=False,
        ),
    ],
    
    "react": [
        DiverseResource(
            skill_tag="react",
            title="React.js Essential Training",
            platform=PlatformType.LINKEDIN_LEARNING,
            url="https://www.linkedin.com/learning/search?keywords=react%20essential",
            content_type=ContentType.COURSE,
            level=ContentLevel.BEGINNER,
            credibility_reason="Eve Porcello's React fundamentals",
            is_search_url=True,
            estimated_duration="2 hours",
        ),
        DiverseResource(
            skill_tag="react",
            title="Full-Stack Web Development with React",
            platform=PlatformType.COURSERA,
            url="https://www.coursera.org/learn/react",
            content_type=ContentType.COURSE,
            level=ContentLevel.INTERMEDIATE,
            credibility_reason="HKUST full-stack specialization",
            is_search_url=False,
            estimated_duration="4 weeks",
        ),
        DiverseResource(
            skill_tag="react",
            title="React - The Complete Guide",
            platform=PlatformType.UDEMY,
            url="https://www.udemy.com/course/react-the-complete-guide-incl-redux/",
            content_type=ContentType.COURSE,
            level=ContentLevel.BEGINNER,
            credibility_reason="Academind/Maximilian Schwarzmüller",
            is_search_url=False,
            estimated_duration="49 hours",
        ),
        DiverseResource(
            skill_tag="react",
            title="React Documentation",
            platform=PlatformType.OFFICIAL_DOCS,
            url="https://react.dev/",
            content_type=ContentType.DOCS,
            level=ContentLevel.BEGINNER,
            credibility_reason="Official React docs",
            is_search_url=False,
        ),
    ],
    
    "aws": [
        DiverseResource(
            skill_tag="aws",
            title="AWS Essential Training for Developers",
            platform=PlatformType.LINKEDIN_LEARNING,
            url="https://www.linkedin.com/learning/search?keywords=aws%20essential",
            content_type=ContentType.COURSE,
            level=ContentLevel.BEGINNER,
            credibility_reason="Developer-focused AWS overview",
            is_search_url=True,
            estimated_duration="4 hours",
        ),
        DiverseResource(
            skill_tag="aws",
            title="AWS Cloud Practitioner Essentials",
            platform=PlatformType.COURSERA,
            url="https://www.coursera.org/learn/aws-cloud-practitioner-essentials",
            content_type=ContentType.COURSE,
            level=ContentLevel.BEGINNER,
            credibility_reason="AWS official on Coursera",
            is_search_url=False,
            estimated_duration="7 hours",
        ),
        DiverseResource(
            skill_tag="aws",
            title="Ultimate AWS Certified Solutions Architect Associate",
            platform=PlatformType.UDEMY,
            url="https://www.udemy.com/course/aws-certified-solutions-architect-associate-saa-c03/",
            content_type=ContentType.COURSE,
            level=ContentLevel.INTERMEDIATE,
            credibility_reason="Stephane Maarek's SAA course",
            is_search_url=False,
            estimated_duration="27 hours",
        ),
        DiverseResource(
            skill_tag="aws",
            title="AWS Documentation",
            platform=PlatformType.OFFICIAL_DOCS,
            url="https://docs.aws.amazon.com/",
            content_type=ContentType.DOCS,
            level=ContentLevel.INTERMEDIATE,
            credibility_reason="Official AWS docs",
            is_search_url=False,
        ),
    ],
    
    "docker": [
        DiverseResource(
            skill_tag="docker",
            title="Learning Docker",
            platform=PlatformType.LINKEDIN_LEARNING,
            url="https://www.linkedin.com/learning/search?keywords=docker",
            content_type=ContentType.COURSE,
            level=ContentLevel.BEGINNER,
            credibility_reason="Container fundamentals",
            is_search_url=True,
            estimated_duration="3 hours",
        ),
        DiverseResource(
            skill_tag="docker",
            title="Docker for Developers",
            platform=PlatformType.EDX,
            url="https://www.edx.org/search?q=docker",
            content_type=ContentType.COURSE,
            level=ContentLevel.INTERMEDIATE,
            credibility_reason="Linux Foundation course",
            is_search_url=True,
            estimated_duration="8 weeks",
        ),
        DiverseResource(
            skill_tag="docker",
            title="Docker Mastery: with Kubernetes + Swarm",
            platform=PlatformType.UDEMY,
            url="https://www.udemy.com/course/docker-mastery/",
            content_type=ContentType.COURSE,
            level=ContentLevel.INTERMEDIATE,
            credibility_reason="Bret Fisher's Docker course",
            is_search_url=False,
            estimated_duration="21 hours",
        ),
        DiverseResource(
            skill_tag="docker",
            title="Docker Documentation",
            platform=PlatformType.OFFICIAL_DOCS,
            url="https://docs.docker.com/",
            content_type=ContentType.DOCS,
            level=ContentLevel.BEGINNER,
            credibility_reason="Official Docker docs",
            is_search_url=False,
        ),
    ],
    
    "kubernetes": [
        DiverseResource(
            skill_tag="kubernetes",
            title="Kubernetes Essential Training",
            platform=PlatformType.LINKEDIN_LEARNING,
            url="https://www.linkedin.com/learning/search?keywords=kubernetes",
            content_type=ContentType.COURSE,
            level=ContentLevel.INTERMEDIATE,
            credibility_reason="Orchestration fundamentals",
            is_search_url=True,
            estimated_duration="3 hours",
        ),
        DiverseResource(
            skill_tag="kubernetes",
            title="Introduction to Kubernetes",
            platform=PlatformType.EDX,
            url="https://www.edx.org/course/introduction-to-kubernetes",
            content_type=ContentType.COURSE,
            level=ContentLevel.BEGINNER,
            credibility_reason="Linux Foundation official",
            is_search_url=False,
            estimated_duration="6 weeks",
        ),
        DiverseResource(
            skill_tag="kubernetes",
            title="Certified Kubernetes Administrator (CKA)",
            platform=PlatformType.UDEMY,
            url="https://www.udemy.com/course/certified-kubernetes-administrator-with-practice-tests/",
            content_type=ContentType.COURSE,
            level=ContentLevel.ADVANCED,
            credibility_reason="Mumshad Mannambeth's CKA prep",
            is_search_url=False,
            estimated_duration="23 hours",
        ),
        DiverseResource(
            skill_tag="kubernetes",
            title="Kubernetes Documentation",
            platform=PlatformType.OFFICIAL_DOCS,
            url="https://kubernetes.io/docs/",
            content_type=ContentType.DOCS,
            level=ContentLevel.INTERMEDIATE,
            credibility_reason="Official K8s docs",
            is_search_url=False,
        ),
    ],
}


# ═══════════════════════════════════════════════════════════════════════════════
# VALIDATION FUNCTIONS
# ═══════════════════════════════════════════════════════════════════════════════

def validate_url(url: str) -> Tuple[bool, str]:
    """
    Validate a URL.
    Returns (is_valid, reason).
    """
    if not url:
        return False, "Empty URL"
    
    try:
        parsed = urlparse(url)
        
        # Check scheme
        if parsed.scheme not in ("http", "https"):
            return False, f"Invalid scheme: {parsed.scheme}"
        
        # Check domain
        domain = parsed.netloc.lower()
        if not domain:
            return False, "No domain found"
        
        # Check against whitelist
        domain_allowed = any(
            domain == allowed or domain.endswith(f".{allowed}")
            for allowed in ALLOWED_DOMAINS
        )
        
        if not domain_allowed:
            return False, f"Domain not in whitelist: {domain}"
        
        return True, "Valid"
        
    except Exception as e:
        return False, f"Parse error: {str(e)}"


def check_duplicate_urls(resources: List[DiverseResource]) -> List[DiverseResource]:
    """Remove duplicate URLs from resource list."""
    seen_urls: Set[str] = set()
    unique_resources: List[DiverseResource] = []
    
    for res in resources:
        normalized_url = res.url.lower().rstrip("/")
        if normalized_url not in seen_urls:
            seen_urls.add(normalized_url)
            unique_resources.append(res)
    
    return unique_resources


def enforce_platform_diversity(
    resources: List[DiverseResource],
    min_platforms: int = 3,
    max_per_platform: int = 4,
) -> List[DiverseResource]:
    """
    Enforce platform diversity in resource list.
    Ensures at least min_platforms are represented.
    Limits max_per_platform per platform.
    """
    if len(resources) <= max_per_platform:
        return resources
    
    # First pass: group by platform
    by_platform: Dict[PlatformType, List[DiverseResource]] = {}
    for res in resources:
        if res.platform not in by_platform:
            by_platform[res.platform] = []
        by_platform[res.platform].append(res)
    
    # Check if we have enough diversity
    if len(by_platform) >= min_platforms:
        # Limit each platform and interleave
        diverse_resources: List[DiverseResource] = []
        platform_iterators = {
            platform: iter(items) 
            for platform, items in by_platform.items()
        }
        platform_counts: Dict[PlatformType, int] = {p: 0 for p in by_platform}
        
        # Round-robin selection from each platform
        while len(diverse_resources) < len(resources):
            added_any = False
            for platform in list(platform_iterators.keys()):
                if platform_counts[platform] < max_per_platform:
                    try:
                        diverse_resources.append(next(platform_iterators[platform]))
                        platform_counts[platform] += 1
                        added_any = True
                    except StopIteration:
                        continue
            if not added_any:
                break
        
        return diverse_resources
    
    # Not enough diversity, return limited resources
    return resources[:20]


def get_resources_for_skill(
    skill: str,
    max_per_skill: int = 4,
    require_diversity: bool = True,
) -> List[DiverseResource]:
    """
    Get platform-diverse resources for a skill.
    
    Args:
        skill: The skill name
        max_per_skill: Max resources to return per skill
        require_diversity: Whether to enforce platform diversity
    
    Returns:
        List of validated DiverseResource objects
    """
    skill_lower = skill.lower()
    
    # Get from catalog
    resources = DIVERSE_RESOURCES_CATALOG.get(skill_lower, [])
    
    # If not in catalog, generate search URLs
    if not resources:
        resources = generate_fallback_resources(skill)
    
    # Validate all URLs
    valid_resources = []
    for res in resources:
        is_valid, reason = validate_url(res.url)
        if is_valid:
            valid_resources.append(res)
    
    # Remove duplicates
    valid_resources = check_duplicate_urls(valid_resources)
    
    # Enforce platform diversity
    if require_diversity:
        valid_resources = enforce_platform_diversity(valid_resources)
    
    # Limit per skill
    return valid_resources[:max_per_skill]


def generate_fallback_resources(skill: str) -> List[DiverseResource]:
    """
    Generate fallback resources using search URLs when not in catalog.
    Ensures all 4 major platforms + docs are represented when possible.
    """
    resources = []
    skill_lower = skill.lower()
    
    # Check for official docs first
    docs_url = get_official_docs_url(skill)
    if docs_url:
        resources.append(DiverseResource(
            skill_tag=skill,
            title=f"{skill.title()} Official Documentation",
            platform=PlatformType.OFFICIAL_DOCS,
            url=docs_url,
            content_type=ContentType.DOCS,
            level=ContentLevel.BEGINNER,
            credibility_reason=f"Official {skill} documentation",
            is_search_url=False,
        ))
    
    # Add search URLs for each platform
    platforms = [
        (PlatformType.COURSERA, ContentLevel.BEGINNER),
        (PlatformType.UDEMY, ContentLevel.INTERMEDIATE),
        (PlatformType.LINKEDIN_LEARNING, ContentLevel.BEGINNER),
        (PlatformType.EDX, ContentLevel.INTERMEDIATE),
    ]
    
    for platform, default_level in platforms:
        url, is_search = build_search_url(platform, skill)
        if url:
            resources.append(DiverseResource(
                skill_tag=skill,
                title=f"{skill.title()} on {platform.value.replace('_', ' ').title()}",
                platform=platform,
                url=url,
                content_type=ContentType.COURSE,
                level=default_level,
                credibility_reason=f"Search {platform.value} for {skill} courses",
                is_search_url=is_search,
            ))
    
    return resources


def get_resources_for_skills(
    skills: List[str],
    max_per_skill: int = 4,
    total_max: int = 20,
) -> List[DiverseResource]:
    """
    Get platform-diverse resources for multiple skills.
    
    Args:
        skills: List of skill names
        max_per_skill: Max resources per individual skill
        total_max: Maximum total resources to return
    
    Returns:
        Combined, validated, diverse resource list
    """
    all_resources: List[DiverseResource] = []
    
    # Get resources for each skill
    for skill in skills[:8]:  # Limit to top 8 skills
        skill_resources = get_resources_for_skill(skill, max_per_skill)
        
        # Add relevance reason based on skill
        for res in skill_resources:
            if not res.credibility_reason or "Search" in res.credibility_reason:
                res.credibility_reason = f"Relevant for {skill} skill gap"
        
        all_resources.extend(skill_resources)
    
    # Remove duplicates
    all_resources = check_duplicate_urls(all_resources)
    
    # Enforce overall platform diversity
    all_resources = enforce_platform_diversity(all_resources, min_platforms=3)
    
    return all_resources[:total_max]


# ═══════════════════════════════════════════════════════════════════════════════
# EXPORT FOR INTEGRATION
# ═══════════════════════════════════════════════════════════════════════════════

def convert_to_catalog_resource_format(
    diverse_resources: List[DiverseResource]
) -> List[Dict]:
    """Convert to format compatible with existing gap analysis system."""
    from app.services.enhanced_gap_catalog import CatalogResource, ResourceType, CostType
    
    converted = []
    for res in diverse_resources:
        # Map content type to resource type
        type_mapping = {
            ContentType.COURSE: ResourceType.COURSE,
            ContentType.DOCS: ResourceType.OFFICIAL_DOCS,
            ContentType.LAB: ResourceType.HANDS_ON_LAB,
            ContentType.TUTORIAL: ResourceType.TUTORIAL,
            ContentType.SPECIALIZATION: ResourceType.COURSE,
        }
        
        # Determine cost (docs usually free, courses vary)
        cost = CostType.FREE if res.platform == PlatformType.OFFICIAL_DOCS else CostType.FREEMIUM
        
        converted.append(CatalogResource(
            name=res.title,
            url=res.url,
            resource_type=type_mapping.get(res.content_type, ResourceType.COURSE),
            provider=res.platform.value.replace("_", " ").title(),
            updated_year=2026,
            cost=cost,
            why=res.credibility_reason,
            duration=res.estimated_duration,
        ).to_dict())
    
    return converted


__all__ = [
    "DiverseResource",
    "PlatformType",
    "ContentLevel",
    "ContentType",
    "get_resources_for_skill",
    "get_resources_for_skills",
    "validate_url",
    "check_duplicate_urls",
    "enforce_platform_diversity",
    "convert_to_catalog_resource_format",
    "ALLOWED_DOMAINS",
]
