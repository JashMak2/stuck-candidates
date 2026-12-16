#!/bin/bash
# Double-click this file and pick the applicant CSV.
cd "$(dirname "$0")" || exit 1

if [ ! -f launch.py ]; then
    echo "IT DID NOT WORK: the rest of the tool is missing."
    echo "What to do: unzip the whole folder, then use run_mac.command inside it."
elif python3 -c 'import sys; sys.exit(sys.version_info < (3, 8))' >/dev/null 2>&1; then
    python3 launch.py "$@"
else
    echo "IT DID NOT WORK: Python is not installed on this computer, or is too old."
    echo "What to do: see \"For whoever sets it up\" in README.md, or ask whoever manages your computer."
fi

echo
read -n 1 -s -r -p "Press any key to close this window."
echo
