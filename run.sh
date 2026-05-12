#!/bin/bash
# Install Flask if needed, then launch the app
pip3 install flask -q --break-system-packages 2>/dev/null
python3 "$(dirname "$0")/data_tags_creator.py"
