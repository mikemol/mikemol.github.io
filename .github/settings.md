# Wanted repository settings

These are account settings on a public service, so the repository owner applies
them; no session does. This file says what they should be. Run from the
repository root.

## `main` is protected

No deletion, no force push, and changes arrive by pull request with the `deploy`
check green. No approving review is required: there is one maintainer.

    gh api --method POST repos/mikemol/mikemol.github.io/rulesets --input .github/rulesets/main.json

## The default workflow token only reads

`deploy.yml` asks for the write access it needs by name.

    gh api --method PUT repos/mikemol/mikemol.github.io/actions/permissions/workflow -f default_workflow_permissions=read -F can_approve_pull_request_reviews=false

## Secrets are refused at push

    gh api --method PATCH repos/mikemol/mikemol.github.io -f "security_and_analysis[secret_scanning][status]=enabled" -f "security_and_analysis[secret_scanning_push_protection][status]=enabled"

## Check afterwards

    gh api repos/mikemol/mikemol.github.io/rulesets
    gh api repos/mikemol/mikemol.github.io/actions/permissions/workflow
    gh api repos/mikemol/mikemol.github.io --jq .security_and_analysis
