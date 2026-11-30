# Runners

GitHub Actions runners are not migrated from SVN. SVN hooks and CI jobs must
be redesigned as GitHub Actions workflows.

For self-hosted runners:

1. Create a GitHub Actions runner registration token.
2. Install the runner on the target EC2 instance.
3. Register the runner with the required label.
4. Start the runner as a service.
5. Rerun runner validation.