import asyncio
import json
from app.services.linkedin_playwright_adapter import scrape_linkedin_jobs
from app.services.scraper_browser_pool import get_browser_pool

async def test_linkedin_descriptions():
    print("Starting browser pool...")
    pool = get_browser_pool()
    await pool.start()
    
    print("Scraping LinkedIn jobs via Playwright Fallback...")
    try:
        jobs = await scrape_linkedin_jobs(
            keywords="Frontend Developer",
            location="United States",
            max_results=5
        )
        print(f"Scraped {len(jobs)} jobs.")
        
        for idx, job in enumerate(jobs):
            print(f"\n--- Job {idx+1} ---")
            print(f"Title: {job.get('title')}")
            print(f"Company: {job.get('company')}")
            print(f"Location: {job.get('location')}")
            print(f"URL: {job.get('job_url')}")
            desc = job.get('description', '')
            print(f"Description length: {len(desc)}")
            print(f"Description preview: {desc[:200]}...")
            if not desc:
                print("WARNING: Job description is empty!")
                
    finally:
        print("Stopping browser pool...")
        await pool.stop()

if __name__ == "__main__":
    asyncio.run(test_linkedin_descriptions())
