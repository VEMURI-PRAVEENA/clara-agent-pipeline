# Clara Agent Pipeline

A zero-cost, locally executable automation system that converts human call transcripts into structured operational rules and Retell AI voice agent configurations.

## Architecture

```
┌─────────────────┐     ┌──────────────┐     ┌────────────────────┐
│  Demo Call       │────▶│ extract_demo │────▶│ account_memo.json  │
│  Transcripts     │     │    .py       │     │      (v1)          │
└─────────────────┘     └──────────────┘     └────────┬───────────┘
                                                       │
                                                       ▼
                                              ┌────────────────────┐
                                              │ generate_agent.py  │
                                              └────────┬───────────┘
                                                       │
                                                       ▼
                                              ┌────────────────────┐
                                              │retell_agent_spec   │
                                              │   .json (v1)       │
                                              └────────────────────┘

┌─────────────────┐     ┌──────────────────┐     ┌─────────────┐
│  Onboarding      │────▶│extract_onboarding│────▶│ updates.json │
│  Transcripts     │     │      .py         │     └──────┬──────┘
└─────────────────┘     └──────────────────┘            │
                                                         ▼
                                               ┌─────────────────┐
                                  v1 memo ────▶│  apply_patch.py  │
                                               └────────┬────────┘
                                                        │
                                          ┌─────────────┼─────────────┐
                                          ▼             ▼             ▼
                                   v2 memo.json  v2 agent_spec  changelog.md
```

## Quick Start

```bash
cd clara-agent-pipeline
python scripts/run_pipeline.py
```

## Requirements
- Python 3.7+
- No external dependencies

## Pipeline

### Pipeline A — Demo Call Processing
1. Reads transcripts from `data/demo_calls/`
2. Extracts structured operational information
3. Generates `account_memo.json` (v1)
4. Generates `retell_agent_spec.json` (v1)

### Pipeline B — Onboarding Update
1. Reads transcripts from `data/onboarding_calls/`
2. Extracts updated operational rules
3. Merges updates with v1 memo → v2
4. Produces changelog

## Folder Structure

```
clara-agent-pipeline/
├── README.md
├── workflows/n8n_workflow.json
├── scripts/
│   ├── extract_demo.py
│   ├── generate_agent.py
│   ├── extract_onboarding.py
│   ├── apply_patch.py
│   └── run_pipeline.py
├── data/
│   ├── demo_calls/
│   │   ├── acct_001.txt
│   │   └── acct_002.txt
│   └── onboarding_calls/
│       ├── acct_001.txt
│       └── acct_002.txt
├── outputs/
│   └── accounts/  (generated)
└── changelog/     (generated)
```

## Sample Accounts
- **acct_001**: Greenfield Plumbing Services (Austin, TX)
- **acct_002**: Sunrise Family Dental (Phoenix, AZ)

## Known Limitations
- Regex-based extraction (no NLP/LLM)
- English only
- Missing data flagged in `questions_or_unknowns`
- List fields replaced, not appended
