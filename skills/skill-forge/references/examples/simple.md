# Manual notification check

Pair the skill with an explicit invocation policy because it contacts an external service.

## Generated SKILL.md

```yaml
---
name: test-notification-sender
description: Sends test notifications to configured channels. Use when testing alerting pipelines, verifying webhook delivery, or debugging notification routing.
disable-model-invocation: true
---
```

```markdown
# Test Notification Sender

Send test notifications to verify alerting pipelines.

## Instructions

### Step 1: Identify Target
Use the authorized target from the request. Ask for missing details before sending anything.
- Channel type (Slack, PagerDuty, email, webhook)
- Environment (staging/production)

### Step 2: Send Test
Send one authorized test through the configured integration. Keep credentials out of output.
Include a timestamp and a unique test identifier in the payload.

### Step 3: Verify Delivery
Distinguish provider acceptance from confirmed delivery. If it fails:
- Check webhook URL is reachable
- Verify auth token is valid
- Check channel/routing configuration

## Common Issues

### Slack returns 403
Token scope missing. Needs `chat:write` and `incoming-webhook`.

### PagerDuty dedup
Test events with same dedup_key merge. Use unique keys per test.
```

## Generated agents/openai.yaml

```yaml
policy:
  allow_implicit_invocation: false
```

Manual selection controls when the skill loads. Sending a notification
still requires authorization for the intended destination.
