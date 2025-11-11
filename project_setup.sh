#!/bin/bash
# Exit immediately if a command exits with a non-zero status
set -e

# Path to your virtual environment
VENV_DIR=".venv"


# Create directories if they don't exist
mkdir -p application db_directory logs utils static templates assets _temp
mkdir -p static/js static/assets static/styles application/controller application/model application/jobs application/messages application/utils

# Create files if they don't exist
touch .gitignore README.md requirements.txt main.py LICENSE _temp/config.py


# Check if the virtual environment exists
if [ ! -d "$VENV_DIR" ]; then
    echo "Virtual environment not found. Creating one..."
    # Create the virtual environment
    python -m venv "$VENV_DIR"
    echo "Virtual environment created."

    # Activate the virtual environment
    source "$VENV_DIR/Scripts/activate"

    # Install the requirements
    if [ -f "requirements.txt" ]; then
        echo "Installing dependencies..."
        pip install -r requirements.txt
        echo "Dependencies installed."
    else
        echo "Error: 'requirements.txt' not found!"
        exit 1
    fi
else
    # Activate the virtual environment
    source "$VENV_DIR/Scripts/activate"
    echo "Virtual environment activated."
fi
