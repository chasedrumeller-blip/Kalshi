# Kalshi BTC paper research bot
Paper only. No credentials or real orders. Public Kalshi and Coinbase data. Unvalidated heuristic, not a proven edge. Coinbase price is a proxy, not necessarily Kalshi settlement index. Quotes are hypothetical fills, fees estimated, and liquidity/slippage not modeled. Market schema and ticker assumptions must be checked against live responses; unsupported markets are skipped. Daily risk uses UTC entry day and reserves pending costs; one outstanding contract at a time. Stops new entries conservatively before thresholds. No intratrade stop-loss. SQLite persists results.

Deploy on a Linux cloud VM with Docker installed: upload/extract this folder, cd into it, then run:

    docker build -t btc-paper .
    docker volume create btc-paper-data
    docker run -d --name btc-paper --restart unless-stopped -v btc-paper-data:/data btc-paper
    docker logs -f btc-paper

Stop: docker stop btc-paper
Restart: docker start btc-paper
Cloud hosting may cost money. Do not supply API keys. Test live public feed compatibility and review results before relying on the simulation. No live execution is implemented.
