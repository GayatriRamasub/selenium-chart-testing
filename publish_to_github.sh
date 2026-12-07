#!/usr/bin/env bash
set -euo pipefail

if [[ $# -ne 1 ]]; then
    printf 'Usage: bash publish_to_github.sh https://github.com/OWNER/REPOSITORY.git\n' >&2
    exit 2
fi

remote_url=$1
if [[ ! "$remote_url" =~ ^(https://github\.com/|git@github\.com:)[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+/?$ ]]; then
    printf 'Provide a GitHub HTTPS or SSH clone URL.\n' >&2
    exit 2
fi

cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
project_root=$(pwd -P)

if repo_root=$(git rev-parse --show-toplevel 2>/dev/null); then
    if [[ "$repo_root" != "$project_root" ]]; then
        printf 'This project is inside another Git repository. Move it out before publishing.\n' >&2
        exit 1
    fi
else
    git init
    git symbolic-ref HEAD refs/heads/main
fi

if [[ "$(git symbolic-ref --short -q HEAD || true)" != main ]]; then
    printf 'Switch this project to its main branch before publishing.\n' >&2
    exit 1
fi

if existing_origin=$(git config --get remote.origin.url); then
    if [[ "$existing_origin" != "$remote_url" || -n "$(git config --get-all remote.origin.pushurl || true)" ]]; then
        printf 'Existing origin or its push URL differs from the script configuration. Check git remote -v.\n' >&2
        exit 1
    fi
else
    git remote add origin "$remote_url"
fi

project_files=(
    .gitignore README.md requirements.txt config.yml
    environment_config.py project_config.py publish_to_github.sh
    common_methods/__init__.py common_methods/wpc_common_methods.py demo/demo.html
    locators/__init__.py locators/locators.py locators/page_config.py locators/pages.py
    tests/__init__.py tests/conftest.py tests/test_definitions.py tests/test_dropdown.py
    tests/wpc_ui/wpc_private_market_benchmarks_chart_change.feature
)

git add -- "${project_files[@]}"
if ! git diff --cached --quiet -- "${project_files[@]}"; then
    git commit --only -m "Add O1ACommonmethods browser automation" -- "${project_files[@]}"
fi
git push -u origin main
