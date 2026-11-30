# Setup

1. Install Python 3.10+, Git, Subversion, git-svn, and GitHub CLI.
2. Create and activate a Python virtual environment.
3. Install dependencies with `pip install -r requirements.txt`.
4. Copy `config.env.example` to `config.env`.
5. Add SVN source or local `svnsync` mirror URL.
6. Add GitHub organization and classic PAT.
7. Create `inputs/svn-repositories.csv`.
8. Create `inputs/author-mapping.csv`.
9. Run `./run.sh validate`.
10. Run `./run.sh migrate-all`.