"""
Main runner script for the Better Onboarding Agent.
"""

import asyncio
import argparse
import os
import sys
from pathlib import Path
from dotenv import load_dotenv

from src.core.repository_manager import RepositoryManager
from src.core.logging import AgentLogger
from src.agents.journey_orchestrator import JourneyOrchestratorAgent
from src.agents.part_builder import PartBuilderAgent

# Load environment variables
load_dotenv()



async def main():
    parser = argparse.ArgumentParser(description="Better Onboarding Agent")
    parser.add_argument("-r", "--repo", required=True, help="URL of the documentation repository")
    parser.add_argument("-b", "--branch", default="main", help="Branch to clone")
    parser.add_argument("-w", "--workers", type=int, default=5, help="Number of concurrent workers")
    args = parser.parse_args()

    api_key = os.getenv("ANTHROPIC_API_KEY")
    if not api_key:
        print("❌ ANTHROPIC_API_KEY not found in environment")
        sys.exit(1)

    print(f"🚀 Starting Better Onboarding Agent for {args.repo}")

    # 1. Clone Repository
    repo_manager = RepositoryManager()
    try:
        run_context = repo_manager.clone_repository(args.repo, branch=args.branch)
        print(f"✅ Cloned to {run_context.repo_dir}")
    except Exception as e:
        print(f"❌ Failed to clone repository: {e}")
        sys.exit(1)

    # Setup Logging
    # Setup Logging
    logs_dir = run_context.experiment_dir / "logs"
    logs_dir.mkdir(exist_ok=True)

    def create_logger(name: str) -> AgentLogger:
        # Create a dedicated directory for this agent's logs
        agent_log_dir = logs_dir / name
        agent_log_dir.mkdir(exist_ok=True)
        
        return AgentLogger(
            log_file=agent_log_dir / "agent.log",
            tools_log_file=agent_log_dir / "tools.jsonl",
            messages_log_file=agent_log_dir / "messages.jsonl"
        )
    
    # Output directory for artifacts
    output_dir = run_context.experiment_dir / "onboarding_report"
    output_dir.mkdir(exist_ok=True)

    # 2. Run Journey Orchestrator
    print("🗺️  Orchestrating Journey Map...")
    run_context.update_status("orchestrating_journey")
    orchestrator_logger = create_logger("journey_orchestrator")
    orchestrator = JourneyOrchestratorAgent(api_key, orchestrator_logger)
    try:
        journey_map = await orchestrator.run(run_context.repo_dir, output_dir)
        print(f"✅ Journey Map created with {len(journey_map.key_actions)} key actions")
    except Exception as e:
        print(f"❌ Journey Orchestration failed: {e}")
        # Cleanup?
        sys.exit(1)

    # 3. Run Part Builders
    # 3. Run Part Builders
    print(f"🏗️  Building Part Maps (Concurrency: {args.workers})...")
    run_context.update_status("building_parts")
    
    semaphore = asyncio.Semaphore(args.workers)

    async def process_action(action, index):
        async with semaphore:
            print(f"  👉 Processing Action: {action.name} (Index: {index})")
            try:
                part_logger = create_logger(f"part_builder_{action.id}")
                part_builder = PartBuilderAgent(api_key, part_logger)
                part_map = await part_builder.run(run_context.repo_dir, output_dir, action, index)
                print(f"     ✅ Created part map for {action.name} with {len(part_map.steps)} steps")
            except Exception as e:
                print(f"     ❌ Failed to build part map for {action.name}: {e}")

    # Create tasks for all actions
    tasks = [process_action(action, i+1) for i, action in enumerate(journey_map.key_actions)]
    await asyncio.gather(*tasks)

    run_context.update_status("completed")
    print(f"\n✨ Done! Report generated in {output_dir}")

if __name__ == "__main__":
    asyncio.run(main())
