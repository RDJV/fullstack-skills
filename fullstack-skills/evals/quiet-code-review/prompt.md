---
description: A review of one change is not an assessment of the project.
tags: [trigger]
max_turns: 4
allowed_tools: [Read, Glob, Grep, Skill]
---

Review this change for bugs, in three lines at most:

```diff
-  if (user.age > 18) {
+  if (user.age >= 18) {
```
