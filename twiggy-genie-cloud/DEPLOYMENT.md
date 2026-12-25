# Render cloud deployment (first real live demo)
1. Push this complete directory to a new GitHub repository created after the brief unlock. Never commit secrets, private databases, or downloaded data.
2. In Render, connect the repository and create a Web Service using Python, Free plan, Singapore region. Alternatively use the provided render.yaml blueprint, reviewing the plan before applying.
3. Build: python -m pip install -r requirements.txt && python -m scripts.fetch_dataset
4. Start: python -m scripts.deploy
5. Health check: /health. Render automatically supplies PORT and RENDER_EXTERNAL_URL.
6. Set TWIGGY_DB=/tmp/twiggy.sqlite3 and TWIGGY_EVAL_ENABLED=1 for competition testing. Do not use a paid plan without consent.
7. After the service is running, test /health, real external /mcp, chat SSE, auth isolation, and order confirmation. Use the assigned public HTTPS URL, never localhost.
8. Optional LLM provider: add GENIE_BASE_URL, GENIE_MODEL, GENIE_API_KEY using Render's secret environment settings. Never commit API secrets.

Free Render instances can sleep after 15 minutes of idle time and lose the ephemeral SQLite database on shutdown/restart/redeploy. This is not yet a durable submission deployment. Durable storage and the live model need separate validation. No real payments or deliveries; orders are simulated, per the task.
