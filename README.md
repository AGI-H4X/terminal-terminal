# Terminal Emulator

A modern terminal emulator similar to xterm and terminator, built with Python and tkinter.

## Features

- Full PTY (pseudo-terminal) support for shell interaction
- ANSI escape code parsing (colors, formatting, cursor control)
- Multiple tabs support (like terminator)
- Scrolling with scrollbar
- Copy/paste functionality
- Configurable appearance (colors, fonts, size)
- Keyboard shortcuts
- Terminal history

## Requirements

- Python 3.8+
- tkinter (usually included with Python)
- pty module (Unix/Linux only, built-in)

## Installation

```bash
cd terminal-emulator
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Usage

### Quick Start

The easiest way to run the terminal emulator:

```bash
cd terminal-emulator
python run.py
```

Or using the module:

```bash
python -m src.main
```

Or using the shell script:
```bash
chmod +x scripts/run_terminal.sh
./scripts/run_terminal.sh
```

### First Run

On first run, the terminal will create a configuration file at:
`~/.config/terminal-emulator/config.json`

You can edit this file to customize:
- Font family and size
- Color scheme
- Terminal dimensions
- Scrollback buffer size

## Keyboard Shortcuts

- `Ctrl+Shift+T`: New tab
- `Ctrl+Shift+W`: Close current tab
- `Ctrl+Shift+N`: Next tab
- `Ctrl+Shift+P`: Previous tab
- `Ctrl+C`: Copy (when text is selected)
- `Ctrl+V`: Paste
- `Ctrl+Plus`: Increase font size
- `Ctrl+Minus`: Decrease font size

## Configuration

Edit `config/terminal_config.json` to customize:
- Font family and size
- Color scheme
- Terminal size (columns/rows)
- Scrollback buffer size

## Project Structure

```
terminal-emulator/
├── src/
│   ├── main.py              # Entry point
│   ├── terminal_widget.py   # Terminal widget implementation
│   ├── pty_handler.py       # PTY process management
│   ├── ansi_parser.py       # ANSI escape code parser
│   └── config.py            # Configuration management
├── tests/
│   └── test_terminal.py     # Unit tests
├── scripts/
│   └── run_terminal.sh      # Launch script
├── config/
│   └── terminal_config.json # Configuration file
└── README.md
```

## Development

Run tests:
```bash
pytest tests/
```

Lint code:
```bash
ruff check src/
```

Format code:
```bash
black src/
```
