# Troubleshooting

| Issue | Cause | Fix |
|---|---|---|
| `git svn` not found | git-svn is not installed | Install Subversion and git-svn |
| SVN authentication failed | Invalid SVN credentials | Check SVN username/password or access |
| GitHub 401 | Invalid GitHub token | Rotate token and update environment |
| GitHub 404 | Repository or organization not found | Verify GitHub org and repository name |
| No tags created | SVN tags were not converted | Run `./run.sh convert-tags` |
| Secret detected | Sensitive data found in history | Remove or rewrite history before push |