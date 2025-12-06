#!/usr/bin/env python3
"""
Simple launcher script for terminal emulator.
Can be run directly: python run.py
"""

import sys
from pathlib import Path

# Add src to path
src_path = Path(__file__).parent / "src"
sys.path.insert(0, str(src_path.parent))

from src.main import main

if __name__ == '__main__':
    main()
