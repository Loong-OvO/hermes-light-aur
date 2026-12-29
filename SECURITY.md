# Security model

Only the protected release path should ever receive a dedicated AUR key. Only the conditional push step in the `aur-release` environment (main branch only) receives the AUR secret; native test jobs never receive it. Restrict write access: edits to workflow code on main are trusted. An AUR account key is not package-scoped. It checks the official feed and its SHA-512, not an independent upstream binary signature. Never add personal keys or a real gateway profile to tests.

The native containers receive only the recipe template and test scripts. They cannot push to GitHub. The report job checks both results against the official feed and the previous AUR revision before writing the status with the short-lived repository token. Candidate files are not instructions to run or publish. Do not run unreviewed pull requests with write permissions.

Report suspected tampering privately via the maintainer contact in the AUR recipe. Do not post tokens or private logs in issues.
