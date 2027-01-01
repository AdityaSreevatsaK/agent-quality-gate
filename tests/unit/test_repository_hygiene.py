"""Guard against publishing personal contact emails in package metadata."""
import pytest

from scripts.check_repository_hygiene import contact_email_findings


@pytest.mark.parametrize("field", ["authors", "maintainers"])
def test_non_noreply_contact_email_is_reported_without_quoting_it(field: str):
    text = f'''[project]
{field} = [
    {{ name = "No email" }},
    {{ name = "Noreply", email = "1+user@users.noreply.github.com" }},
    {{ name = "Personal", email = "person@example.com" }},
    {{ name = "Lookalike", email = "person@users.noreply.github.com.example.com" }},
]
'''
    findings = contact_email_findings("pyproject.toml", text)
    assert len(findings) == 2
    assert f"{field} entry 3" in findings[0]
    assert f"{field} entry 4" in findings[1]
    assert "example.com" not in " ".join(findings)
