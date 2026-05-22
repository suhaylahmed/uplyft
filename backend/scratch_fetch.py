import urllib.request
import re

url = "https://www.linkedin.com/jobs-guest/jobs/api/jobPosting/4211116246"
try:
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    html = urllib.request.urlopen(req).read().decode('utf-8')
    print("Fetched successfully. Length:", len(html))
    print(html[:200])
except Exception as e:
    print(e)
