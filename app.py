#!/usr/bin/env python3
"""AI Email Writer — web UI (Flask).

Thin routes only: each handler parses and validates its HTTP input,
calls one service function from :mod:`email_writer`, then renders a
page or redirects. All rules (templates, tones, subjects) live in
``email_writer.py``; nothing about emails is decided here.

Run it with:

    pip install -r requirements.txt
    python app.py

Then open http://127.0.0.1:5000 in your browser.
The command-line app still works: python3 email_writer.py --help
"""

from __future__ import annotations

import os
import sys

from flask import Flask, flash, redirect, render_template, request, url_for

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import email_writer

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "dev-only-key")

APP_NAME = "AI Email Writer"
APP_TAGLINE = "Generate professional email drafts from your instructions"


@app.context_processor
def inject_globals() -> dict:
    """Make the app name and tagline available to every template."""
    return {"app_name": APP_NAME, "app_tagline": APP_TAGLINE}


def _form_kwargs() -> dict:
    """Collect the draft fields from the submitted form."""
    return {
        "purpose": request.form.get("purpose", "follow-up"),
        "tone": request.form.get("tone", "formal"),
        "recipient": request.form.get("recipient", ""),
        "sender": request.form.get("sender", ""),
        "topic": request.form.get("topic", ""),
        "details": request.form.get("details", ""),
        "company": request.form.get("company", ""),
        "role": request.form.get("role", ""),
    }


@app.route("/")
def index() -> str:
    """Dashboard: stats, draft generator form, saved drafts."""
    drafts = email_writer.list_drafts()
    stats = email_writer.draft_stats()
    return render_template("index.html", drafts=drafts, stats=stats,
                           result=None, form={},
                           purposes=email_writer.PURPOSES,
                           labels=email_writer.PURPOSE_LABELS,
                           tones=email_writer.TONES)


@app.route("/generate", methods=["POST"])
def generate() -> str:
    """Generate a draft and show it (no save)."""
    form = _form_kwargs()
    try:
        result = email_writer.generate_email(**form)
    except email_writer.EmailError as exc:
        flash(str(exc), "error")
        return redirect(url_for("index"))
    drafts = email_writer.list_drafts()
    stats = email_writer.draft_stats()
    return render_template("index.html", drafts=drafts, stats=stats,
                           result=result, form=form,
                           purposes=email_writer.PURPOSES,
                           labels=email_writer.PURPOSE_LABELS,
                           tones=email_writer.TONES)


@app.route("/save", methods=["POST"])
def save() -> str:
    """Generate and save a draft, then go back."""
    try:
        draft = email_writer.add_draft(**_form_kwargs())
    except email_writer.EmailError as exc:
        flash(str(exc), "error")
        return redirect(url_for("index"))
    flash(f"Saved draft [{draft['id']}] {draft['subject']!r}.", "success")
    return redirect(url_for("index"))


@app.route("/view/<int:draft_id>")
def view(draft_id: int) -> str:
    """Show one saved draft with an edit form."""
    try:
        draft = email_writer.get_draft(draft_id)
    except email_writer.EmailError as exc:
        flash(str(exc), "error")
        return redirect(url_for("index"))
    return render_template("view.html", draft=draft)


@app.route("/edit/<int:draft_id>", methods=["POST"])
def edit(draft_id: int) -> str:
    """Save an edited draft body, then go back to the draft."""
    try:
        email_writer.update_draft_body(draft_id,
                                       request.form.get("body", ""))
    except email_writer.EmailError as exc:
        flash(str(exc), "error")
        return redirect(url_for("view", draft_id=draft_id))
    flash("Draft updated.", "success")
    return redirect(url_for("view", draft_id=draft_id))


@app.route("/delete/<int:draft_id>", methods=["POST"])
def delete(draft_id: int) -> str:
    """Delete a saved draft, then go back to the list."""
    try:
        draft = email_writer.delete_draft(draft_id)
    except email_writer.EmailError as exc:
        flash(str(exc), "error")
        return redirect(url_for("index"))
    flash(f"Deleted draft [{draft['id']}] {draft['subject']!r}.", "success")
    return redirect(url_for("index"))


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="127.0.0.1", port=port)
