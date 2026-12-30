# Wanted repository settings

This file declares the settings this repository should have. A session applies
the GitHub settings that publishing needs itself, with `gh`, rather than asking
the owner to (owner's rulings, 2026-12-30), and declares each one here. All
were applied that day. Run from the repository root.

## `main` is protected

No deletion, no force push, and changes arrive by pull request with the `build`
check green, as reported by GitHub Actions (app 15368) and by nothing else. No
approving review is required: there is one maintainer.

What this does not stop: the check is defined by the workflow in the pull
request itself, so a change that weakens the workflow is judged by the weakened
one.

To change an applied ruleset:
`gh api --method PUT repos/mikemol/mikemol.github.io/rulesets/30856349 --input .github/rulesets/main.json`

    gh api --method POST repos/mikemol/mikemol.github.io/rulesets --input .github/rulesets/main.json

## The default workflow token only reads

`deploy.yml` asks for the write access it needs by name.

    gh api --method PUT repos/mikemol/mikemol.github.io/actions/permissions/workflow -f default_workflow_permissions=read -F can_approve_pull_request_reviews=false

## Secrets are refused at push

    gh api --method PATCH repos/mikemol/mikemol.github.io -f "security_and_analysis[secret_scanning][status]=enabled" -f "security_and_analysis[secret_scanning_push_protection][status]=enabled"

## A green pull request merges itself

The ruleset's required check still guards it, so nothing merges red. Arm it on
each pull request: `gh pr merge <n> --auto --rebase --match-head-commit <sha>`.

    gh api --method PATCH repos/mikemol/mikemol.github.io -F allow_auto_merge=true

## Check afterwards

    gh api repos/mikemol/mikemol.github.io/rulesets
    gh api repos/mikemol/mikemol.github.io/actions/permissions/workflow
    gh api repos/mikemol/mikemol.github.io --jq .security_and_analysis
    gh api repos/mikemol/mikemol.github.io --jq .allow_auto_merge
