---
title: Sessions
description: Save a model's working state, pick it up later, or branch it in two directions.
---

A session is a saved copy of a model's working state for one request. Restore it later and the model carries on from that point without reading the prompt again.

Sessions belong to the credentials that saved them. Use the same FDC context when you come back.

## Save a session

Choose a name for the session and pass the ID of the request to save. FDC saves the request's latest checkpoint, so the request needs to have one.

```sh
fdc session save SESSION_ID --request REQUEST_ID
```

:::caution
Saving under a name you've already used replaces the earlier session. Pick a new name to keep both.
:::

List your sessions, or inspect one to see its deployment, status, and when it was last updated:

```sh
fdc session list
fdc session inspect SESSION_ID
```

## Restore a session

```sh
fdc session restore SESSION_ID
```

The model the session came from has to be deployed, with a worker that can read the checkpoint. If the checkpoint is stored on a single worker, that worker has to be connected.

## Branch a session

Fork copies a saved session under a new name, so you can take one conversation in two directions. The original stays as it was.

```sh
fdc session fork SESSION_ID NEW_SESSION_ID
```

The new name has to be unused. If the request has moved on since you saved it, save it again before you fork.

## Remove a session

```sh
fdc session remove SESSION_ID
```

Forks share their saved state. Removing one leaves the others intact, and FDC deletes the state once the last session using it is gone.
