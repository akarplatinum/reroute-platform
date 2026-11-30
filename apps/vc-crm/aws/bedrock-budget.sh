#!/usr/bin/env bash
# Bedrock access + a $100/month ceiling for the ReRoute VC CRM.
#
# Creates, idempotently:
#   1. ReRouteCrmBedrockInvoke  — IAM policy, Claude invoke only, nothing else
#   2. reroute-vc-crm-bedrock   — IAM user the Cloudflare Worker signs as
#   3. ReRouteCrmBedrockDenyAll — the policy the budget slams on at 100%
#   4. ReRouteBudgetsActionRole — role AWS Budgets assumes to apply (3)
#   5. reroute-bedrock-alerts   — SNS topic, email subscription
#   6. reroute-bedrock-monthly  — $100 COST budget filtered to Bedrock, with
#                                 alerts at 50/80/100% actual + 100% forecast,
#                                 and an automatic hard cutoff at 100%
#
# Usage:  ./aws/bedrock-budget.sh you@example.com [profile] [cap-usd]
#
# Re-running is safe: every step tolerates "already exists".
#
# NOTE ON THE CUTOFF. AWS Budgets is a *lagging* control — Bedrock usage can
# take hours to land in Cost Explorer, so the deny policy fires after the fact,
# not at the moment you cross $100. The real-time cap is the D1 spend ledger in
# src/worker.js, which refuses the call before it is made. This script is the
# backstop for anything that bypasses the Worker (local scripts, the console).
set -euo pipefail

EMAIL="${1:?usage: $0 <alert-email> [aws-profile] [cap-usd]}"
# Empty means "whatever the CLI resolves by itself" — on this machine that is the
# `default` profile, which signs in with `aws login`, not IAM Identity Center.
# Pass a profile name only if you actually have one; the `reroute` SSO profile in
# intern-bedrock-setup.md is set up on the interns' machines, not on this one.
PROFILE="${2:-}"
CAP="${3:-100}"

ACCOUNT=895576357705
REGION=us-east-1              # Budgets + SNS live here; Bedrock calls also default here
USER_NAME=reroute-vc-crm-bedrock
BUDGET_NAME=reroute-bedrock-monthly
TOPIC_NAME=reroute-bedrock-alerts
ROLE_NAME=ReRouteBudgetsActionRole

AWS="aws${PROFILE:+ --profile $PROFILE} --region $REGION"
INVOKE_ARN="arn:aws:iam::${ACCOUNT}:policy/ReRouteCrmBedrockInvoke"
DENY_ARN="arn:aws:iam::${ACCOUNT}:policy/ReRouteCrmBedrockDenyAll"
ROLE_ARN="arn:aws:iam::${ACCOUNT}:role/${ROLE_NAME}"
TOPIC_ARN="arn:aws:sns:${REGION}:${ACCOUNT}:${TOPIC_NAME}"

say() { printf '\n\033[1m== %s\033[0m\n' "$1"; }
ok()  { printf '   %s\n' "$1"; }

