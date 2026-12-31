---
title: Deadline jobs
description: Submit durable inference with explicit deadlines, retention and privacy.
---

Use a deadline job for work that can complete asynchronously. Supply the exact deployment ID and its creation revision so the submission remains bound to that deployment incarnation.

```sh
fdc job submit --operation-id OPERATION_ID --deployment DEPLOYMENT_ID \
  --created-revision CREATED_REVISION --deadline DEADLINE_UNIX_MS \
  --retain RETAIN_UNTIL_UNIX_MS --input-file ./input.json --private
```

Use a fresh valid operation ID for each distinct job. `--deadline` and `--retain` are absolute Unix timestamps in milliseconds. The input file must contain a JSON object in the control plane’s accepted job request format. The client hashes the serialized input, uploads it in bounded chunks and returns the job ID after verifying the final response identity.

The CLI defaults to private input and inserts `"private": true`. `--allow-external-fallback` opts out of that automatic mark and conflicts with `--private`. A request still needs eligible routes and permission under serving policy before external dispatch. Preserve the exact operation, deployment revision, timing and input when retrying the same submission.

## Watch and retrieve

```sh
fdc job list
fdc job watch JOB_ID
fdc job result JOB_ID --output-file ./result.json
fdc job cancel JOB_ID
```

Watch the job reach a terminal state before fetching its result. Retrieve output before the retention deadline and restrict local access to the output file. The [MCP integration](/fdc-cli/integrations/mcp-stdio/) can submit a job after explicit interactive consent.
