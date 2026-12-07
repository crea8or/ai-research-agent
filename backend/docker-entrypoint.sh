#!/bin/sh
set -eu

python -m alembic upgrade head

test_mode=${TEST_MODE:-all}
run_coverage=${RUN_COVERAGE:-true}

case "$test_mode" in
    all)
        set --
        ;;
    unit)
        set -- -m unit
        ;;
    integration)
        set -- -m integration
        ;;
    none)
        :
        ;;
    *)
        echo "Invalid TEST_MODE '$test_mode'. Use all, unit, integration, or none." >&2
        exit 2
        ;;
esac

case "$run_coverage" in
    true|false)
        ;;
    *)
        echo "Invalid RUN_COVERAGE '$run_coverage'. Use true or false." >&2
        exit 2
        ;;
esac

if [ "$test_mode" = none ]; then
    echo "Skipping backend tests."
else
    echo "Running $test_mode backend tests (coverage: $run_coverage)."
    if [ "$run_coverage" = true ]; then
        python -m pytest "$@" --cov=app --cov-report=term-missing
    else
        python -m pytest "$@"
    fi
fi

exec uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
