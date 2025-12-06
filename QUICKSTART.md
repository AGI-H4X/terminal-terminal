# Quick Start Guide

## Installation

1. Navigate to the terminal-emulator directory:
   ```bash
   cd terminal-emulator
   ```

2. (Optional) Create a virtual environment:
   ```bash
   python -m venv .venv
   source .venv/bin/activate  # On Windows: .venv\Scripts\activate
   ```

3. (Optional) Install development dependencies:
   ```bash
   pip install -r requirements.txt
   ```

## Running the Terminal

### Method 1: Direct Python Script (Recommended)
```bash
python run.py
```

### Method 2: Python Module
```bash
python -m src.main
```

### Method 3: Shell Script
```bash
./scripts/run_terminal.sh
```

## Features

- **Multiple Tabs**: Create new tabs with `Ctrl+Shift+T`
- **Close Tabs**: Close current tab with `Ctrl+Shift+W` or middle-click on tab
- **Navigate Tabs**: `Ctrl+Shift+N` (next) or `Ctrl+Shift+P` (previous)
- **Font Size**: `Ctrl+Plus` to increase, `Ctrl+Minus` to decrease
- **Copy/Paste**: `Ctrl+C` to copy selected text, `Ctrl+V` to paste

## Configuration

Configuration is stored in `~/.config/terminal-emulator/config.json`

Example configuration:
```json
{
  "font": {
    "family": "Courier",
    "size": 12
  },
  "colors": {
    "background": "#000000",
    "foreground": "#FFFFFF"
  },
  "terminal": {
    "rows": 24,
    "cols": 80,
    "scrollback_lines": 10000
  }
}
```

## Troubleshooting

### Import Errors
If you get import errors, make sure you're running from the terminal-emulator directory:
```bash
cd /path/to/terminal-emulator
python run.py
```

### PTY Not Available
This terminal emulator requires PTY support, which is available on Unix-like systems (Linux, macOS). It will not work on Windows without WSL or similar.

### Font Issues
If the terminal looks wrong, try changing the font in the configuration. Common monospace fonts:
- Courier
- DejaVu Sans Mono
- Liberation Mono
- Consolas (Windows/WSL)

## Development

Run tests:
```bash
pytest tests/
```

Format code:
```bash
black src/
```

Lint code:
```bash
ruff check src/
```
