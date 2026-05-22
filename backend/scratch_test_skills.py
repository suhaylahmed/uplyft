import asyncio
from app.services.job_search_service import scrape_jobs

async def test():
    jobs = await scrape_jobs(
        field="AI ML Engineer Python PyTorch",
        category="Engineering",
        experience="1 - 3 years",
        country="US",
        job_type="fulltime",
        work_mode="remote",
        results_wanted=5
    )
    for j in jobs:
        print(f"[{j['source']}] {j['title']} at {j['company']}")
        print(f"Description length: {len(j['description'])}")

if __name__ == "__main__":
    asyncio.run(test())
