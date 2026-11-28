"""Unit tests for the AI Email Writer service layer (email_writer.py).

Run from the project folder with:

    pip install -r requirements-dev.txt
    pytest
"""

from __future__ import annotations

import pytest

import email_writer


@pytest.fixture(autouse=True)
def isolated_data_file(tmp_path, monkeypatch):
    """Point the service at a fresh temporary data file per test."""
    monkeypatch.setattr(email_writer, "DATA_FILE",
                        str(tmp_path / "drafts.json"))


def _job_kwargs(**overrides):
    kwargs = {"purpose": "job-application", "tone": "formal",
              "recipient": "Ms. Sara Ali", "sender": "Arslan Nasir",
              "topic": "the Software Engineer role",
              "details": "I have 3 years of experience in Python.",
              "company": "Niblox Solutions", "role": "Software Engineer"}
    kwargs.update(overrides)
    return kwargs


def test_generate_job_application():
    """A job application draft has the right subject and body parts."""
    result = email_writer.generate_email(**_job_kwargs())
    assert result["subject"] == ("Application for Software Engineer "
                                 "at Niblox Solutions")
    assert "Dear Ms. Sara Ali," in result["body"]
    assert "3 years of experience" in result["body"]
    assert "Arslan Nasir" in result["body"]


def test_generate_tones_differ():
    """Formal and friendly tones use different greetings/closings."""
    formal = email_writer.generate_email(**_job_kwargs(tone="formal"))
    friendly = email_writer.generate_email(**_job_kwargs(tone="friendly"))
    assert formal["body"] != friendly["body"]
    assert "Hi Ms. Sara Ali," in friendly["body"]


def test_generate_all_purposes():
    """Every purpose produces a non-empty subject and body."""
    for purpose in email_writer.PURPOSES:
        result = email_writer.generate_email(
            purpose=purpose, tone="formal", recipient="Ali",
            sender="Arslan", topic="the project deadline",
            details="We need an extra week.")
        assert result["subject"]
        assert "Ali" in result["body"]
        assert "Arslan" in result["body"]


def test_generate_rejects_bad_purpose():
    """An unknown purpose is refused."""
    with pytest.raises(email_writer.EmailError, match="Invalid purpose"):
        email_writer.generate_email(**_job_kwargs(purpose="spam"))


def test_generate_rejects_bad_tone():
    """An unknown tone is refused."""
    with pytest.raises(email_writer.EmailError, match="Invalid tone"):
        email_writer.generate_email(**_job_kwargs(tone="angry"))


def test_generate_rejects_missing_recipient():
    """A missing recipient is refused."""
    with pytest.raises(email_writer.EmailError, match="Recipient is required"):
        email_writer.generate_email(**_job_kwargs(recipient="  "))


def test_add_and_get_draft():
    """Adding stores the generated draft."""
    draft = email_writer.add_draft(**_job_kwargs())
    assert draft["id"] == 1
    assert draft["subject"].startswith("Application for")
    assert email_writer.get_draft(1)["sender"] == "Arslan Nasir"


def test_get_missing_draft():
    """A missing id raises a clear error."""
    with pytest.raises(email_writer.EmailError, match="No draft with id 9"):
        email_writer.get_draft(9)


def test_update_draft_body():
    """Editing a draft body persists the change."""
    email_writer.add_draft(**_job_kwargs())
    updated = email_writer.update_draft_body(1, "Edited body text.")
    assert updated["body"] == "Edited body text."


def test_delete_draft():
    """Deleting removes the draft."""
    email_writer.add_draft(**_job_kwargs())
    deleted = email_writer.delete_draft(1)
    assert "Application for" in deleted["subject"]
    assert email_writer.list_drafts() == []


def test_draft_stats():
    """Stats count drafts and distinct purposes."""
    email_writer.add_draft(**_job_kwargs())
    email_writer.add_draft(**_job_kwargs(purpose="thank-you"))
    stats = email_writer.draft_stats()
    assert stats["drafts"] == 2
    assert stats["purposes"] == 2


def test_corrupt_data_file_falls_back_empty():
    """A corrupted drafts.json loads as an empty list."""
    with open(email_writer.DATA_FILE, "w", encoding="utf-8") as f:
        f.write("nope")
    assert email_writer.load_drafts() == []
