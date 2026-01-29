"""Summary prompts for OpenAI."""

DAILY_SUMMARY_PROMPT = """Create a morning brief from these active items:

Active Projects:
{projects}

People to Follow Up With:
{followups}

Format as a concise WhatsApp message (under 500 chars).
Start with "Good morning!" and prioritize the most important items.
Be actionable - tell me exactly what to focus on today."""

WEEKLY_REVIEW_PROMPT = """Review this week's Second Brain activity:

Captured Items This Week:
{activity}

All Active Projects:
{projects}

People Database:
{people}

Create a weekly review with exactly these sections:

📅 WHAT HAPPENED THIS WEEK
• [3 bullet points summarizing key captures]

🔄 ACTIVE LOOPS
• [List ongoing projects/follow-ups needing attention]

💡 THREE SUGGESTIONS FOR NEXT WEEK
1. [Actionable suggestion based on patterns]
2. [Another suggestion]
3. [Another suggestion]

🔍 RECURRING THEME
[One insight about a pattern you noticed in this week's captures]

Keep the entire message under 1500 characters for WhatsApp."""
