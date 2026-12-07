# SVN to GitHub Migration Toolkit

A configuration-driven automation toolkit for migrating SVN repositories,
including full revision history, branches, tags, authors, and automation,
to GitHub.

## What it migrates

- SVN repository inventory
- SVN revision history to Git commit history
- SVN trunk to GitHub default branch
- SVN branches to Git branches
- SVN tags to annotated Git tags
- SVN authors to Git authors
- GitHub repositories
- Branch protection rulesets
- Deploy keys
- SVN hooks to GitHub Actions workflows
- GitHub Actions runner configuration

## Requirements

- Python 3.10+
- Git
- git-svn
- Subversion CLI (`svn`)
- GitHub CLI (`gh`)
- GitHub classic personal access token

## GitHub PAT

Use a classic GitHub PAT for this POC:

```text
repo
workflow
admin:org
```

## Quick start

```bash
git clone [https://github.com/](https://github.com/)<your-org>/svn-to-github-migration-toolkit.git
cd svn-to-github-migration-toolkit

python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
# if pip missing -install it
cp config.env.example config.env
cp inputs/author-mapping.csv.example inputs/author-mapping.csv
```

Edit:

```text
config.env
inputs/svn-repositories.csv
inputs/author-mapping.csv
```

Validate:

```bash
./run.sh validate
```
> If migration repo name is changed, then change in config. 
Run a dry-run migration:
> if tools git-svn and gh is missing : install it too
```bash
./run.sh migrate-all
```

For a real migration:

```bash
export DRY_RUN=false
export AUTO_APPROVE=true
./run.sh migrate-all
```

## One-click migration

```bash
./run.sh migrate-all
```

## Migration flow

```text
SVN server
   ↓
svnsync local SVN mirror
   ↓
git svn clone
   ↓
Git repository with SVN history
   ↓
cleanup, tag conversion, secret scan
   ↓
GitHub repository
   ↓
branch protection, Actions, runners
   ↓
validation and cutover
```

## Security

Never commit:

- `config.env`
- SVN credentials
- GitHub tokens
- Deploy key private keys
- Secret values
- Cloned repositories
- Migration reports containing sensitive values
