#!/usr/bin/env bash

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

if [[ ! -f "$SCRIPT_DIR/config.env" ]]; then
    echo "ERROR: config.env not found at $SCRIPT_DIR/config.env"
    exit 1
fi

set -a
source "$SCRIPT_DIR/config.env"
set +a

export PYTHONPATH="$SCRIPT_DIR:${PYTHONPATH:-}"
export GH_TOKEN="$GITHUB_TOKEN"
export GH_HOST="github.com"

RUN_ID="$(date +%Y-%m-%d-%H%M%S)"
LOG_FILE="$LOGS_DIR/migration-$RUN_ID.log"

mkdir -p \
    "$INVENTORY_DIR" \
    "$MIGRATION_DIR" \
    "$REPORTS_DIR" \
    "$LOGS_DIR" \
    "$WORKING_CLONES_DIR"

run_step() {
    local step_name="$1"
    local script_name="$2"

    echo ""
    echo "============================================================"
    echo "START: $step_name"
    echo "Script: scripts/$script_name"
    echo "============================================================"

    python3 "scripts/$script_name" 2>&1 | tee -a "$LOG_FILE"

    echo "COMPLETE: $step_name"
}

run_phase() {
    echo ""
    echo "============================================================"
    echo "$1"
    echo "============================================================"
}

