#!/usr/bin/env python3
"""Merge onboarding updates into v1 memo, generate v2 and changelog."""

import os
import json
import glob
import copy
from datetime import datetime

OUTPUT_DIR = os.path.join(os.path.dirname(__file__), '..', 'outputs', 'accounts')
CHANGELOG_DIR = os.path.join(os.path.dirname(__file__), '..', 'changelog')

from generate_agent import generate_agent_spec


def deep_merge(base, updates):
    """Merge updates into base dict. Lists are replaced, dicts are merged recursively."""
    merged = copy.deepcopy(base)
    for key, value in updates.items():
        if key in merged and isinstance(merged[key], dict) and isinstance(value, dict):
            merged[key] = deep_merge(merged[key], value)
        else:
            merged[key] = copy.deepcopy(value)
    return merged


def generate_changelog(v1, v2, account_id):
    """Generate a human-readable markdown changelog."""
    lines = [
        f"# Changelog for {account_id}",
        f"",
        f"**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        f"",
        f"## Changes from v1 → v2",
        f"",
    ]

    changes_found = False
    skip_keys = {"version"}

    def compare(path, old, new):
        nonlocal changes_found
        if isinstance(old, dict) and isinstance(new, dict):
            all_keys = set(list(old.keys()) + list(new.keys()))
            for k in sorted(all_keys):
                if k in skip_keys:
                    continue
                compare(f"{path}.{k}" if path else k, old.get(k), new.get(k))
        elif isinstance(old, list) and isinstance(new, list):
            if old != new:
                changes_found = True
                removed = [x for x in old if x not in new]
                added = [x for x in new if x not in old]
                if removed:
                    lines.append(f"- **{path}** removed: {', '.join(str(x) for x in removed)}")
                if added:
                    lines.append(f"- **{path}** added: {', '.join(str(x) for x in added)}")
        else:
            if old != new:
                changes_found = True
                lines.append(f"- **{path}**: `{old}` → `{new}`")

    compare("", v1, v2)

    if not changes_found:
        lines.append("No changes detected.")

    lines.append("")
    return "\n".join(lines)


def process_all():
    """Apply patches for all accounts that have onboarding updates."""
    accounts_dir = os.path.abspath(OUTPUT_DIR)
    changelog_dir = os.path.abspath(CHANGELOG_DIR)
    os.makedirs(changelog_dir, exist_ok=True)

    if not os.path.exists(accounts_dir):
        print("No accounts directory found.")
        return

    for account_dir in sorted(glob.glob(os.path.join(accounts_dir, '*'))):
        account_id = os.path.basename(account_dir)

        v1_memo_path = os.path.join(account_dir, 'v1', 'account_memo.json')
        updates_path = os.path.join(account_dir, 'onboarding_updates.json')

        if not os.path.exists(v1_memo_path) or not os.path.exists(updates_path):
            continue

        print(f"Applying patch for {account_id}")

        with open(v1_memo_path, 'r', encoding='utf-8') as f:
            v1_memo = json.load(f)

        with open(updates_path, 'r', encoding='utf-8') as f:
            updates = json.load(f)

        v2_memo = deep_merge(v1_memo, updates)
        v2_memo["version"] = "v2"

        v2_dir = os.path.join(account_dir, 'v2')
        os.makedirs(v2_dir, exist_ok=True)

        v2_memo_path = os.path.join(v2_dir, 'account_memo.json')
        with open(v2_memo_path, 'w', encoding='utf-8') as f:
            json.dump(v2_memo, f, indent=2)
        print(f"  Saved: {v2_memo_path}")

        spec = generate_agent_spec(v2_memo, "v2")
        spec_path = os.path.join(v2_dir, 'retell_agent_spec.json')
        with open(spec_path, 'w', encoding='utf-8') as f:
            json.dump(spec, f, indent=2)
        print(f"  Saved: {spec_path}")

        changelog = generate_changelog(v1_memo, v2_memo, account_id)
        changelog_path = os.path.join(changelog_dir, f"{account_id}_changes.md")
        with open(changelog_path, 'w', encoding='utf-8') as f:
            f.write(changelog)
        print(f"  Saved: {changelog_path}")

    print("Patch application complete.")


if __name__ == '__main__':
    process_all()
