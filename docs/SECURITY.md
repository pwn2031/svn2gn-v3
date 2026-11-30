# Security

- Never commit `config.env`, tokens, private keys, or secret values.
- Store GitHub tokens in an ignored `secrets.env` or terminal environment.
- Scan both current files and Git history before pushing to GitHub.
- Removing a file in a new commit does not remove it from historical commits.
- Use Git history rewriting only with explicit approval and a backup.