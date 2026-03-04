#!/usr/bin/env python3
"""Extract updated operational rules from onboarding call transcripts."""

import os
import re
import json

DATA_DIR = os.path.join(os.path.dirname(__file__), '..', 'data', 'onboarding_calls')
OUTPUT_DIR = os.path.join(os.path.dirname(__file__), '..', 'outputs', 'accounts')

from extract_demo import extract_account_id, extract_field, extract_list_field, extract_business_hours


def extract_onboarding_updates(text, account_id):
    """Extract updates from an onboarding transcript. Returns partial memo dict."""
    updates = {}
    unknowns = []

    company_name = extract_field(text, [
        r'(?:company|business|we\'re|we are|this is)\s+(?:called\s+|named\s+|is\s+)?["\'\']?([A-Z][A-Za-z0-9 &\'\'-]+)',
    ])
    if company_name:
        updates["company_name"] = company_name

    time_match = re.search(
        r'(\d{1,2}(?::\d{2})?\s*(?:am|AM))\s*(?:to|[-\u2013])\s*(\d{1,2}(?::\d{2})?\s*(?:pm|PM))',
        text
    )
    if time_match:
        updates["business_hours"] = extract_business_hours(text)

    address = extract_field(text, [
        r'(?:new address|moved to|address.*(?:changed|updated|now))[:\s]+([^."\n]{5,100})',
        r'(?:address|located|office)\s+(?:is\s+|at\s+)?["\'\']?([0-9]+[^."\n]{5,80})',
    ])
    if address:
        updates["office_address"] = address

    services = extract_list_field(text, [
        r'(?:also|now|additional(?:ly)?)\s+(?:offer|provide|do|handle|support)[:\s]+([^.]{10,200})',
        r'(?:services?|we (?:offer|provide|do|handle))[:\s]+([^.]{10,200})',
    ])
    if services:
        updates["services_supported"] = services

    emergency_def = extract_field(text, [
        r'(?:emergency|emergencies|urgent)\s+(?:is|means|includes?|would be|should be)[:\s]+([^.]{10,200})',
    ])
    if emergency_def:
        updates["emergency_definition"] = emergency_def

    emergency_routing = extract_field(text, [
        r'(?:emergency|urgent)\s+(?:calls?\s+)?(?:go|route|transfer|send|forward)\s+(?:to\s+)?([^.]{5,150})',
    ])
    if emergency_routing:
        updates["emergency_routing_rules"] = emergency_routing

    non_emergency_routing = extract_field(text, [
        r'(?:non[- ]?emergency|regular|normal)\s+(?:calls?\s+)?(?:go|route|transfer|send|forward)\s+(?:to\s+)?([^.]{5,150})',
    ])
    if non_emergency_routing:
        updates["non_emergency_routing_rules"] = non_emergency_routing

    fallback = extract_field(text, [
        r'(?:fallback|if (?:no one|nobody) answers|if.*(?:fail|unavailable))[,:\s]+([^.]{10,200})',
    ])
    if fallback:
        updates.setdefault("call_transfer_rules", {})["fallback_message"] = fallback

    after_hours = extract_field(text, [
        r'(?:after hours|after-hours|outside (?:business )?hours)[,:\s]+([^.]{10,300})',
    ])
    if after_hours:
        updates["after_hours_flow_summary"] = after_hours

    notes = extract_field(text, [
        r'(?:note|important|keep in mind|remember|also|update)[:\s]+([^.]{10,300})',
    ])
    if notes:
        updates["notes"] = notes

    return updates


def process_all():
    """Process all onboarding transcripts and save intermediate update files."""
    data_dir = os.path.abspath(DATA_DIR)
    if not os.path.exists(data_dir):
        print(f"No onboarding_calls directory found at {data_dir}")
        return

    files = [f for f in os.listdir(data_dir) if f.endswith('.txt')]
    if not files:
        print("No onboarding transcript files found.")
        return

    for filename in sorted(files):
        account_id = extract_account_id(filename)
        filepath = os.path.join(data_dir, filename)
        print(f"Processing onboarding transcript: {filename} -> {account_id}")

        with open(filepath, 'r', encoding='utf-8') as f:
            text = f.read()

        updates = extract_onboarding_updates(text, account_id)

        out_dir = os.path.join(os.path.abspath(OUTPUT_DIR), account_id)
        os.makedirs(out_dir, exist_ok=True)

        update_path = os.path.join(out_dir, 'onboarding_updates.json')
        with open(update_path, 'w', encoding='utf-8') as f:
            json.dump(updates, f, indent=2)

        print(f"  Saved: {update_path}")

    print("Onboarding extraction complete.")


if __name__ == '__main__':
    process_all()
