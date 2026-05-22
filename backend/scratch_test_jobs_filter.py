import asyncio
from app.services.job_search_service import scrape_jobs

async def test_filter():
    print("Fetching jobs...")
    raw_jobs = await scrape_jobs(
        field="AI ML Engineer",
        category="Engineering",
        experience="1 - 3 years",
        country="US",
        job_type="all",
        work_mode="all",
        results_wanted=15
    )
    print(f"Total jobs fetched: {len(raw_jobs)}")
    
    # Mocking profile
    core_skills = ["python", "pytorch", "machine learning", "tensorflow"]
    
    filtered_jobs = []
    for job in raw_jobs:
        desc = str(job.get('description', '')).lower()
        title = str(job.get('title', '')).lower()
        text = f"{title} {desc}"
        
        if any(skill.lower() in text for skill in core_skills):
            filtered_jobs.append(job)
            
    print(f"Jobs remaining after skill filtering (simulating toggle ON): {len(filtered_jobs)}")
    for j in filtered_jobs:
        print(f" - [{j['source']}] {j['title']} (Desc len: {len(j.get('description', ''))})")

if __name__ == "__main__":
    asyncio.run(test_filter())
