---
name: log
description: Draft an AI usage log entry from this session.
disable-model-invocation: true
---
Draft an entry for docs/AI_LOG.md about: $ARGUMENTS

Use the same format as the existing entries: a heading with the next entry number, today's date and a title, then Tools, What I did, What the AI produced, What was wrong or what I changed, and a one-line Takeaway.
Base it only on what actually happened in this session. Be specific about mistakes that were caught. Keep it under 8 lines.
Show me the draft in the chat only. Do not write to docs/AI_LOG.md; I will edit and add it myself.