#!/bin/zsh
# Double-click this file in Finder to start iPhone Trackpad.
# New PIN (un-pair every phone): run  ./start.command --new-pin  in Terminal.

cd "$(dirname "$0")"          # go to the folder this file is in (the project folder)
source .venv/bin/activate     # use the project's own Python and packages

# Install anything in requirements.txt that is missing (fast and silent when all is there)
python3 -m pip install --quiet --disable-pip-version-check -r requirements.txt

python3 server/start.py "$@"  # "$@" passes on options such as --new-pin
