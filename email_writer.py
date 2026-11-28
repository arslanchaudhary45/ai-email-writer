#!/usr/bin/env python3
"""AI Email Writer — generate professional email drafts based on user
instructions.

Architecture
------------
This module is the **service layer**: pure functions that own the
data and the rules (template-based drafting by purpose and tone,
with structured slots for recipient, sender, topic and details).
They raise :class:`EmailError` on bad input instead of printing or
exiting, so the command-line app and the Flask web app (``app.py``)
can both use them.

The ``cmd_*`` functions at the bottom are thin command-line wrappers.
``app.py`` does the same for HTTP requests.

Drafts are stored in ``drafts.json`` next to this file.
Standard library only.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import date

DATA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                         "drafts.json")

PURPOSES = ("job-application", "follow-up", "thank-you", "meeting-request",
            "request", "complaint", "introduction", "resignation")
TONES = ("formal", "friendly", "concise", "persuasive")

PURPOSE_LABELS = {
    "job-application": "Job application",
    "follow-up": "Follow-up",
    "thank-you": "Thank you",
    "meeting-request": "Meeting request",
    "request": "Request",
    "complaint": "Complaint",
    "introduction": "Introduction",
    "resignation": "Resignation",
}

# Greetings / closings per tone.
GREETINGS = {
    "formal": "Dear {recipient},",
    "friendly": "Hi {recipient},",
    "concise": "Hi {recipient},",
    "persuasive": "Dear {recipient},",
}
CLOSINGS = {
    "formal": "Kind regards,",
    "friendly": "Best wishes,",
    "concise": "Thanks,",
    "persuasive": "Warm regards,",
}

# Body templates per purpose. Slots: {recipient}, {sender}, {topic},
# {details}, {company}, {role}.
BODIES = {
    "job-application": (
        "I am writing to apply for the {role} position at {company}. "
        "{details} I believe my background makes me a strong fit for "
        "this role, and I would welcome the opportunity to contribute "
        "to your team. I have attached my resume for your review and "
        "would be glad to discuss my application further at your "
        "convenience."),
    "follow-up": (
        "I am following up on {topic}. {details} I wanted to check "
        "whether there are any updates, and whether there is anything "
        "further you need from me. I would appreciate any news you "
        "can share."),
    "thank-you": (
        "Thank you for {topic}. {details} I really appreciate the time "
        "and effort involved, and I look forward to staying in touch."),
    "meeting-request": (
        "I would like to arrange a meeting to discuss {topic}. "
        "{details} I am flexible on timing — please let me know what "
        "works best for you, or suggest a few slots and I will do my "
        "best to fit in."),
    "request": (
        "I am writing to ask about {topic}. {details} I would be very "
        "grateful for your help with this, and I am happy to provide "
        "any further information you need."),
    "complaint": (
        "I am writing regarding {topic}. {details} I was disappointed "
        "by this experience and would appreciate it if you could look "
        "into the matter and let me know how it will be resolved."),
    "introduction": (
        "I hope this email finds you well. I am writing to introduce "
        "myself regarding {topic}. {details} I would love to connect "
        "and learn more about your work, and to explore whether there "
        "is a way we can collaborate."),
    "resignation": (
        "I am writing to formally resign from my position as {role} "
        "at {company}, effective {topic}. {details} I am grateful for "
        "the opportunities I have had here, and I will do everything "
        "I can to ensure a smooth handover."),
}

SUBJECTS = {
    "job-application": "Application for {role} at {company}",
    "follow-up": "Following up: {topic}",
    "thank-you": "Thank you — {topic}",
    "meeting-request": "Meeting request: {topic}",
    "request": "Request: {topic}",
    "complaint": "Concern regarding {topic}",
    "introduction": "Introduction — {topic}",
    "resignation": "Resignation — {role}, {company}",
}


class EmailError(ValueError):
    """Raised when an email operation is invalid (bad input, missing id)."""


# ---------------------------------------------------------------------------
# Persistence
# ---------------------------------------------------------------------------

def load_drafts() -> list[dict]:
    """Load all saved drafts; empty list when missing or corrupted."""
    if not os.path.exists(DATA_FILE):
        return []
    try:
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
    except (json.JSONDecodeError, OSError):
        print(f"Warning: {DATA_FILE} is corrupted; starting with an "
              "empty list.", file=sys.stderr)
        return []
    return data if isinstance(data, list) else []


def save_drafts(items: list[dict]) -> None:
    """Persist ``items`` to :data:`DATA_FILE` as indented JSON."""
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(items, f, indent=2, ensure_ascii=False)


def next_id(items: list[dict]) -> int:
    """Return the next free draft id."""
    return max((d["id"] for d in items), default=0) + 1


def find_draft(items: list[dict], draft_id: int) -> dict | None:
    """Return the draft with ``draft_id``, or ``None``."""
    for item in items:
        if item["id"] == draft_id:
            return item
    return None


# ---------------------------------------------------------------------------
# Pure generation (no I/O)
# ---------------------------------------------------------------------------

def _require(value: str, name: str) -> str:
    value = (value or "").strip()
    if not value:
        raise EmailError(f"{name} is required.")
    return value


def generate_email(purpose: str, tone: str, recipient: str, sender: str,
                   topic: str, details: str = "", company: str = "",
                   role: str = "") -> dict:
    """Generate an email draft and return ``{"subject", "body"}``.

    ``purpose`` must be one of :data:`PURPOSES`, ``tone`` one of
    :data:`TONES`. ``details`` is optional extra context woven into
    the body. Raises :class:`EmailError` on bad input.
    """
    if purpose not in PURPOSES:
        raise EmailError(f"Invalid purpose {purpose!r}: expected one of "
                         f"{', '.join(PURPOSES)}.")
    if tone not in TONES:
        raise EmailError(f"Invalid tone {tone!r}: expected one of "
                         f"{', '.join(TONES)}.")
    recipient = _require(recipient, "Recipient")
    sender = _require(sender, "Your name")
    topic = _require(topic, "Topic")
    details = (details or "").strip()
    company = (company or "").strip() or "the company"
    role = (role or "").strip() or "the role"
    slots = {"recipient": recipient, "sender": sender, "topic": topic,
             "details": (details + " " if details else ""),
             "company": company, "role": role}
    subject = SUBJECTS[purpose].format(**slots)
    body_text = BODIES[purpose].format(**slots)
    if tone == "concise":
        # Concise tone: drop the softening second sentence where present.
        body_text = body_text.replace(
            " I would welcome the opportunity to contribute to your team.",
            "")
    if tone == "persuasive":
        body_text += (" I am confident this would be a valuable step for "
                      "both of us, and I would love the chance to prove it.")
    greeting = GREETINGS[tone].format(recipient=recipient)
    closing = CLOSINGS[tone]
    body = f"{greeting}\n\n{body_text}\n\n{closing}\n{sender}"
    return {"subject": subject, "body": body}


def draft_stats() -> dict[str, int]:
    """Return ``{"drafts", "purposes"}`` counts."""
    items = load_drafts()
    return {"drafts": len(items),
            "purposes": len({d["purpose"] for d in items})}


# ---------------------------------------------------------------------------
# Service operations (stored drafts)
# ---------------------------------------------------------------------------

def add_draft(purpose: str, tone: str, recipient: str, sender: str,
              topic: str, details: str = "", company: str = "",
              role: str = "") -> dict:
    """Generate and store a draft; return the stored draft."""
    generated = generate_email(purpose, tone, recipient, sender, topic,
                               details, company, role)
    items = load_drafts()
    draft = {
        "id": next_id(items),
        "purpose": purpose,
        "tone": tone,
        "recipient": recipient.strip(),
        "sender": sender.strip(),
        "topic": topic.strip(),
        "details": (details or "").strip(),
        "company": (company or "").strip(),
        "role": (role or "").strip(),
        "subject": generated["subject"],
        "body": generated["body"],
        "created": date.today().isoformat(),
    }
    items.append(draft)
    save_drafts(items)
    return draft


def list_drafts() -> list[dict]:
    """Return all saved drafts, newest first."""
    return sorted(load_drafts(), key=lambda d: d["id"], reverse=True)


def get_draft(draft_id: int) -> dict:
    """Return one draft; raises :class:`EmailError` when missing."""
    item = find_draft(load_drafts(), draft_id)
    if item is None:
        raise EmailError(f"No draft with id {draft_id}.")
    return item


def delete_draft(draft_id: int) -> dict:
    """Delete a draft and return it; raises when missing."""
    items = load_drafts()
    item = find_draft(items, draft_id)
    if item is None:
        raise EmailError(f"No draft with id {draft_id}.")
    items.remove(item)
    save_drafts(items)
    return item


def update_draft_body(draft_id: int, body: str) -> dict:
    """Replace a draft's body (manual edit) and return the draft."""
    body = _require(body, "Email body")
    items = load_drafts()
    item = find_draft(items, draft_id)
    if item is None:
        raise EmailError(f"No draft with id {draft_id}.")
    item["body"] = body
    save_drafts(items)
    return item


