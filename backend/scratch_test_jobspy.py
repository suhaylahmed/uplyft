import os
from jobspy import scrape_jobs

def test_jobspy():
    proxy_url = "http://vcohpqgi:lg77vr9plz2q@31.56.127.193:7684"
    print(f"Testing JobSpy with proxy: {proxy_url}")
    
    try:
        jobs = scrape_jobs(
            site_name=["indeed", "linkedin"],
            search_term="Software Engineer",
            location="San Francisco, CA",
            results_wanted=5,
            country_indeed="USA",
            proxies=[proxy_url]
        )
        print(f"Success! Scraped {len(jobs)} jobs.")
        if len(jobs) > 0:
            print(jobs.head())
    except Exception as e:
        print(f"JobSpy failed: {e}")

if __name__ == "__main__":
    test_jobspy()
