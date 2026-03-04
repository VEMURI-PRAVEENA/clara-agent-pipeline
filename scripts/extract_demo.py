#!/usr/bin/env python3
"""Extract structured operational rules from demo call transcripts."""

import os
import re
import json
import sys

DATA_DIR = os.path.join(os.path.dirname(__file__), '..', 'data', 'demo_calls')
OUTPUT_DIR = os.path.join(os.path.dirname(__file__), '..', 'outputs', 'accounts')


def extract_account_id(filename):
    """Extract account ID from filename like acct_001.txt"""
    return os.path.splitext(filename)[0]


def extract_field(text, patterns, default=None):
    """Try multiple regex patterns, return first match or default."""
    for pattern in patterns:
        match = re.search(pattern, text, re.IGNORECASE | re.MULTILINE)
        if match:
            return match.group(1).strip()
    return default


def extract_list_field(text, patterns):
    """Extract a comma/newline separated list from text."""
    for pattern in patterns:
        match = re.search(pattern, text, re.IGNORECASE | re.MULTILINE | re.DOTALL)
        if match:
            raw = match.group(1).strip()
            items = re.split(r'[,\n•\-]+', raw)
            return [item.strip() for item in items if item.strip()]
    return []


def extract_business_hours(text):
    """Extract business hours from transcript."""
    hours = {
        "days": "Monday-Friday",
        "start": "08:00",
        "end": "17:00",
        "timezone": "EST"
    }
    days_match = re.search(
        r'(?:open|hours|available|operate)\s*(?:are\s*)?(?:from\s*)?(monday[^.]*(?:friday|saturday|sunday))',
        text, re.IGNORECASE
    )
    if days_match:
        hours["days"] = days_match.group(1).strip()

    time_match = re.search(
        r'(\d{1,2}(?::\d{2})?\s*(?:am|AM|a\.m\.))\s*(?:to|[-\u2013])\s*(\d{1,2}(?::\d{2})?\s*(?:pm|PM|p\.m\.))',
        text
    )
    if time_match:
        hours["start"] = time_match.group(1).strip()
        hours["end"] = time_match.group(2).strip()

    tz_match = re.search(r'\b(EST|CST|MST|PST|EDT|CDT|MDT|PDT|Eastern|Central|Mountain|Pacific)\b', text, re.IGNORECASE)
    if tz_match:
        hours["timezone"] = tz_match.group(1).strip()

    return hours


