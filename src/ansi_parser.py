"""
ANSI escape code parser for terminal emulator.

Handles parsing of ANSI escape sequences for colors, formatting,
cursor control, and other terminal features.
"""

import re
from typing import Dict, List, Tuple, Optional
from enum import IntEnum


class ANSIColor(IntEnum):
    """ANSI color codes."""
    BLACK = 0
    RED = 1
    GREEN = 2
    YELLOW = 3
    BLUE = 4
    MAGENTA = 5
    CYAN = 6
    WHITE = 7
    DEFAULT = 9


class ANSIAttribute(IntEnum):
    """ANSI text attributes."""
    RESET = 0
    BOLD = 1
    DIM = 2
    ITALIC = 3
    UNDERLINE = 4
    BLINK = 5
    REVERSE = 7
    HIDDEN = 8


class ANSIParser:
    """Parser for ANSI escape sequences."""
    
    # ANSI escape sequence patterns
    ESCAPE_PATTERN = re.compile(r'\x1b\[([0-9;]*)([a-zA-Z])')
    CURSOR_POSITION = re.compile(r'\x1b\[(\d+);(\d+)H')
    CURSOR_UP = re.compile(r'\x1b\[(\d+)A')
    CURSOR_DOWN = re.compile(r'\x1b\[(\d+)B')
    CURSOR_RIGHT = re.compile(r'\x1b\[(\d+)C')
    CURSOR_LEFT = re.compile(r'\x1b\[(\d+)D')
    ERASE_LINE = re.compile(r'\x1b\[(\d+)K')
    ERASE_SCREEN = re.compile(r'\x1b\[(\d+)J')
    
    def __init__(self):
        self.fg_color = ANSIColor.WHITE
        self.bg_color = ANSIColor.BLACK
        self.attributes = set()
        self.bright = False
        
    def parse_escape_sequence(self, code: str) -> Optional[Dict]:
        """
        Parse an ANSI escape sequence.
        
        Returns a dict with action information, or None if not recognized.
        """
        match = self.ESCAPE_PATTERN.match(code)
        if not match:
            return None
            
        params = match.group(1)
        command = match.group(2)
        
        if not params:
            params_list = [0]
        else:
            params_list = [int(p) if p else 0 for p in params.split(';')]
        
        result = {'command': command, 'params': params_list}
        
        if command == 'm':  # SGR (Select Graphic Rendition)
            return self._parse_sgr(params_list)
        elif command == 'H' or command == 'f':  # Cursor position
            if len(params_list) >= 2:
                return {'type': 'cursor_position', 'row': params_list[0], 'col': params_list[1]}
        elif command == 'A':  # Cursor up
            return {'type': 'cursor_up', 'n': params_list[0] if params_list else 1}
        elif command == 'B':  # Cursor down
            return {'type': 'cursor_down', 'n': params_list[0] if params_list else 1}
        elif command == 'C':  # Cursor forward
            return {'type': 'cursor_right', 'n': params_list[0] if params_list else 1}
        elif command == 'D':  # Cursor back
            return {'type': 'cursor_left', 'n': params_list[0] if params_list else 1}
        elif command == 'K':  # Erase in line
            return {'type': 'erase_line', 'mode': params_list[0] if params_list else 0}
        elif command == 'J':  # Erase in display
            return {'type': 'erase_screen', 'mode': params_list[0] if params_list else 0}
        elif command == 's':  # Save cursor position
            return {'type': 'save_cursor'}
        elif command == 'u':  # Restore cursor position
            return {'type': 'restore_cursor'}
            
        return result
    
    def _parse_sgr(self, params: List[int]) -> Dict:
        """Parse SGR (Select Graphic Rendition) parameters."""
        changes = {
            'fg_color': None,
            'bg_color': None,
            'attributes': set(),
            'reset': False
        }
        
        i = 0
        while i < len(params):
            param = params[i]
            
            if param == 0:  # Reset all
                changes['reset'] = True
                self.fg_color = ANSIColor.WHITE
                self.bg_color = ANSIColor.BLACK
                self.attributes = set()
                self.bright = False
            elif param == 1:  # Bold
                changes['attributes'].add(ANSIAttribute.BOLD)
                self.attributes.add(ANSIAttribute.BOLD)
            elif param == 2:  # Dim
                changes['attributes'].add(ANSIAttribute.DIM)
                self.attributes.add(ANSIAttribute.DIM)
            elif param == 3:  # Italic
                changes['attributes'].add(ANSIAttribute.ITALIC)
                self.attributes.add(ANSIAttribute.ITALIC)
            elif param == 4:  # Underline
                changes['attributes'].add(ANSIAttribute.UNDERLINE)
                self.attributes.add(ANSIAttribute.UNDERLINE)
            elif param == 5:  # Blink
                changes['attributes'].add(ANSIAttribute.BLINK)
                self.attributes.add(ANSIAttribute.BLINK)
            elif param == 7:  # Reverse
                changes['attributes'].add(ANSIAttribute.REVERSE)
                self.attributes.add(ANSIAttribute.REVERSE)
            elif param == 8:  # Hidden
                changes['attributes'].add(ANSIAttribute.HIDDEN)
                self.attributes.add(ANSIAttribute.HIDDEN)
            elif param == 22:  # Normal intensity
                changes['attributes'].discard(ANSIAttribute.BOLD)
                changes['attributes'].discard(ANSIAttribute.DIM)
                self.attributes.discard(ANSIAttribute.BOLD)
                self.attributes.discard(ANSIAttribute.DIM)
            elif param == 24:  # Not underlined
                changes['attributes'].discard(ANSIAttribute.UNDERLINE)
                self.attributes.discard(ANSIAttribute.UNDERLINE)
            elif param == 27:  # Not reversed
                changes['attributes'].discard(ANSIAttribute.REVERSE)
                self.attributes.discard(ANSIAttribute.REVERSE)
            elif 30 <= param <= 37:  # Foreground color
                color = ANSIColor(param - 30)
                changes['fg_color'] = color
                changes['bright'] = False  # Normal colors reset bright flag
                self.fg_color = color
                self.bright = False
            elif param == 39:  # Default foreground
                changes['fg_color'] = ANSIColor.DEFAULT
                changes['bright'] = False  # Default color resets bright flag
                self.fg_color = ANSIColor.WHITE
                self.bright = False
            elif 40 <= param <= 47:  # Background color
                color = ANSIColor(param - 40)
                changes['bg_color'] = color
                changes['bright'] = False  # Normal colors reset bright flag
                self.bg_color = color
                self.bright = False
            elif param == 49:  # Default background
                changes['bg_color'] = ANSIColor.DEFAULT
                changes['bright'] = False  # Default color resets bright flag
                self.bg_color = ANSIColor.BLACK
                self.bright = False
            elif 90 <= param <= 97:  # Bright foreground
                color = ANSIColor(param - 90)
                changes['fg_color'] = color
                changes['bright'] = True
                self.fg_color = color
                self.bright = True
            elif 100 <= param <= 107:  # Bright background
                color = ANSIColor(param - 100)
                changes['bg_color'] = color
                changes['bright'] = True
                self.bg_color = color
                self.bright = True
            elif param == 38:  # 256-color or RGB foreground
                if i + 1 < len(params):
                    if params[i + 1] == 5:  # 256-color
                        if i + 2 < len(params):
                            changes['fg_color'] = params[i + 2]
                            i += 2
                    elif params[i + 1] == 2:  # RGB
                        if i + 4 < len(params):
                            changes['fg_color'] = (params[i + 2], params[i + 3], params[i + 4])
                            i += 4
            elif param == 48:  # 256-color or RGB background
                if i + 1 < len(params):
                    if params[i + 1] == 5:  # 256-color
                        if i + 2 < len(params):
                            changes['bg_color'] = params[i + 2]
                            i += 2
                    elif params[i + 1] == 2:  # RGB
                        if i + 4 < len(params):
                            changes['bg_color'] = (params[i + 2], params[i + 3], params[i + 4])
                            i += 4
            
            i += 1
        
        changes['type'] = 'sgr'
        changes['current_fg'] = self.fg_color
        changes['current_bg'] = self.bg_color
        changes['current_attributes'] = self.attributes.copy()
        return changes
    
    def get_color_rgb(self, color: ANSIColor, bright: bool = False) -> Tuple[int, int, int]:
        """Convert ANSI color to RGB tuple."""
        colors = {
            ANSIColor.BLACK: (0, 0, 0),
            ANSIColor.RED: (205, 0, 0) if not bright else (255, 0, 0),
            ANSIColor.GREEN: (0, 205, 0) if not bright else (0, 255, 0),
            ANSIColor.YELLOW: (205, 205, 0) if not bright else (255, 255, 0),
            ANSIColor.BLUE: (0, 0, 238) if not bright else (92, 92, 255),
            ANSIColor.MAGENTA: (205, 0, 205) if not bright else (255, 0, 255),
            ANSIColor.CYAN: (0, 205, 205) if not bright else (0, 255, 255),
            ANSIColor.WHITE: (229, 229, 229) if not bright else (255, 255, 255),
        }
        return colors.get(color, (255, 255, 255))
