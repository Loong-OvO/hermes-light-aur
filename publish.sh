#!/usr/bin/env bash
set -euo pipefail
[[ $GITHUB_REPOSITORY == Loong-OvO/hermes-light-aur && $GITHUB_REF == refs/heads/main ]]
[[ $GITHUB_EVENT_NAME == schedule || $GITHUB_EVENT_NAME == workflow_dispatch ]]
# Pin the AUR Ed25519 host key published at https://aur.archlinux.org/.
key=$AUR_SSH_KEY
unset AUR_SSH_KEY
cd "$RUNNER_TEMP/candidate/aur"
ssh-keyscan -T 10 -t ed25519 aur.archlinux.org > ../known_hosts
[[ $(wc -l < ../known_hosts) == 1 ]]
[[ $(ssh-keygen -lf ../known_hosts | awk '{print $2}') == SHA256:RFzBCUItH9LZS0cKB5UE6ceAYhBD5C8GeOBip8Z11+4 ]]
eval "$(ssh-agent -s)"
trap 'ssh-agent -k >/dev/null' EXIT
ssh-add -t 120 - <<<"$key"
unset key
export GIT_SSH_COMMAND="ssh -F /dev/null -o BatchMode=yes -o StrictHostKeyChecking=yes -o UserKnownHostsFile=$RUNNER_TEMP/candidate/known_hosts -o HostKeyAlgorithms=ssh-ed25519"
remote=ssh://aur@aur.archlinux.org/hermes-light-canary-bin.git
[[ $(git ls-remote "$remote" refs/heads/master | cut -f1) == "$(git rev-parse HEAD^)" ]]
git push "$remote" HEAD:refs/heads/master
head=$(git rev-parse HEAD)
[[ $(git ls-remote "$remote" refs/heads/master | cut -f1) == "$head" ]]
echo "published=$head" >> "$GITHUB_OUTPUT"
