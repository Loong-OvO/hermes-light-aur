# Security model

Only the protected release path should ever receive a dedicated AUR key. This verification workflow has **no AUR credentials**. It checks the official feed and its SHA-512, not an independent upstream binary signature. Never add personal keys or a real gateway profile to tests.

The native containers receive only the recipe template and test scripts. They cannot push to GitHub. The report job checks both results against the official feed and the previous AUR revision before writing the status with the short-lived repository token. Candidate files are not instructions to run or publish. Do not run unreviewed pull requests with write permissions.

Report suspected tampering privately via the maintainer contact in the AUR recipe. Do not post tokens or private logs in issues.
