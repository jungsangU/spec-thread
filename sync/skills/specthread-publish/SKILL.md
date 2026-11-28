---
name: specthread-publish
description: Manually publish completed official records from the original SpecThread app project to Team. Use only when the user explicitly asks to publish this project.
---

From the explicitly identified Original Project folder, run `./specthread publish` once. On Windows, use `python specthread publish`. Pass `-m` only if the user supplied a publication message. The app command uses the connection saved by `./specthread connect`. If the app is unconnected, the user can run `connect` in their terminal. Never solicit passwords or tokens in chat.

Do not select individual records, amend or summarize official records, rerun Gates, invoke Git, recover an interrupted Core integration, or schedule a publication. Report the command's status and receipt. An explicit subsequent invocation may resume the same pending request after a network interruption.
