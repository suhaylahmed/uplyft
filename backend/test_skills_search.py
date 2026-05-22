import asyncio
from app.services.job_search_service import scrape_jobs

async def run_test():
    # Example 1: Without strict match (Toggle OFF)
    print("Testing with Toggle OFF (Base Title: Software Engineer)...")
    try:
        jobs_off = await asyncio.wait_for(
            scrape_jobs(
                field="Software Engineer",
                category="",
                experience="",
                country="US",
                job_type="all",
                work_mode="all",
                results_wanted=30,
            ),
            timeout=120.0
        )
        print(f"Total jobs returned with Toggle OFF: {len(jobs_off)}")
    except Exception as e:
        print(f"Toggle OFF error: {e}")

    # Example 2: With strict match (Toggle ON)
    print("\nTesting with Toggle ON (Base Title + Skills: Software Engineer React Python)...")
    try:
        jobs_on = await asyncio.wait_for(
            scrape_jobs(
                field="Software Engineer React Python",
                category="",
                experience="",
                country="US",
                job_type="all",
                work_mode="all",
                results_wanted=30,
            ),
            timeout=120.0
        )
        print(f"Total jobs returned with Toggle ON: {len(jobs_on)}")
    except Exception as e:
        print(f"Toggle ON error: {e}")

if __name__ == "__main__":
    asyncio.run(run_test())
