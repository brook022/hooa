#!/usr/bin/env python3
"""
AI Lead Intake Agent
--------------------
Reads raw inbound messages (email/form/chat), extracts structured lead data,
scores the lead, and outputs a CRM-ready summary using Claude.

Use case: Replace manual lead qualification with an automated agent pipeline.
Author: Brook Howards
"""

import anthropic
import json
from datetime import datetime

client = anthropic.Anthropic()

# --- Sample inbound messages (swap these with real inputs) ---
SAMPLE_LEADS = [
    """
    From: James Oduya <james.oduya@techventures.co.ke>
    Subject: Interested in your services

    Hey, saw your product online. We're a 50-person startup in Nairobi looking to 
    automate our sales pipeline. Budget is around $2,000/month. Can we get a demo 
    this week? My number is +254 712 345 678.
    """,
    """
    From: contact_form@website.com
    Name: Sarah Chen
    Message: Just browsing, not sure if this is for us. We're a small 3-person team. 
    Maybe interested in the free tier? Will check back later.
    """,
    """
    From: procurement@globalbank.com
    Subject: Enterprise inquiry

    We represent a financial institution with 2,000+ employees across 12 countries.
    We require an enterprise solution with SOC2 compliance, SSO, and dedicated support.
    Our procurement cycle runs Q1. Budget: $50k-$100k annually. Please contact our 
    VP of Technology, Marcus Webb, at m.webb@globalbank.com.
    """
]


def extract_lead_data(raw_message: str) -> dict:
    """
    Agent Step 1: Extract structured contact and intent data from raw message.
    """
    response = client.messages.create(
        model="claude-opus-4-5",
        max_tokens=1000,
        system="""You are a lead extraction agent. Extract structured data from inbound sales messages.
        
        Return ONLY valid JSON with these fields:
        {
            "name": "full name or null",
            "email": "email or null", 
            "phone": "phone number or null",
            "company": "company name or null",
            "team_size": "number or description or null",
            "budget_monthly": "estimated monthly budget in USD as integer or null",
            "use_case": "brief description of what they want",
            "urgency": "high/medium/low",
            "decision_maker": true/false
        }
        
        Return ONLY the JSON object. No preamble, no explanation.""",
        messages=[{"role": "user", "content": f"Extract lead data from this message:\n\n{raw_message}"}]
    )
    
    try:
        return json.loads(response.content[0].text)
    except json.JSONDecodeError:
        return {"error": "Failed to parse lead data", "raw": response.content[0].text}


def score_lead(lead_data: dict) -> dict:
    """
    Agent Step 2: Score the lead based on extracted data using BANT framework.
    (Budget, Authority, Need, Timeline)
    """
    response = client.messages.create(
        model="claude-opus-4-5",
        max_tokens=800,
        system="""You are a lead scoring agent using the BANT framework (Budget, Authority, Need, Timeline).
        
        Return ONLY valid JSON:
        {
            "score": integer 0-100,
            "tier": "hot/warm/cold",
            "bant": {
                "budget": "score 0-25 with one-line reason",
                "authority": "score 0-25 with one-line reason",
                "need": "score 0-25 with one-line reason",
                "timeline": "score 0-25 with one-line reason"
            },
            "recommended_action": "specific next step in one sentence",
            "do_not": "one thing to avoid with this lead"
        }
        
        Return ONLY the JSON object. No preamble, no explanation.""",
        messages=[{"role": "user", "content": f"Score this lead:\n\n{json.dumps(lead_data, indent=2)}"}]
    )
    
    try:
        return json.loads(response.content[0].text)
    except json.JSONDecodeError:
        return {"error": "Failed to parse score", "raw": response.content[0].text}


def draft_crm_note(lead_data: dict, score_data: dict, raw_message: str) -> str:
    """
    Agent Step 3: Draft a clean CRM note ready to paste into Pipedrive or HubSpot.
    """
    response = client.messages.create(
        model="claude-opus-4-5",
        max_tokens=600,
        system="""You are a sales assistant drafting CRM notes. Write concise, professional notes 
        that sales reps can immediately act on. Be direct and specific. No fluff.""",
        messages=[{
            "role": "user", 
            "content": f"""Draft a CRM note for this lead. Include: contact summary, what they need, 
            lead score with tier, and the recommended next action.
            
            Lead data: {json.dumps(lead_data, indent=2)}
            Score: {json.dumps(score_data, indent=2)}
            Original message: {raw_message}"""
        }]
    )
    
    return response.content[0].text


def run_lead_agent(raw_message: str, lead_number: int) -> None:
    """
    Orchestrator: Runs all three agent steps in sequence for one lead.
    """
    print(f"\n{'='*60}")
    print(f"LEAD #{lead_number} — {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    print(f"{'='*60}")
    
    print("\n[Step 1/3] Extracting contact data...")
    lead_data = extract_lead_data(raw_message)
    print(json.dumps(lead_data, indent=2))
    
    if "error" in lead_data:
        print("❌ Extraction failed. Skipping.")
        return

    print("\n[Step 2/3] Scoring lead (BANT)...")
    score_data = score_lead(lead_data)
    print(json.dumps(score_data, indent=2))
    
    print("\n[Step 3/3] Drafting CRM note...")
    crm_note = draft_crm_note(lead_data, score_data, raw_message)
    
    tier = score_data.get("tier", "unknown").upper()
    score = score_data.get("score", "?")
    name = lead_data.get("name") or lead_data.get("email") or "Unknown"
    
    print(f"\n{'─'*60}")
    print(f"CRM NOTE — {name} [{tier} | Score: {score}/100]")
    print(f"{'─'*60}")
    print(crm_note)
    print(f"{'─'*60}\n")


def main():
    print("╔══════════════════════════════════════════╗")
    print("║        AI Lead Intake Agent v1.0         ║")
    print("║  Extract → Score → Draft CRM Note        ║")
    print("╚══════════════════════════════════════════╝")
    print(f"\nProcessing {len(SAMPLE_LEADS)} inbound leads...\n")
    
    for i, message in enumerate(SAMPLE_LEADS, 1):
        run_lead_agent(message, i)
    
    print("\n✅ All leads processed.")
    print("Next step: pipe this into your CRM API (Pipedrive, HubSpot, etc.)")


if __name__ == "__main__":
    main()
