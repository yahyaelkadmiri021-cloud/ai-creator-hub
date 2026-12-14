# AI CREATOR HUB

Business-grade Arabic RTL AI creator platform. Initial engineering bootstrap.

## Autonomous Developer

The repository includes a local-first autonomous development runner. It uses a local
Ollama model by default, works on an isolated Git branch, validates unified diffs,
runs project tests/builds, and writes a verification report.

It does not push, merge, deploy, publish content, or execute shell commands generated
by an AI model. Human review remains required.

## Free-first setup

1. Install Python 3.10+, Git, Node.js/npm, and Ollama.
2. Pull a coding model, for example: `ollama pull qwen2.5-coder:7b`.
3. Run the developer against a clean local clone (see `AUTODEV.md`).

Cloud AI providers can be configured separately, but may incur usage charges.
