# Better Onboarding Agent

A Claude Code Agent system that automates the creation of "Better Onboarding" journey maps for documentation repositories.

## Overview

This tool clones a target documentation repository and generates a structured journey map based on Krystal Higgins' "Better Onboarding" principles. It identifies "Core Use" and "Key Actions" and then maps out the specific steps (Prompt -> Work -> Follow-Up) for each action.

## Installation

1. Clone the repository.
2. Install dependencies using `uv`:
   ```bash
   uv sync
   ```
3. Set up your environment variables:
   ```bash
   cp .env.example .env
   # Edit .env and add your ANTHROPIC_API_KEY
   ```

## Verification

The agent has been verified against the [FastAPI repository](https://github.com/tiangolo/fastapi).

To run the verification yourself:

```bash
uv run run_agent.py -r https://github.com/tiangolo/fastapi -b master
```

This will generate a `journey_map.json` and detailed `part_map_*.json` files in `data/experiment_fastapi_*/onboarding_report`.

## Usage

```bash
uv run run_agent.py --repo <repo_url>
```
