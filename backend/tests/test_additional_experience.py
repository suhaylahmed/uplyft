from app.services.resume_extractor import ResumeExtractor

RESUME = """Jordan Rivera

EXPERIENCE
Software Engineer | Northwind Labs
Jan 2021 - Present
- Built APIs in Python.
{middle}
ADDITIONAL EXPERIENCE
{additional}
"""


def _experience(additional, middle=""):
    extractor = ResumeExtractor()
    text = RESUME.format(additional=additional, middle=middle)
    return extractor._parse_experience(extractor._split_sections(text.split("\n"))["experience"])


def test_added_examples_are_not_credited_to_the_last_job():
    jobs = _experience("• Deployed billing jobs on Kubernetes.\n• Ran Terraform at a previous job.")
    assert [job["role"] for job in jobs] == ["Software Engineer", "Additional Experience"]
    assert jobs[0]["bullets"] == ["Built APIs in Python."]
    assert jobs[1]["bullets"] == ["Deployed billing jobs on Kubernetes.", "Ran Terraform at a previous job."]


def test_dated_jobs_under_the_heading_stay_separate_jobs():
    jobs = _experience("Barista | Corner Cafe\nJun 2016 - Aug 2017\n- Trained two new hires.")
    assert [job["company"] for job in jobs] == ["Northwind Labs", "Corner Cafe"]
    assert jobs[1]["bullets"] == ["Trained two new hires."]


def test_added_examples_after_the_resumes_own_additional_section():
    own = "\nADDITIONAL EXPERIENCE\nBarista | Corner Cafe\nJun 2016 - Aug 2017\n- Trained two new hires.\n"
    jobs = _experience("• Deployed billing jobs on Kubernetes.", middle=own)
    assert [job["bullets"] for job in jobs] == [
        ["Built APIs in Python."], ["Trained two new hires."], ["Deployed billing jobs on Kubernetes."],
    ]
