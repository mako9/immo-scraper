# immo-scraper
Small python script to fetch and evaluate data from some immo websites.

## Prerequisites

- python3
- pip3
- poetry

## Setup .env file

Create `.env` file in at current directory and copy content from `.env.example` file. Specify the environment variables according to your needs before running the code.

## Install dependencies
This project use poetry package manager.

In terminal run:

```poetry install ```

## Run

In terminal run:

```poetry run python main.py ```

### Manual steps

immoscout.de, immowelt.de and kleinanzeigen.de use bot protection to avoid automated scraping.
The first run opens a Chrome window where you have to solve a captcha; the session cookies are
saved to `~/.immo-scraper/cookies_<platform>.json` and reused afterwards. Solve them once for
all platforms with:

```poetry run python main.py --setup all```

or for a single platform with `--setup immoscout`, `--setup immowelt`, `--setup kleinanzeigen`
or `--setup vr_immobilien`. When a session expires in the middle of a run the scraper keeps the
listings it already found and tells you which platform to re-authenticate.

Kleinanzeigen is the most picky of them: it rate limits how many pages one session may open.
Houses therefore read the plot size from the detail page of each listing, which is a lot of
requests. If kleinanzeigen keeps blocking, set `KLEINANZEIGEN_DETAIL_PAGES=false` to skip those
detail pages — everything except the plot size of house listings is still scraped.

## Daily run with email notification

The scraper can run automatically once a day and send an email when new listings appear in the top N results.

### Additional .env variables

```
GMAIL_USER=you@gmail.com
NOTIFICATION_RECIPIENT=you@gmail.com
TOP_N=30
```

Emails are sent via the Gmail API over HTTPS rather than SMTP, since SMTP ports are often blocked on corporate networks. One-time setup:

1. In [Google Cloud Console](https://console.cloud.google.com/), create a project, enable the **Gmail API**, and create an OAuth client ID of type **Desktop app**.
2. Download the client secret JSON and save it as `~/.immo-scraper/gmail_credentials.json`.
3. Run `python main.py --setup-gmail` once — a browser opens for you to grant the `gmail.send` scope for `GMAIL_USER`. The resulting token is saved to `~/.immo-scraper/gmail_token.json` and refreshed automatically afterwards; you only need to redo this if the token is revoked.

### Activate

```bash
mkdir -p ~/.logs
cp com.immo-scraper.daily.plist ~/Library/LaunchAgents/
launchctl load ~/Library/LaunchAgents/com.immo-scraper.daily.plist
```

The job fires at 08:00 daily. If the machine is asleep at that time, launchd queues the run and fires it on next wake. Logs are written to `~/.logs/immo-scraper.log` and `~/.logs/immo-scraper.err`.

### Deactivate

```bash
launchctl unload ~/Library/LaunchAgents/com.immo-scraper.daily.plist
```
