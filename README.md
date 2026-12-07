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

## Troubleshooting

### `Missing required commands: git-svn`

**Symptom**

`./run.sh validate` fails with:

```text
RuntimeError: Missing required commands: git-svn
```

even though `git svn --version` works.

**Cause**

On Ubuntu/Debian, the `git-svn` package installs the executable in Git's
private directory, `/usr/lib/git-core/`, which is not on the default `PATH`.
`git svn` works because Git looks in that directory itself. The validator
looks for a standalone `git-svn` executable on `PATH`, so it does not find it.

**Fix**

```bash
sudo apt update
sudo apt install -y git-svn
ls -l /usr/lib/git-core/git-svn
sudo ln -s /usr/lib/git-core/git-svn /usr/local/bin/git-svn
```

**Verify**

```bash
command -v git-svn      # expected: /usr/local/bin/git-svn
git svn --version       # expected: git-svn version X.Y.Z (svn A.B.C)
./run.sh validate
```

If `command -v` still prints nothing, run `hash -r` to clear Bash's command
cache, then check `echo $PATH` for `/usr/local/bin`.

### `SVN repositories file not found: .../svn2ghMigration/...`

**Cause**

`WORKSPACE_DIR` (or a variable derived from it) still points to an old path.
It can come from `config.env` or from a stale exported shell variable.

**Fix**

```bash
grep -rn "svn2ghMigration" . --exclude-dir=.venv --exclude-dir=.git
unset WORKSPACE_DIR SVN_REPOSITORIES_FILE AUTHOR_MAPPING_FILE
source ./config.env
echo "$WORKSPACE_DIR"   # must be the real clone path
```

### `Missing required commands: gh`

Install the GitHub CLI from the official apt repository
(see <https://cli.github.com>), then check `gh --version`.
Authenticate by exporting `GITHUB_TOKEN` and `GH_TOKEN`; no `gh auth login`
is needed.

### `svn: E000111: Can't connect to host 'localhost': Connection refused`

**Cause**

`svnserve` is not running. This happens when the demo-server script aborts
after stopping the old server. Check with `ss -ltnp | grep 3690`.

**Fix**

Re-run the demo server script with `FORCE=1`, or start the server manually:

```bash
svnserve -d --listen-port 3690 -r ~/svn-demo
```
