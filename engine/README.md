Mac and Cheese engine. GitHub Actions runs everything on a schedule and deploys the page to GitHub Pages; nothing runs on anyone's computer.

Build order (refresh.yml): fetch.py (market data) → news.py (headlines) → refresh.py, which runs eco.py (calendar),
score.py (Mac and Cheese scores), history.py (daily score history), alerts.py plan (changes since the last run),
macro.py (Fed odds, yield curve, volatility, world indices, positioning, price history) and render5.py (the page).

Only the core prices are essential. If any other source fails, its screen falls back to the last saved file or is
left out, and the rest of the site still publishes. If core prices fail, the live site keeps its last good version.

Once a day the workflow commits history/ (scores.csv, alert state and log) and the fresh fallback data in engine/data.
That commit also stops GitHub pausing the schedule after 60 days without commits.

Phone alerts (optional): install the free ntfy app, subscribe to a topic name only you know, then add that name as
a repository secret called NTFY_TOPIC (Settings › Secrets and variables › Actions). Without it, alerts are listed on
the page only. The topic is never written in the code, because the repository is public.

Public data feeds are published with the site: data/board.json, data/scores.csv, data/macro.json, data/calendar.json
(for example =IMPORTDATA("https://aethernode.github.io/mac-and-cheese/data/scores.csv") in Google Sheets).

render4.py and v4.* are the previous page, kept for reference; render5.py and v5.* build the live page.