case "${1:-}" in
    validate)
        run_phase "PHASE 0 — PRE-MIGRATION"
        run_step "PHASE 0.1 — Validate configuration" "01_validate_config.py"
        ;;

    inventory)
        run_phase "PHASE 0 — PRE-MIGRATION"
        run_step "PHASE 0.2 — Inventory SVN repositories" "02_inventory_svn.py"
        ;;

    plan)
        run_phase "PHASE 0 — PRE-MIGRATION"
        run_step "PHASE 0.3 — Generate migration plan" "03_generate_migration_plan.py"
        ;;

    create-repos)
        run_phase "PHASE 2 — PROVISION GITHUB"
        run_step "PHASE 2.1 — Create GitHub repositories" "04_create_github_repositories.py"
        ;;

    convert-svn)
        run_phase "PHASE 1 — CONVERT SVN TO GIT"
        run_step "PHASE 1.1 — Convert SVN history to Git" "05_convert_svn_to_git.py"
        ;;

    cleanup-git)
        run_phase "PHASE 1 — CONVERT SVN TO GIT"
        run_step "PHASE 1.2 — Clean Git history and SVN metadata" "06_cleanup_git_history.py"
        ;;

    convert-tags)
        run_phase "PHASE 1 — CONVERT SVN TO GIT"
        run_step "PHASE 1.3 — Convert SVN tags to Git tags" "07_convert_svn_tags.py"
        ;;

    convert-branches)
        run_phase "PHASE 1 — CONVERT SVN TO GIT"
        run_step "PHASE 1.2 — Convert SVN branches to Git branches" "08_convert_svn_branches.py"
        ;;

    scan-secrets)
        run_phase "PHASE 1 — CONVERT SVN TO GIT"
        run_step "PHASE 1.4 — Scan for sensitive data" "08_scan_sensitive_data.py"
        ;;

    map-groups)
        run_phase "PHASE 1 — CONVERT SVN TO GIT"
        run_step "PHASE 1.5 — Map SVN groups to GitHub teams" "12_map_svn_groups_to_github_teams.py"
        ;;

    push-github)
        run_phase "PHASE 3 — MIGRATE GIT CONTENT"
        run_step "PHASE 3.1 — Push Git history, branches, and tags to GitHub" "09_push_git_to_github.py"
        ;;

    branch-protection)
        run_phase "PHASE 4 — GOVERNANCE AND AUTOMATION"
        run_step "PHASE 4.1 — Apply branch protection" "10_apply_branch_protection.py"
        ;;

    permissions)
        run_phase "PHASE 4 — GOVERNANCE AND AUTOMATION"
        run_step "PHASE 4.2 — Migrate permissions and deploy keys" "11_migrate_permissions_deploy_keys.py"
        ;;

    hooks)
        run_phase "PHASE 4 — GOVERNANCE AND AUTOMATION"
        run_step "PHASE 4.3 — Convert SVN hooks to GitHub Actions" "12_convert_svn_hooks_to_github_actions.py"
        ;;

    runners)
        run_phase "PHASE 4 — GOVERNANCE AND AUTOMATION"
        run_step "PHASE 4.4 — Setup and validate runners" "13_setup_validate_runners.py"
        ;;

    validate-migration)
        run_phase "PHASE 5 — VALIDATE AND CUTOVER"
        run_step "PHASE 5.1 — Validate migration results" "14_validate_migration.py"
        ;;

    report)
        run_phase "PHASE 5 — VALIDATE AND CUTOVER"
        run_step "PHASE 5.2 — Generate migration report" "15_generate_migration_report.py"
        ;;

    extract-authz)
        run_phase "PHASE 0 — PRE-MIGRATION"
        run_step "PHASE 0.2a — Extract SVN authz file" "02a_extract_svn_authz.py"
        ;;

    migrate-all)
        run_phase "SVN TO GITHUB MIGRATION"

        run_phase "PHASE 0 — PRE-MIGRATION"
        run_step "PHASE 0.1 — Validate configuration" "01_validate_config.py"
        run_step "PHASE 0.2 — Inventory SVN repositories" "02_inventory_svn.py"
        run_step "PHASE 0.2a — Extract SVN authz file" "02a_extract_svn_authz.py"
        run_step "PHASE 0.3 — Generate migration plan" "03_generate_migration_plan.py"

        run_phase "PHASE 1 — CONVERT SVN TO GIT"
        run_step "PHASE 1.1 — Convert SVN history to Git" "05_convert_svn_to_git.py"
        run_step "PHASE 1.2 — Convert SVN branches to Git branches" "08_convert_svn_branches.py"
        run_step "PHASE 1.2 — Clean Git history and SVN metadata" "06_cleanup_git_history.py"
        run_step "PHASE 1.3 — Convert SVN tags to Git tags" "07_convert_svn_tags.py"
        run_step "PHASE 1.4 — Scan for sensitive data" "08_scan_sensitive_data.py"

        run_phase "PHASE 2 — PROVISION GITHUB"
        run_step "PHASE 2.1 — Create GitHub repositories" "04_create_github_repositories.py"

        run_phase "PHASE 3 — MIGRATE GIT CONTENT"
        run_step "PHASE 3.1 — Push Git history, branches, and tags to GitHub" "09_push_git_to_github.py"

        run_phase "PHASE 1 — MAP SVN GROUPS"
        run_step "PHASE 1.5 — Map SVN groups to GitHub teams" "12_map_svn_groups_to_github_teams.py"

        run_phase "PHASE 4 — GOVERNANCE AND AUTOMATION"
        run_step "PHASE 4.1 — Apply branch protection" "10_apply_branch_protection.py"
        run_step "PHASE 4.2 — Migrate permissions and deploy keys" "11_migrate_permissions_deploy_keys.py"
        run_step "PHASE 4.3 — Convert SVN hooks to GitHub Actions" "12_convert_svn_hooks_to_github_actions.py"
        run_step "PHASE 4.4 — Setup and validate runners" "13_setup_validate_runners.py"

        run_phase "PHASE 5 — VALIDATE AND CUTOVER"
        run_step "PHASE 5.1 — Validate migration results" "14_validate_migration.py"
        run_step "PHASE 5.2 — Generate migration report" "15_generate_migration_report.py"
        ;;

    *)
        echo "Usage:"
        echo "  ./run.sh validate"
        echo "  ./run.sh inventory"
        echo "  ./run.sh plan"
        echo "  ./run.sh create-repos"
        echo "  ./run.sh extract-authz"
        echo "  ./run.sh convert-svn"
        echo "  ./run.sh cleanup-git"
        echo "  ./run.sh convert-tags"
        echo "  ./run.sh convert-branches"
        echo "  ./run.sh scan-secrets"
        echo "  ./run.sh map-groups"
        echo "  ./run.sh push-github"
        echo "  ./run.sh branch-protection"
        echo "  ./run.sh permissions"
        echo "  ./run.sh hooks"
        echo "  ./run.sh runners"
        echo "  ./run.sh validate-migration"
        echo "  ./run.sh report"
        echo "  ./run.sh migrate-all"
        exit 1
        ;;
esac

echo ""
echo "============================================================"
echo "Migration run finished"
echo "Run ID: $RUN_ID"
echo "Log file: $LOG_FILE"
echo "============================================================"


