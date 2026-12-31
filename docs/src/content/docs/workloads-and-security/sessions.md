---
title: Sessions
description: Save and resume inference state in its active network context.
---

Session commands manage saved inference state. Use the same context and authority that owns the session. A saved engine session is independent of the short-lived credential created for `fdc run`.

```sh
fdc session list
fdc session inspect SESSION_ID
fdc session save SESSION_ID --request REQUEST_ID
fdc session restore SESSION_ID
fdc session remove SESSION_ID
```

Save references an existing request ID. Restore uses the saved session identity. Inspect its status before reuse and remove state when its retention is no longer needed.

`fdc session fork SESSION_ID NAME` is parsed, but the current handler returns `session fork RPC unavailable`. The supported save, restore and remove verbs delegate to the corresponding control operations.