# ---------------------------------------------------------------------------
# Command-line wrappers
# ---------------------------------------------------------------------------

def cmd_generate(args: argparse.Namespace) -> int:
    """Generate an email draft from the CLI (no save)."""
    try:
        result = generate_email(args.purpose, args.tone, args.recipient,
                                args.sender, args.topic, args.details,
                                args.company, args.role)
    except EmailError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    print(f"Subject: {result['subject']}\n")
    print(result["body"])
    return 0


def cmd_save(args: argparse.Namespace) -> int:
    """Generate and save a draft from the CLI."""
    try:
        draft = add_draft(args.purpose, args.tone, args.recipient,
                          args.sender, args.topic, args.details,
                          args.company, args.role)
    except EmailError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    print(f"Saved draft [{draft['id']}] {draft['subject']!r}.")
    return 0


def cmd_list(args: argparse.Namespace) -> int:
    """List saved drafts from the CLI."""
    items = list_drafts()
    if not items:
        print("No drafts saved yet.")
        return 0
    for d in items:
        print(f"[{d['id']}] {d['subject']} ({PURPOSE_LABELS[d['purpose']]}, "
              f"{d['tone']}, {d['created']})")
    return 0


def cmd_show(args: argparse.Namespace) -> int:
    """Show one saved draft from the CLI."""
    try:
        d = get_draft(args.id)
    except EmailError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    print(f"Subject: {d['subject']}\n")
    print(d["body"])
    return 0


