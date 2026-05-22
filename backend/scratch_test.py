import asyncio
from app.services.job_search_service import scrape_jobs

async def test():
    jobs = await scrape_jobs(
        field="Software Engineer",
        category="Engineering",
        experience="0 - 1 year",
        country="US",
        job_type="fulltime",
        work_mode="remote",
        results_wanted=5
    )
    for j in jobs:
        if j['source'] == 'linkedin':
            print(f"LinkedIn Job: {j['title']}, Has Description: {bool(j['description'])}")
            print(f"Description sample: {j['description'][:50]}...")

if __name__ == "__main__":
    asyncio.run(test())
