#!/usr/bin/env python3
"""Run the full Clara Agent Pipeline end-to-end."""

import subprocess
import sys
import os

SCRIPTS_DIR = os.path.dirname(os.path.abspath(__file__))


def run_step(script_name):
    """Run a pipeline step."""
    script_path = os.path.join(SCRIPTS_DIR, script_name)
    print(f"\n{'='*60}")
    print(f"RUNNING: {script_name}")
    print(f"{'='*60}\n")
    result = subprocess.run([sys.executable, script_path], cwd=os.path.join(SCRIPTS_DIR, '..'))
    if result.returncode != 0:
        print(f"ERROR: {script_name} failed with exit code {result.returncode}")
        sys.exit(result.returncode)


def main():
    print("=" * 60)
    print("  CLARA AGENT PIPELINE")
    print("  Converting transcripts to voice agent configurations")
    print("=" * 60)

    run_step("extract_demo.py")
    run_step("generate_agent.py")
    run_step("extract_onboarding.py")
    run_step("apply_patch.py")

    print(f"\n{'='*60}")
    print("  PIPELINE COMPLETE")
    print(f"{'='*60}")
    print("\nOutputs saved to: outputs/accounts/")
    print("Changelogs saved to: changelog/")


if __name__ == '__main__':
    main()