def cmd_delete(args: argparse.Namespace) -> int:
    """Delete a saved draft from the CLI."""
    try:
        item = delete_draft(args.id)
    except EmailError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    print(f"Deleted draft [{item['id']}] {item['subject']!r}.")
    return 0


def build_parser() -> argparse.ArgumentParser:
    """Build the command-line argument parser."""
    parser = argparse.ArgumentParser(
        prog="email_writer.py",
        description="AI Email Writer — generate professional email drafts.")
    sub = parser.add_subparsers(dest="command", required=True)

    def add_common(p: argparse.ArgumentParser) -> None:
        p.add_argument("--purpose", choices=PURPOSES, required=True,
                       help="Email purpose.")
        p.add_argument("--tone", choices=TONES, default="formal",
                       help="Tone (default: formal).")
        p.add_argument("--to", dest="recipient", required=True,
                       help="Recipient name.")
        p.add_argument("--from", dest="sender", required=True,
                       help="Your name.")
        p.add_argument("--topic", required=True,
                       help="Main topic of the email.")
        p.add_argument("--details", default="",
                       help="Extra details to include.")
        p.add_argument("--company", default="",
                       help="Company name (job applications).")
        p.add_argument("--role", default="",
                       help="Job role (job applications).")

    p_gen = sub.add_parser("generate", help="Generate a draft (no save).")
    add_common(p_gen)
    p_gen.set_defaults(func=cmd_generate)

    p_save = sub.add_parser("save", help="Generate and save a draft.")
    add_common(p_save)
    p_save.set_defaults(func=cmd_save)

    p_list = sub.add_parser("list", help="List saved drafts.")
    p_list.set_defaults(func=cmd_list)

    p_show = sub.add_parser("show", help="Show one saved draft.")
    p_show.add_argument("id", type=int, help="Draft id.")
    p_show.set_defaults(func=cmd_show)

    p_del = sub.add_parser("delete", help="Delete a saved draft.")
    p_del.add_argument("id", type=int, help="Draft id.")
    p_del.set_defaults(func=cmd_delete)

    return parser


def main(argv: list[str] | None = None) -> int:
    """Entry point for the command-line app."""
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