# Verify the session before creating anything, so a half-built setup can't
# happen on an expired token.
CALLER=$($AWS sts get-caller-identity --query Arn --output text 2>&1) || {
  cat >&2 <<EOF
No valid AWS session.

  aws login --remote${PROFILE:+ --profile $PROFILE}

Use --remote on this box: it is a Chromebook Linux container with no browser to
open, so the same-device flow just sits there until the authorization expires.
--remote prints a URL and a code to complete on your phone or ChromeOS side.

(\`aws sso login --profile reroute\` will not work here. That profile belongs to
the IAM Identity Center setup in intern-bedrock-setup.md and is not configured
on this machine — \`aws configure list-profiles\` shows only \`default\`.)
EOF
  exit 1
}
say "signed in as $CALLER"
case "$CALLER" in
  *:root)
    # Not fatal, and root can do everything below. Worth one line because AWS is
    # progressively restricting root actions, and because the access key this
    # mints for the Worker should belong to the scoped IAM user either way.
    ok "note: this is the account root user. Fine for this one-off setup." ;;
esac

say "1/6  invoke policy"
# Scoped to Claude only, and to the us-* cross-region inference profiles the
# CRM actually calls. A leaked key from this user cannot create resources,
# read S3, or invoke a non-Claude model.
# Two action families, because there are two Bedrock integrations and the CRM
# uses the newer one:
#
#   bedrock-mantle:CreateInference  — the Messages API at
#     bedrock-mantle.{region}.api.aws/anthropic/v1/messages. This is what
#     src/worker.js signs for, and the only path that serves Opus 4.7 and later.
#     AWS does not document a resource-level ARN for it, so it is granted on "*".
#     The action is narrow enough that this is not a meaningful widening: it
#     buys inference and nothing else. Restrict *which* models by toggling them
#     in Bedrock model access in the console.
#
#   bedrock:InvokeModel*            — the legacy bedrock-runtime path, kept only
#     so check-bedrock-access.sh and the Opus 4.6 examples in
#     intern-bedrock-setup.md keep working. Scoped to Anthropic models.
cat > /tmp/rr-bedrock-invoke.json <<JSON
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "MessagesApiInference",
      "Effect": "Allow",
      "Action": "bedrock-mantle:CreateInference",
      "Resource": "*"
    },
    {
      "Sid": "LegacyInvokeClaudeOnly",
      "Effect": "Allow",
      "Action": [
        "bedrock:InvokeModel",
        "bedrock:InvokeModelWithResponseStream"
      ],
      "Resource": [
        "arn:aws:bedrock:*::foundation-model/anthropic.*",
        "arn:aws:bedrock:*:${ACCOUNT}:inference-profile/us.anthropic.*"
      ]
    },
    {
      "Sid": "ListModelsForHealthcheck",
      "Effect": "Allow",
      "Action": ["bedrock:ListFoundationModels", "bedrock:GetFoundationModel"],
      "Resource": "*"
    }
  ]
}
JSON
if $AWS iam get-policy --policy-arn "$INVOKE_ARN" >/dev/null 2>&1; then
  $AWS iam create-policy-version --policy-arn "$INVOKE_ARN" \
    --policy-document file:///tmp/rr-bedrock-invoke.json --set-as-default >/dev/null
  ok "updated $INVOKE_ARN"
else
  $AWS iam create-policy --policy-name ReRouteCrmBedrockInvoke \
    --policy-document file:///tmp/rr-bedrock-invoke.json >/dev/null
  ok "created $INVOKE_ARN"
fi

say "2/6  worker IAM user"
$AWS iam get-user --user-name "$USER_NAME" >/dev/null 2>&1 \
  || { $AWS iam create-user --user-name "$USER_NAME" >/dev/null; ok "created $USER_NAME"; }
$AWS iam attach-user-policy --user-name "$USER_NAME" --policy-arn "$INVOKE_ARN"
ok "invoke policy attached"

say "3/6  deny policy (the cutoff)"
cat > /tmp/rr-bedrock-deny.json <<'JSON'
{
  "Version": "2012-10-17",
  "Statement": [{
    "Sid": "BudgetCutoff",
    "Effect": "Deny",
    "Action": "bedrock:*",
    "Resource": "*"
  }]
}
JSON
$AWS iam get-policy --policy-arn "$DENY_ARN" >/dev/null 2>&1 \
  || { $AWS iam create-policy --policy-name ReRouteCrmBedrockDenyAll \
         --policy-document file:///tmp/rr-bedrock-deny.json >/dev/null; ok "created $DENY_ARN"; }

say "4/6  budgets action role"
cat > /tmp/rr-budgets-trust.json <<'JSON'
{
  "Version": "2012-10-17",
  "Statement": [{
    "Effect": "Allow",
    "Principal": {"Service": "budgets.amazonaws.com"},
    "Action": "sts:AssumeRole"
  }]
}
JSON
$AWS iam get-role --role-name "$ROLE_NAME" >/dev/null 2>&1 \
  || { $AWS iam create-role --role-name "$ROLE_NAME" \
         --assume-role-policy-document file:///tmp/rr-budgets-trust.json >/dev/null; ok "created $ROLE_NAME"; }
$AWS iam put-role-policy --role-name "$ROLE_NAME" --policy-name AttachDenyOnBudgetBreach \
  --policy-document "$(cat <<JSON
{
  "Version": "2012-10-17",
  "Statement": [{
    "Effect": "Allow",
    "Action": ["iam:AttachUserPolicy", "iam:DetachUserPolicy"],
    "Resource": "arn:aws:iam::${ACCOUNT}:user/${USER_NAME}"
  }]
}
JSON
)"
ok "role may attach the deny policy to $USER_NAME"

say "5/6  SNS topic + email alert"
$AWS sns create-topic --name "$TOPIC_NAME" >/dev/null
$AWS sns subscribe --topic-arn "$TOPIC_ARN" --protocol email --notification-endpoint "$EMAIL" >/dev/null
ok "subscribed $EMAIL — CONFIRM THE EMAIL AWS JUST SENT, or alerts go nowhere"
# Budgets must be allowed to publish to the topic.
$AWS sns set-topic-attributes --topic-arn "$TOPIC_ARN" --attribute-name Policy \
  --attribute-value "$(cat <<JSON
{
  "Version": "2012-10-17",
  "Statement": [{
    "Effect": "Allow",
    "Principal": {"Service": "budgets.amazonaws.com"},
    "Action": "SNS:Publish",
    "Resource": "${TOPIC_ARN}"
  }]
}
JSON
)"
ok "budgets may publish to the topic"

say "6/6  \$${CAP} monthly budget + alerts"
cat > /tmp/rr-budget.json <<JSON
{
  "BudgetName": "${BUDGET_NAME}",
  "BudgetLimit": {"Amount": "${CAP}", "Unit": "USD"},
  "TimeUnit": "MONTHLY",
  "BudgetType": "COST",
  "CostFilters": {"Service": ["Amazon Bedrock"]},
  "CostTypes": {"IncludeTax": true, "IncludeSubscription": true, "UseBlended": false}
}
JSON
# Three actual thresholds plus a forecast alarm, so you hear about a runaway
# job the day it starts rather than at the cap.
cat > /tmp/rr-notify.json <<JSON
[
 {"Notification":{"NotificationType":"ACTUAL","ComparisonOperator":"GREATER_THAN","Threshold":50,"ThresholdType":"PERCENTAGE"},
  "Subscribers":[{"SubscriptionType":"EMAIL","Address":"${EMAIL}"},{"SubscriptionType":"SNS","Address":"${TOPIC_ARN}"}]},
 {"Notification":{"NotificationType":"ACTUAL","ComparisonOperator":"GREATER_THAN","Threshold":80,"ThresholdType":"PERCENTAGE"},
  "Subscribers":[{"SubscriptionType":"EMAIL","Address":"${EMAIL}"},{"SubscriptionType":"SNS","Address":"${TOPIC_ARN}"}]},
 {"Notification":{"NotificationType":"ACTUAL","ComparisonOperator":"GREATER_THAN","Threshold":100,"ThresholdType":"PERCENTAGE"},
  "Subscribers":[{"SubscriptionType":"EMAIL","Address":"${EMAIL}"},{"SubscriptionType":"SNS","Address":"${TOPIC_ARN}"}]},
 {"Notification":{"NotificationType":"FORECASTED","ComparisonOperator":"GREATER_THAN","Threshold":100,"ThresholdType":"PERCENTAGE"},
  "Subscribers":[{"SubscriptionType":"EMAIL","Address":"${EMAIL}"},{"SubscriptionType":"SNS","Address":"${TOPIC_ARN}"}]}
]
JSON
if $AWS budgets describe-budget --account-id "$ACCOUNT" --budget-name "$BUDGET_NAME" >/dev/null 2>&1; then
  $AWS budgets update-budget --account-id "$ACCOUNT" --new-budget file:///tmp/rr-budget.json
  ok "budget updated to \$${CAP}/mo"
else
  $AWS budgets create-budget --account-id "$ACCOUNT" \
    --budget file:///tmp/rr-budget.json \
    --notifications-with-subscribers file:///tmp/rr-notify.json
  ok "budget created at \$${CAP}/mo with 50/80/100% + forecast alerts"
fi

# Hard cutoff at 100% actual: attach the deny policy to the worker user.
if ! $AWS budgets describe-budget-actions-for-budget --account-id "$ACCOUNT" \
       --budget-name "$BUDGET_NAME" --query 'Actions[0].ActionId' --output text 2>/dev/null | grep -qv '^\(None\)\?$'; then
  $AWS budgets create-budget-action --account-id "$ACCOUNT" --budget-name "$BUDGET_NAME" \
    --notification-type ACTUAL \
    --action-type APPLY_IAM_POLICY \
    --action-threshold '{"ActionThresholdValue":100,"ActionThresholdType":"PERCENTAGE"}' \
    --definition "{\"IamActionDefinition\":{\"PolicyArn\":\"${DENY_ARN}\",\"Users\":[\"${USER_NAME}\"]}}" \
    --execution-role-arn "$ROLE_ARN" \
    --approval-model AUTOMATIC \
    --subscribers "[{\"SubscriptionType\":\"EMAIL\",\"Address\":\"${EMAIL}\"}]" >/dev/null
  ok "cutoff armed — at 100% the deny policy attaches to $USER_NAME"
else
  ok "cutoff already armed"
fi

rm -f /tmp/rr-bedrock-invoke.json /tmp/rr-bedrock-deny.json /tmp/rr-budgets-trust.json \
      /tmp/rr-budget.json /tmp/rr-notify.json

say "next: mint the key the Worker signs with"
cat <<EOF

   Run this, then paste each value into the matching wrangler secret:

     $AWS iam create-access-key --user-name $USER_NAME \\
       --query 'AccessKey.[AccessKeyId,SecretAccessKey]' --output text

     cd ~/reroute-vc-crm
     wrangler pages secret put AWS_ACCESS_KEY_ID
     wrangler pages secret put AWS_SECRET_ACCESS_KEY
     wrangler pages secret put AWS_REGION            # us-east-1
     wrangler pages secret put BEDROCK_MODEL_ID      # see check-bedrock-access.sh
     wrangler pages secret delete ANTHROPIC_API_KEY  # last, once intros work

   The key is long-lived. Rotate it with:
     $AWS iam list-access-keys --user-name $USER_NAME
     $AWS iam delete-access-key --user-name $USER_NAME --access-key-id <old>

   To clear a cutoff after raising the cap:
     $AWS iam detach-user-policy --user-name $USER_NAME --policy-arn $DENY_ARN

EOF
