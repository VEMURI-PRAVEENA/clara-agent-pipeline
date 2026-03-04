#!/usr/bin/env python3
"""Generate Retell AI agent spec from account memo."""

import os
import json
import glob

OUTPUT_DIR = os.path.join(os.path.dirname(__file__), '..', 'outputs', 'accounts')

BUSINESS_HOURS_PROMPT = """You are a professional virtual receptionist for {company_name}.

BUSINESS HOURS CALL FLOW:
1. Greet the caller warmly: "Thank you for calling {company_name}. How may I help you today?"
2. Ask the purpose of the call.
3. Collect the caller's full name and callback phone number.
4. Determine if the call is an emergency or non-emergency.
   - Emergency definition: {emergency_definition}
5. For emergencies: {emergency_routing}
6. For non-emergencies: {non_emergency_routing}
7. If the transfer fails, say: "{fallback_message}"
8. Ask: "Is there anything else I can help you with?"
9. Close the call politely: "Thank you for calling {company_name}. Have a great day!"

AFTER HOURS CALL FLOW:
1. Greet the caller: "Thank you for calling {company_name}. Our office is currently closed. Our business hours are {business_hours_display}."
2. Ask the purpose of the call.
3. Confirm if this is an emergency.
4. If emergency:
   a. Collect caller name, phone number, and service address immediately.
   b. Attempt to transfer to on-call team.
   c. If transfer fails, say: "I sincerely apologize. I will make sure someone contacts you as quickly as possible."
5. If non-emergency:
   a. Collect caller details for follow-up on the next business day.
   b. Say: "Someone from our team will reach out to you during our next business day."
6. Ask: "Is there anything else I can help you with?"
7. Close the call politely.

IMPORTANT RULES:
- Always be professional, calm, and empathetic.
- Never provide medical, legal, or technical advice.
- Always collect a callback number.
- Services supported: {services_list}
- Timezone: {timezone}
"""


def generate_agent_spec(memo, version="v1"):
    """Generate Retell agent spec from account memo."""
    bh = memo.get("business_hours", {})
    business_hours_display = f"{bh.get('days', 'Monday-Friday')} {bh.get('start', '8:00 AM')} - {bh.get('end', '5:00 PM')} {bh.get('timezone', 'EST')}"
    services_list = ", ".join(memo.get("services_supported", ["General services"]))
    transfer = memo.get("call_transfer_rules", {})

    system_prompt = BUSINESS_HOURS_PROMPT.format(
        company_name=memo.get("company_name", "the company"),
        emergency_definition=memo.get("emergency_definition", "Not defined"),
        emergency_routing=memo.get("emergency_routing_rules", "Transfer to on-call"),
        non_emergency_routing=memo.get("non_emergency_routing_rules", "Take a message"),
        fallback_message=transfer.get("fallback_message", "We will call you back shortly."),
        business_hours_display=business_hours_display,
        services_list=services_list,
        timezone=bh.get("timezone", "EST"),
    )

    spec = {
        "agent_name": f"{memo.get('company_name', 'Agent')} - Clara Voice Agent",
        "voice_style": "professional, warm, empathetic",
        "system_prompt": system_prompt,
        "key_variables": {
            "timezone": bh.get("timezone", "EST"),
            "business_hours": business_hours_display,
            "services_supported": memo.get("services_supported", []),
        },
        "call_transfer_protocol": {
            "timeout": transfer.get("timeout", "30 seconds"),
            "retries": transfer.get("retries", "2"),
        },
        "fallback_protocol": transfer.get("fallback_message", "We will call you back shortly."),
        "version": version,
    }

    return spec


def process_all(version="v1"):
    """Generate agent specs for all accounts at given version."""
    accounts_dir = os.path.abspath(OUTPUT_DIR)
    if not os.path.exists(accounts_dir):
        print("No accounts directory found. Run extract_demo.py first.")
        return

    for account_dir in sorted(glob.glob(os.path.join(accounts_dir, '*'))):
        account_id = os.path.basename(account_dir)
        memo_path = os.path.join(account_dir, version, 'account_memo.json')
        if not os.path.exists(memo_path):
            continue

        print(f"Generating agent spec for {account_id} ({version})")

        with open(memo_path, 'r', encoding='utf-8') as f:
            memo = json.load(f)

        spec = generate_agent_spec(memo, version)

        spec_path = os.path.join(account_dir, version, 'retell_agent_spec.json')
        with open(spec_path, 'w', encoding='utf-8') as f:
            json.dump(spec, f, indent=2)

        print(f"  Saved: {spec_path}")

    print("Agent spec generation complete.")


if __name__ == '__main__':
    process_all()
