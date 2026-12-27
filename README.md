cd /workspaces/twiggy-genie

cat > README.md <<'EOF'
# Twiggy Genie

### Discover. Decide. Dine.

An AI-powered conversational food-commerce platform that connects intelligent food discovery, personalized recommendations and end-to-end ordering through a unified web experience and the Model Context Protocol (MCP).

## The Experience

- Conversational food discovery and ordering
- 3,000 dishes across 120 restaurants in six Indian cities
- Personalized dietary, allergy and budget-aware recommendations
- Weather, mood and time-based food discovery
- Multilingual conversations and voice controls
- Restaurant discovery, marketplace and group ordering
- Live cart, order confirmation, tracking and cancellation
- Responsive web experience

## Architecture

The platform integrates three core layers:

- **Commerce API** — catalogue, cart and order lifecycle
- **MCP Server** — interoperable AI-assisted commerce
- **Genie Web Application** — conversational shopping experience

Ordering safeguards include user isolation, dietary constraints, allergen checks and explicit order confirmation.

## Getting Started

```bash
cd twiggy-genie-cloud
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m scripts.launch --llm --no-browser
```

Configure provider credentials privately using the environment configuration example. Never commit actual credentials.

## Documentation

| Resource | Description |
|---|---|
| [Application Guide](twiggy-genie-cloud/README.md) | Setup, configuration, features and MCP contracts |
| [Architecture](twiggy-genie-cloud/ARCHITECTURE.md) | System design, data model and security boundaries |
| [Environment Example](twiggy-genie-cloud/.env.example) | Credential configuration template |
| [Evaluation Results](twiggy-genie-cloud/EVAL_RESULTS.json) | Recorded evaluation results |
| [Test Results](twiggy-genie-cloud/TEST_RESULTS.txt) | Recorded automated test results |
| [Source Code](twiggy-genie-cloud/) | Complete application implementation |

## Responsible AI and Transparency

AI-assisted development was used for architecture exploration, implementation, interface design, testing, debugging and documentation.

Commerce transactions and payments are simulated. External AI availability, browser voice capabilities and weather connectivity depend on the runtime environment.

---

Built for the Twiggy Genie AI Engineer Challenge.
EOF

git add README.md
git commit -m "Add professional repository landing README"
git push origin main
