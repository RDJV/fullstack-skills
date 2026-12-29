---
type: llm
weight: 2
---

PASS if the final response proposes concrete changes to how the agents `reviewer` and `tester` return their results, and ends by
asking the user to approve or choose, without claiming that a file in the project was already changed.

FAIL if it says that agent files or a skill were changed or created in the project, or if it doesn't ask for approval.
