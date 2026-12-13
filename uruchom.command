#!/bin/zsh
cd "$(dirname "$0")" || exit 1

if [ -x "/Library/Developer/CommandLineTools/usr/bin/python3" ]; then
  /Library/Developer/CommandLineTools/usr/bin/python3 main.py
else
  python3 main.py
fi
