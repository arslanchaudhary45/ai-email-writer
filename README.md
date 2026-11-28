# AI Email Writer

Generate professional email drafts based on user instructions. Pick
a purpose (job application, follow-up, thank you, meeting request,
request, complaint, introduction, resignation) and a tone (formal,
friendly, concise, persuasive), fill in the recipient, topic and
details, and get a ready-to-send draft with a subject line. Drafts
can be edited, copied and saved. Standard library only.

## Web app

```bash
cd ai-email-writer
pip install -r requirements.txt
python app.py
```

Then open http://127.0.0.1:5000 in your browser. The web app covers
everything the CLI does: generate drafts, save, view, edit and
delete them. Set the `PORT` environment variable to run on a
different port.

## Setup

```bash
cd ai-email-writer
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Requirements

- Python 3.12+
- Flask (for the web app only; see `requirements.txt`)

## Tests

```bash
pip install -r requirements-dev.txt
pytest
```

The tests in `tests/` cover the service layer in `email_writer.py`:
generation for every purpose and tone, validation errors, saving,
viewing, editing and deleting drafts, stats and corrupted data files.

## Architecture

- `email_writer.py` — the service layer: purpose/tone templates,
  subject generation and draft storage (typed functions,
  `EmailError` on bad input). The `cmd_*` functions at the bottom
  are thin command-line wrappers around it.
- `app.py` — the Flask web UI: thin routes that validate HTTP input
  and call the service. No email rules live in the routes.
- `templates/` + `static/` — the web pages and the shared design
  system (same layout, colors and components as the other projects).
- `drafts.json` — the data file (created on first use).

## Command line

```bash
cd ai-email-writer
python3 email_writer.py --help
```

## Commands

### Generate a draft (no save)

```bash
python3 email_writer.py generate --purpose job-application --tone formal --to "Ms. Sara Ali" --from "Arslan Nasir" --topic "the Software Engineer role" --company "Niblox Solutions" --role "Software Engineer" --details "I have 3 years of experience in Python."
python3 email_writer.py generate --purpose thank-you --tone friendly --to "Talha" --from "Arslan" --topic "the internship opportunity"
```

### Generate and save a draft

```bash
python3 email_writer.py save --purpose follow-up --to "Hiring Team" --from "Arslan Nasir" --topic "my application submitted last week"
```

### List, show and delete drafts

```bash
python3 email_writer.py list
python3 email_writer.py show 1
python3 email_writer.py delete 1
```

## Data

Drafts are saved in `drafts.json` in this folder, each with its
purpose, tone, recipient, sender, topic, details, subject, body and
creation date.
