# Wanted repository settings

This file declares the settings this repository should have. A session may apply
what is declared here with `gh` (owner's ruling, 2026-12-30), and nothing that
is not declared. All three were applied that day. Run from the repository root.

## `main` is protected

No deletion, no force push, and changes arrive by pull request with the `build`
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
