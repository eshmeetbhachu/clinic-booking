---
name: story
description: Implement one Jira story end to end using the project workflow.
argument-hint: "[story-id, e.g. CB-6]"
disable-model-invocation: true
---
Implement story $ARGUMENTS following the project workflow.

1. Read the story and its acceptance criteria in docs/REQUIREMENTS_AND_DESIGN.md, and the current phase in docs/PLAN.md. If the story ID isn't found, stop and tell me.
2. Run git status. If there are uncommitted changes, stop and ask me what to do.
3. Propose a plan: which files change, what each acceptance criterion needs, and any question or risk. Wait for my approval before changing any code.
4. Implement the approved plan. Keep changes limited to this story.
5. Use the test-writer subagent to write and run tests for every acceptance criterion of $ARGUMENTS.
6. Use the code-reviewer subagent on the changes. If the story touches login, tokens, roles, appointments or patient data, also use the security-reviewer subagent.
7. Fix high-severity findings. If you changed code after the reviews, run the code-reviewer subagent again on just those changes. List any findings you didn't fix and why.
8. Finish with: criteria met (table), test results, review findings and what was fixed, and a suggested commit message like feat($ARGUMENTS): ... Do not commit.
9. Remind me to move $ARGUMENTS in Jira and add an AI log entry if anything notable happened.