def extract_memo(text, account_id):
    """Extract full account memo from transcript text."""
    unknowns = []

    company_name = extract_field(text, [
        r'(?:company|business|we\'re|we are|this is)\s+(?:called\s+|named\s+|is\s+)?["\'\']?([A-Z][A-Za-z0-9 &\'\'-]+)',
        r'^(?:Welcome to|Thank you for calling)\s+([A-Z][A-Za-z0-9 &\'\'-]+)',
    ])
    if not company_name:
        company_name = "UNKNOWN"
        unknowns.append("Company name not found in transcript")

    business_hours = extract_business_hours(text)

    office_address = extract_field(text, [
        r'(?:address|located|office)\s+(?:is\s+|at\s+)?["\'\']?([0-9]+[^."\n]{5,80})',
        r'(\d+\s+[A-Z][a-z]+\s+(?:St|Street|Ave|Avenue|Blvd|Boulevard|Dr|Drive|Rd|Road|Way|Lane|Ln)[^."\n]{0,60})',
    ])
    if not office_address:
        unknowns.append("Office address not found in transcript")

    services = extract_list_field(text, [
        r'(?:services?|we (?:offer|provide|do|handle))[:\s]+([^.]{10,200})',
        r'(?:include|such as|like)[:\s]+([^.]{10,200})',
    ])
    if not services:
        unknowns.append("Services list not clearly identified")

    emergency_def = extract_field(text, [
        r'(?:emergency|emergencies|urgent)\s+(?:is|means|includes?|would be)[:\s]+([^.]{10,200})',
        r'(?:consider|define)\s+(?:an?\s+)?emergency\s+(?:as\s+)?([^.]{10,200})',
    ])
    if not emergency_def:
        emergency_def = "Not explicitly defined"
        unknowns.append("Emergency definition not found in transcript")

    emergency_routing = extract_field(text, [
        r'(?:emergency|urgent)\s+(?:calls?\s+)?(?:go|route|transfer|send|forward)\s+(?:to\s+)?([^.]{5,150})',
    ])
    if not emergency_routing:
        emergency_routing = "Not specified"
        unknowns.append("Emergency routing rules not found")

    non_emergency_routing = extract_field(text, [
        r'(?:non[- ]?emergency|regular|normal|routine)\s+(?:calls?\s+)?(?:go|route|transfer|send|forward)\s+(?:to\s+)?([^.]{5,150})',
    ])
    if not non_emergency_routing:
        non_emergency_routing = "Not specified"
        unknowns.append("Non-emergency routing rules not found")

    transfer_timeout = extract_field(text, [
        r'(?:timeout|wait|ring)\s+(?:for\s+)?(\d+\s*(?:seconds?|sec|rings?))',
    ], "30 seconds")

    transfer_retries = extract_field(text, [
        r'(?:retry|retries|try)\s+(?:up to\s+)?(\d+)\s*(?:times?)?',
    ], "2")

    fallback = extract_field(text, [
        r'(?:fallback|if (?:no one|nobody) answers|if.*(?:fail|unavailable))[,:\s]+([^.]{10,200})',
    ], "We will make sure someone calls you back as soon as possible.")

    integration = extract_list_field(text, [
        r'(?:integration|software|system|platform|CRM|tool)\s+(?:we use|is|are)[:\s]+([^.]{5,200})',
        r'(?:use|using|connect(?:ed)? (?:to|with))\s+([A-Z][A-Za-z0-9 ,&]+(?:CRM|software|system|platform))',
    ])
    if not integration:
        unknowns.append("Integration/software constraints not mentioned")

    after_hours_flow = extract_field(text, [
        r'(?:after hours|after-hours|outside (?:business )?hours)[,:\s]+([^.]{10,300})',
    ], "Take message and dispatch emergencies to on-call team.")

    office_hours_flow = extract_field(text, [
        r'(?:during (?:business |office )?hours|when (?:we\'re |we are )?open)[,:\s]+([^.]{10,300})',
    ], "Answer calls and transfer to appropriate department.")

    notes_raw = extract_field(text, [
        r'(?:note|important|keep in mind|remember)[:\s]+([^.]{10,300})',
    ])

    memo = {
        "account_id": account_id,
        "company_name": company_name,
        "business_hours": business_hours,
        "office_address": office_address or "Not provided",
        "services_supported": services if services else ["General services"],
        "emergency_definition": emergency_def,
        "emergency_routing_rules": emergency_routing,
        "non_emergency_routing_rules": non_emergency_routing,
        "call_transfer_rules": {
            "timeout": transfer_timeout,
            "retries": transfer_retries,
            "fallback_message": fallback
        },
        "integration_constraints": integration if integration else [],
        "after_hours_flow_summary": after_hours_flow,
        "office_hours_flow_summary": office_hours_flow,
        "questions_or_unknowns": unknowns,
        "notes": notes_raw or "",
        "version": "v1"
    }

    return memo


def process_all():
    """Process all demo call transcripts."""
    data_dir = os.path.abspath(DATA_DIR)
    if not os.path.exists(data_dir):
        print(f"No demo_calls directory found at {data_dir}")
        return

    files = [f for f in os.listdir(data_dir) if f.endswith('.txt')]
    if not files:
        print("No transcript files found in demo_calls/")
        return

    for filename in sorted(files):
        account_id = extract_account_id(filename)
        filepath = os.path.join(data_dir, filename)
        print(f"Processing demo transcript: {filename} -> {account_id}")

        with open(filepath, 'r', encoding='utf-8') as f:
            text = f.read()

        memo = extract_memo(text, account_id)

        out_dir = os.path.join(os.path.abspath(OUTPUT_DIR), account_id, 'v1')
        os.makedirs(out_dir, exist_ok=True)

        memo_path = os.path.join(out_dir, 'account_memo.json')
        with open(memo_path, 'w', encoding='utf-8') as f:
            json.dump(memo, f, indent=2)

        print(f"  Saved: {memo_path}")

    print("Demo extraction complete.")


if __name__ == '__main__':
    process_all()
