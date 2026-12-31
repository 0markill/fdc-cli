---
title: Deadline jobs
description: Submit durable inference with explicit deadlines, retention and privacy.
---

Send work to FDC as a background job when you can collect the answer later. You choose when the work is due and how long FDC should keep the result.

## Submit a job

Run `fdc models` and find the model you want to use. Copy its `deployment=` ID and `created=` revision. Together they identify that exact deployment, even if someone later recreates it.

Save your request as a JSON object in `./input.json`. Use the chat request format, for example:

```json
{
  "messages": [
    {"role": "user", "content": "Summarize the benefits of keeping a changelog."}
  ]
}
```

FDC picks the model from the deployment you specify. If you include a `model` field, use that deployment’s public model name.

Fill in the placeholders with the deployment details, a fresh UUIDv7 for the operation, and two absolute Unix timestamps in milliseconds. The deadline is when the job is due. The retention timestamp is when FDC can discard the result.

```sh
fdc job submit --operation-id OPERATION_ID --deployment DEPLOYMENT_ID \
  --created-revision CREATED_REVISION --deadline DEADLINE_UNIX_MS \
  --retain RETAIN_UNTIL_UNIX_MS --input-file ./input.json --private
```

FDC uploads your input in chunks and checks the server’s reply before printing the job ID. Save that ID to check on the job later.

:::tip[Retry with the same operation ID]
If you lose the reply, retry with the same operation ID, deployment and creation revision, timestamps, privacy setting, and input. Use a fresh ID for each new job.
:::

Jobs are private by default. FDC adds `"private": true` to the request even if you omit `--private`. If this job is allowed to use an external provider, pass `--allow-external-fallback` in place of `--private`. This skips the automatic privacy mark. External dispatch still needs a matching route and permission under your serving policy.

## Watch and retrieve

List your jobs or follow one until it finishes. Replace `JOB_ID` with the ID from submission.

```sh
fdc job list
fdc job watch JOB_ID
```

Once the job succeeds, save its result before the retention deadline. Use a directory only you can access if the output contains private data.

```sh
fdc job result JOB_ID --output-file ./result.json
```

To ask FDC to stop a job you no longer need, run:

```sh
fdc job cancel JOB_ID
```

You can also submit a job from an [MCP client](/fdc-cli/integrations/mcp-stdio/). FDC asks for your approval before sending it.
