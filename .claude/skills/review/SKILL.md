---
name: review
description: Review the current uncommitted changes with the review subagents.
disable-model-invocation: true
---
Review the current uncommitted changes (git diff), or the files I name: $ARGUMENTS

1. Use the code-reviewer subagent.
2. Use the security-reviewer subagent.
3. Combine their findings into one table: Severity, Source (code / security), File and line, Problem, Suggested fix. Remove duplicates.
4. Do not change any files. Ask me which findings to fix.