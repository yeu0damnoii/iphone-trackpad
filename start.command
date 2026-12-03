#!/bin/zsh
# Double-click this file in Finder to start iPhone Trackpad on a Mac.
# First run: it creates the .venv folder and installs the packages (needs internet).
# New PIN (un-pair every phone): run  ./start.command --new-pin  in Terminal.

cd "$(dirname "$0")"          # go to the folder this file is in (the project folder)

if [ ! -x .venv/bin/python3 ]; then
    echo "First run: creating the Python environment..."
    python3 -m venv .venv
fi
source .venv/bin/activate     # use the project's own Python and packages

# Install anything in requirements.txt that is missing (fast and silent when all is there)
python3 -m pip install --quiet --disable-pip-version-check -r requirements.txt

python3 server/start.py "$@"  # "$@" passes on options such as --new-pin
