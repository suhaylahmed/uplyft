import asyncio
import time
from app.services.job_search_service import scrape_jobs

async def test_time(results):
    start = time.time()
    await scrape_jobs(
        field="AI ML Engineer", category="Engineering", experience="1 - 3 years",
        country="US", job_type="all", work_mode="all", results_wanted=results
    )
    print(f"Time for results_wanted={results}: {time.time() - start:.2f} seconds")

if __name__ == "__main__":
    asyncio.run(test_time(50))
