# Author Mapping

SVN stores usernames only. Git commits require a name and email.

Create `inputs/author-mapping.csv`:

```csv
svn_username,git_name,git_email
jsmith,John Smith,john.smith@example.com
```

The toolkit passes this file to `git svn clone` using `--authors-file`.