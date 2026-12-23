# Casa AI

A Discord assistant I built in Python for Casa Trades, my trading education community. It answers members' questions with a large language model, keeps their trading journals, and controls who can use which features.

The full bot holds business logic, so that repository is private. This page explains how it works, and [samples/access_limits_ai.py](samples/access_limits_ai.py) shows real code from it: access checks, usage limits, database calls and the AI handler. I am happy to walk through the rest in an interview.

**By:** Adam Faheem, B.S. Cybersecurity, Maryville University (expected May 2028)  
**LinkedIn:** [linkedin.com/in/adamfaheem](https://www.linkedin.com/in/adamfaheem)

## At a glance

| | |
|---|---|
| Language | Python 3.12, about 9,500 lines in the main bot module |
| AI | OpenAI API (GPT-4o by default) |
| Interface | Discord slash commands (discord.py) |
| Data | SQLite, pandas, NumPy, market data APIs over JSON |
| Deployment | Docker on Railway |
| Use | 1,000+ requests per month in a community of 500+ members |

## What it does

- **AI answers and lessons.** Builds a prompt for each request, sends it to the model and returns the answer in Discord.
- **Trading journal.** Members record entries and look back at them later.
- **Learning progress.** Tracks lessons and progress for each member.
- **Prop firm tools.** Rule reminders, drawdown math and evaluation tracking.
- **Backtesting.** Runs strategy rules over historical market data and exports the results for analysis.

## How a request works

1. A member runs a slash command.
2. The bot confirms the command came from the right server.
3. It checks the member's role, and for some features their daily usage limit.
4. It builds the prompt and calls the model in a separate thread, so one slow answer does not freeze the bot for everyone else.
5. If the model call fails, the member gets a prepared fallback answer and the error is logged.

## Security decisions

- **Role-based access.** Premium features check for one exact role ID instead of a role name, because names can be copied or changed. Admin commands check permissions separately.
- **Server restriction.** Commands are refused outside the configured server.
- **Usage limits.** Daily limits are stored per member and per command, which controls cost and abuse.
- **Parameterized SQL.** Member input is passed to the database as parameters, not pasted into the query text, to prevent SQL injection.
- **Configuration.** API keys and settings are read from environment variables.
- **Data checks.** Market data is checked before it is used, and downloads have a page cap so a bad response cannot loop forever.

## How I used AI to build it

I used Claude and Cursor as coding assistants. Commits they contributed to are marked as co-authored in the Git history.

## What I would improve next

- Add more automated tests, starting with the access checks.
- Split the main module into smaller files.
- Scan every commit for secrets before it is pushed.
- Test the assistant against prompt injection and record the results.
