---
title: Sessions
description: Save and resume inference state in its active network context.
---

Save a session when you want to come back to a model’s working state later. Use the same FDC context and credentials that own the session when you return.

## Find and save a session

List your sessions, then inspect the one you want to keep. Replace `SESSION_ID` with its ID.

```sh
fdc session list
fdc session inspect SESSION_ID
```

To save the session, give FDC the ID of an existing request. The `--request` flag tells FDC which request’s state to save.

```sh
fdc session save SESSION_ID --request REQUEST_ID
```

## Restore or remove a session

Check the saved session with `fdc session inspect SESSION_ID` before restoring it. When you’re done with a saved session, remove it from the network.

```sh
fdc session restore SESSION_ID
fdc session remove SESSION_ID
```

:::note
A saved session stores model state. The short-lived credential from `fdc run` gives a client access for one launch.
:::

### Copy a session

Atomically forks a subject-scoped saved session to a new name using a fenced authority transaction (`source` stays unchanged and shared checkpoint blobs survive until both are erased): `fdc session fork SESSION_ID NAME`.
