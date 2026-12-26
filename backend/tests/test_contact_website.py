import pytest

from app.services.resume_extractor import ResumeExtractor


@pytest.mark.parametrize(("contact_line", "website"), [
    ("jordan@gmail.com | (555) 010-4477", ""),
    ("jordan.rivera@example.test | (555) 010-4477", ""),
    ("jordan.rivera@example.test | jordanrivera.dev", "jordanrivera.dev"),
])
def test_email_address_is_not_read_as_a_website(contact_line, website):
    contact = ResumeExtractor()._parse_contact(f"Jordan Rivera\n{contact_line}\n")
    assert contact["email"] == contact_line.split(" | ")[0]
    assert contact["website"] == website
