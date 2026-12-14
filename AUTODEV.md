# Autonomous Developer setup

## Free/local runtime

Install Python 3.10+, Git, Node.js/npm and Ollama from https://ollama.com.
Then download a local coding model:

    ollama pull qwen2.5-coder:7b

Clone this repository, install app dependencies, then run:

    git clone https://github.com/yahyaelkadmiri021-cloud/ai-creator-hub.git
    cd ai-creator-hub
    npm install
    python autodev.py --repo . --task "Inspect the app and implement the next incomplete roadmap item with tests"

Ollama must be running locally. Optional settings: OLLAMA_URL (default
http://localhost:11434) and OLLAMA_MODEL (default qwen2.5-coder:7b).

## Safety boundaries

- Requires a clean working tree and creates a separate local branch.
- Reads tracked source, docs and configuration; excludes secrets and generated folders.
- Validates the unified diff and its target paths before applying it.
- Runs only existing npm test/build scripts; it never runs AI-generated shell commands.
- Never pushes, merges, deploys, publishes content, sends messages or purchases.
- Human review is required before merging.

## Current status

This is the repository bootstrap. The GitHub repository was empty before this work.
The Lovable app remains the UI source, but Lovable reported out_of_credits. This runner
does not bypass or replenish Lovable credits and needs the app source in a local clone.
