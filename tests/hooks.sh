#!/bin/bash
# Run with mise exec -- bash tests/hooks.sh after setup.
set -eu
sandbox=$(mktemp -d)
trap 'rm -rf "$sandbox"' EXIT
cp hk.pkl pyproject.toml "$sandbox"
export UV_PROJECT_ENVIRONMENT="$PWD/.venv"
unset $(git rev-parse --local-env-vars)
cd "$sandbox"
git init -q
git config user.name Test
git config user.email test@example.org
git config core.hooksPath /dev/null
git add hk.pkl pyproject.toml
git commit --no-gpg-sign -qm initial

# A staged marker must fail even after it is removed from the working copy.
printf 'BEGIN %s KEY\n' PRIVATE > sample.txt
git add sample.txt
echo clean > sample.txt
if hk run pre-commit > .git/result 2>&1; then
    echo "Missed staged key marker"
    exit 1
fi
grep -qF 'Private key found: sample.txt' .git/result
grep -qx clean sample.txt
git show :sample.txt | grep -q PRIVATE

echo 'x=unknown' > example.pyi
echo '{"cells":[{"cell_type":"code","source":["x=unknown"],"metadata":{},"outputs":[],"execution_count":null}],"metadata":{},"nbformat":4,"nbformat_minor":4}' > example.ipynb
git add example.pyi example.ipynb
for file in example.pyi example.ipynb; do
    for step in ruff format; do
        if hk run pre-commit --step "$step" --stash none -- "$file" > .git/result 2>&1; then
            echo "Missed $step failure in $file"
            exit 1
        fi
        grep -qF -- "--> $file:" .git/result
    done
done
