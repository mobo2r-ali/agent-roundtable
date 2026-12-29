# Agent Roundtable

A browser-first Python application for running structured discussions between multiple AI agents with different roles.

Instead of relying on model APIs, Agent Roundtable interacts with AI services through their visible web interfaces using Playwright.

## Overview

Agent Roundtable brings multiple role-based agents together to discuss a topic over several rounds.

The default configuration includes:

- **Ideator** — proposes creative ideas and possible solutions.
- **Critic** — challenges assumptions and identifies weaknesses.
- **Fact-checker** — examines claims, evidence, and uncertainty.
- **Summarizer** — independently synthesizes the discussion into a structured report.

Agents run concurrently within each discussion round. Each agent receives the original topic and responses from completed previous rounds, but never sees responses from other agents in the same round.

The final report includes:

- Agreements
- Disagreements
- Risks
- A final recommendation
- Agent voting results
- A Markdown meeting record

## Architecture

The project separates the roundtable engine from its browser provider.

```text
Agent Roundtable
├── main.py
├── agents/
│   ├── base.py
│   └── gemini_browser.py
├── core/
│   ├── models.py
│   ├── registry.py
│   ├── roundtable.py
│   ├── summary.py
│   ├── voting.py
│   ├── minutes.py
│   └── finalization.py
└── tests/
```

### Browser integration

The initial provider uses:

- Python
- Playwright
- Visible Chromium
- Gemini web interface
- A persistent local browser profile

Each agent uses a separate browser tab. Tabs share one persistent browser session.

The roundtable engine itself is provider-agnostic.

## Security and responsible use

**Important: Use a separate account dedicated to this project. Do not use your primary personal account.**

- Authentication is performed manually by the user.
- The application never requests or stores email addresses, passwords, or one-time login codes.
- No automated account creation or login is implemented.
- CAPTCHA and security checks must be completed manually.
- The application does not attempt to bypass website restrictions.
- Browser session data remains local under `sessions/`.
- Never commit `.env` or browser session data.

Use the application responsibly and respect the applicable website terms and usage limits.

## Requirements

- Python 3.10 or newer
- Chromium supported by Playwright
- A graphical desktop environment for manual browser login
- A Gemini account that can access the Gemini web interface

On WSL, graphical browser support through WSLg may be required.

## Installation

Clone the repository after it has been published:

```bash
git clone <repository-url>
cd agent-roundtable
```

Create and activate a virtual environment:

```bash
python -m venv .venv
```

Linux/macOS:

```bash
source .venv/bin/activate
```

Windows:

```powershell
.venv\Scripts\activate
```

Install Python dependencies:

```bash
pip install -r requirements.txt
```

Install Chromium:

```bash
python -m playwright install chromium
```

Install required system dependencies on Linux:

```bash
python -m playwright install-deps chromium
```

## Configuration

Copy the example environment file:

```bash
cp .env.example .env
```

The Gemini selectors can be configured through environment variables:

```dotenv
GEMINI_CHAT_INPUT_SELECTOR=rich-textarea .ql-editor[contenteditable="true"]:not(.ql-clipboard)
GEMINI_RESPONSE_SELECTOR=model-response
```

The Gemini web interface may change. If the selectors stop working, inspect the current page and update these values.

Do not share or commit your `.env` file.

## Running

Start a discussion:

```bash
python main.py "Should AI systems be used in education?"
```

Available options:

```bash
python main.py --help
```

| Option | Default | Description |
|---|---:|---|
| `--rounds` | 2 | Number of discussion rounds |
| `--timeout` | 120 | Timeout per agent, in seconds |
| `--output` | `minutes.md` | Markdown output path |

Example:

```bash
python main.py "Should remote work become the default?" \
  --rounds 3 \
  --timeout 120 \
  --output results/remote-work.md
```

## Manual sign-in

On the first run:

1. Chromium opens in a visible window.
2. Sign in manually using your dedicated project account.
3. Complete any security checks yourself.
4. Return to the terminal.
5. Press Enter when prompted.
6. Repeat the process for any remaining agent tabs if necessary.

The browser profile is stored locally in:

```text
sessions/gemini/
```

Subsequent runs may reuse the existing session.

Close any previously running Chromium instance using this profile before starting another session.

## Discussion workflow

1. Validate the topic and agent configuration.
2. Prepare independent Gemini tabs.
3. Run agents concurrently for each round.
4. Give each agent access only to completed previous rounds.
5. Continue if at least one agent succeeds.
6. Stop if all agents fail in a round.
7. Generate a structured summary.
8. Collect votes when a valid recommendation is available.
9. Save the final Markdown minutes.

If summary generation fails, a structured fallback is produced. Voting is skipped in that case to avoid voting on a generic fallback recommendation.

## Testing

Run the automated test suite:

```bash
pytest -q
```

Tests use fake agents and browser components. They do not require a real Gemini account or network access.

## Troubleshooting

### Chromium fails with `libnspr4.so` or `TargetClosedError`

This usually indicates missing system dependencies.

The browser may fail before Gemini is opened. This is not necessarily a selector or authentication problem.

Try:

```bash
python -m playwright install chromium
python -m playwright install-deps chromium
```

### APT reports that dpkg is locked

Do not delete lock files or kill package-management processes blindly.

Check the process:

```bash
ps -p <PID>
```

If `unattended-upgrades` is running, allow it to finish when possible.

If it is persistently stuck during downloads, investigate the service state before taking action. After a controlled stop, inspect package consistency:

```bash
sudo systemctl stop unattended-upgrades
sudo dpkg --audit
```

Check repository connectivity before changing APT sources.

### APT connection failures

If IPv6 connectivity is unreliable, retry with IPv4 and retries enabled:

```bash
sudo apt-get \
  -o Acquire::ForceIPv4=true \
  -o Acquire::Retries=3 \
  update
```

### Chromium profile is locked

Another Chromium process may still be using:

```text
sessions/gemini/
```

Close the previous browser session before starting a new one. Do not manually delete profile lock files while Chromium is running.

### Browser does not open visibly on WSL

Manual login requires a graphical browser window.

On WSL, verify that WSLg is available and that graphical applications can be displayed.

### Gemini selectors no longer work

The Gemini interface may change. Inspect the current page and update the selectors in `.env`.

## Current limitations

- Gemini browser integration is the implemented real provider.
- Browser automation depends on the stability of the Gemini web interface.
- Website access, account availability, and usage limits are controlled by the service.
- No API provider is currently included.
- The project does not claim to guarantee factual correctness or improve answer quality in every task.

## Evaluation

See [EVALUATION.md](EVALUATION.md) for the proposed evaluation protocol, benchmark topics, comparison conditions, and result-recording templates.

## License

No license has been selected yet. Add a license before redistributing the project.
