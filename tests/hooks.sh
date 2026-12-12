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
printf '#!/usr/bin/env python3\nx=unknown\n' > script
chmod +x script
git add example.pyi example.ipynb script
expect_failure() {
    if hk run pre-commit --step "$1" --stash none -- "$2" > .git/result 2>&1; then
        echo "Missed $1 failure in $2"
        exit 1
    fi
    grep -qF -- "$3" .git/result || { cat .git/result; exit 1; }
}

for file in example.pyi example.ipynb script; do
    expect_failure ruff "$file" "--> $file:"
    expect_failure format "$file" "--> $file:"
done

printf '#!/usr/bin/env python3\n[\n' > script
echo '[' > .yamllint
echo '[' > example.geojson
echo "[" > Pipfile.dev
echo "[" > SETTINGS.YAML
git add script .yamllint example.geojson Pipfile.dev SETTINGS.YAML
expect_failure ast script 'failed parsing'
expect_failure yaml .yamllint 'in ".yamllint"'
expect_failure json example.geojson 'Failed to json decode'
expect_failure yaml SETTINGS.YAML SETTINGS.YAML
expect_failure toml Pipfile.dev Pipfile.dev

printf '{}\0' > broken.JSON
printf '\0BEGIN %s KEY\n' PRIVATE > binary.dat
git add broken.JSON binary.dat
expect_failure keys binary.dat 'Private key found: binary.dat'
expect_failure json broken.JSON 'Failed to json decode'

# Pipfile.lock is JSON even though other Pipfile variants contain TOML.
echo '{}' > Pipfile.lock
git add Pipfile.lock
hk run pre-commit --stash none -- Pipfile.lock
