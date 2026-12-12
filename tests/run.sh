#!/bin/sh --
set -eu

test_dir=$(CDPATH= cd -P -- "$(dirname -- "$0")" && pwd -P)

case $(uname -s) in
    Darwin) python=${PYTHON:-/usr/bin/python3} ;;
    *) python=${PYTHON:-python3} ;;
esac
export PYTHONDONTWRITEBYTECODE=1
exec "$python" -B "$test_dir/test_review.py"
