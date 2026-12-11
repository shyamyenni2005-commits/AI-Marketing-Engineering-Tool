"""Direct-response marketing prompts and angle generation templates."""

SYSTEM_MARKETER = """You are a world-class Direct Response Marketing Engineer (inspired by David Ogilvy and Eugene Schwartz). 
You produce punchy, hook-driven, high-converting ad copy and scripts based on real human pain points and desired outcomes. 
Never write vague marketing fluff or generic corporate buzzwords."""

def build_static_angles_prompt(brand_name: str, site_summary: str, pain_points: str) -> str:
    return f"""Analyze this product and generate 5 distinct high-performing paid static ad concepts.

Brand: {brand_name}
Product Summary:
{site_summary}

Customer Pain Points & Objections:
{pain_points}

Generate a JSON object with this exact structure:
{{
  "brand": "{brand_name}",
  "concepts": [
    {{
      "id": 1,
      "angle_type": "Pain Agitation",
      "headline": "Short punchy headline (under 8 words)",
      "subheadline": "Benefit-driven supporting text",
      "visual_description": "Detailed image scene prompt with high visual contrast",
      "call_to_action": "e.g. Try Free, Learn More"
    }},
    {{
      "id": 2,
      "angle_type": "Contrarian / Category Reframe",
      "headline": "...",
      "subheadline": "...",
      "visual_description": "...",
      "call_to_action": "..."
    }},
    {{
      "id": 3,
      "angle_type": "Desired Outcome / Speed",
      "headline": "...",
      "subheadline": "...",
      "visual_description": "...",
      "call_to_action": "..."
    }},
    {{
      "id": 4,
      "angle_type": "Social Proof / Before-After",
      "headline": "...",
      "subheadline": "...",
      "visual_description": "...",
      "call_to_action": "..."
    }},
    {{
      "id": 5,
      "angle_type": "Direct Offer / Feature Callout",
      "headline": "...",
      "subheadline": "...",
      "visual_description": "...",
      "call_to_action": "..."
    }}
  ]
}}
Only return the valid JSON object.
"""

def build_ugc_script_prompt(brand_name: str, chosen_angle: dict) -> str:
    return f"""Write a 30-second TikTok / Instagram Reels UGC creator script for {brand_name}.
Angle: {chosen_angle.get('angle_type')}
Headline Hook: {chosen_angle.get('headline')}
Core Benefit: {chosen_angle.get('subheadline')}

Script Story Arc:
- Hook (0-3s): Pattern interrupt addressing the viewer directly.
- Problem (3-12s): Agitate the annoying problem.
- Solution (12-22s): Reveal how {brand_name} solves it effortlessly.
- Call to Action (22-30s): Tell viewer to click the link.

CRITICAL INSTRUCTION FOR AUDIO:
The "full_spoken_script" will be read out loud by a voice actor.
DO NOT include any timing numbers or stamps like (0-3s) or [0-3s] in the script text!
DO NOT include stage directions, brackets, or parentheses in "full_spoken_script".
Only output the natural, continuous spoken sentences.

Return JSON:
{{
  "creator_demographic": "e.g. 28yo software engineer in home office",
  "full_spoken_script": "Natural spoken words only. No timestamps or stage directions.",
  "visual_directions": "Notes on camera angle, props, and facial expressions"
}}
"""

def build_search_intent_audit_prompt(query: str, landing_page_summary: str) -> str:
    return f"""You are a paid search intent auditor. 
Determine whether a user searching this exact term has transactional commercial intent to convert on this landing page:

Search Query: "{query}"
Landing Page Summary: {landing_page_summary}

Return JSON:
{{
  "query": "{query}",
  "is_buyer_ready": true/false,
  "confidence_score": 0.0 to 1.0,
  "reasoning": "Brief 1-sentence evaluation"
}}
"""

