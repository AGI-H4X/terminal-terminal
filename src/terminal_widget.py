"""
Terminal widget implementation using tkinter.

Provides the GUI component for displaying terminal output,
handling keyboard input, and managing scrolling.
"""

import tkinter as tk
from tkinter import ttk, font
from typing import List, Tuple, Optional, Dict
import re
from .ansi_parser import ANSIParser, ANSIColor, ANSIAttribute
from .pty_handler import PTYHandler


class TerminalWidget(ttk.Frame):
    """Terminal widget for displaying and interacting with shell."""
    
    def __init__(self, parent, rows: int = 24, cols: int = 80, 
                 font_family: str = "Courier", font_size: int = 12,
                 bg_color: str = "#000000", fg_color: str = "#FFFFFF"):
        """
        Initialize terminal widget.
        
        Args:
            parent: Parent widget
            rows: Number of terminal rows
            cols: Number of terminal columns
            font_family: Font family name
            font_size: Font size in points
            bg_color: Background color (hex)
            fg_color: Foreground color (hex)
        """
        super().__init__(parent)
        
        self.rows = rows
        self.cols = cols
        self.font_family = font_family
        self.font_size = font_size
        self.bg_color = bg_color
        self.fg_color = fg_color
        
        # Terminal state
        self.cursor_row = 0
        self.cursor_col = 0
        self.scroll_offset = 0
        self.max_scrollback = 10000
        
        # Terminal buffer: list of rows, each row is list of (char, fg, bg, attrs)
        self.buffer: List[List[Tuple[str, ANSIColor, ANSIColor, set]]] = []
        self.scrollback_buffer: List[List[Tuple[str, ANSIColor, ANSIColor, set]]] = []
        
        # Initialize buffer with empty rows
        for _ in range(rows):
            self.buffer.append([(' ', ANSIColor.WHITE, ANSIColor.BLACK, set()) for _ in range(cols)])
        
        # ANSI parser
        self.ansi_parser = ANSIParser()
        
        # PTY handler
        self.pty_handler: Optional[PTYHandler] = None
        
        # Current text attributes
        self.current_fg = ANSIColor.WHITE
        self.current_bg = ANSIColor.BLACK
        self.current_attrs = set()
        self.bright = False
        
        # Setup UI
        self._setup_ui()
        
        # Bind events
        self._bind_events()
        
        # Start PTY
        self._start_pty()
    
    def _setup_ui(self):
        """Setup the UI components."""
        # Create canvas for terminal display
        self.canvas = tk.Canvas(
            self,
            bg=self.bg_color,
            highlightthickness=0,
            borderwidth=0
        )
        
        # Create scrollbar
        self.scrollbar = ttk.Scrollbar(self, orient="vertical", command=self._on_scroll)
        self.canvas.configure(yscrollcommand=self.scrollbar.set)
        
        # Grid layout
        self.canvas.grid(row=0, column=0, sticky="nsew")
        self.scrollbar.grid(row=0, column=1, sticky="ns")
        
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, weight=1)
        
        # Create font
        self.term_font = font.Font(family=self.font_family, size=self.font_size)
        
        # Calculate character dimensions
        self.char_width = self.term_font.measure('M')
        self.char_height = self.term_font.metrics('linespace')
        
        # Update canvas size
        self._update_canvas_size()
        
        # Draw initial terminal
        self._redraw()
    
    def _update_canvas_size(self):
        """Update canvas size based on terminal dimensions."""
        width = self.cols * self.char_width
        height = self.rows * self.char_height
        self.canvas.configure(width=width, height=height, scrollregion=(0, 0, width, height))
    
    def _bind_events(self):
        """Bind keyboard and mouse events."""
        self.canvas.focus_set()
        
        # Keyboard events
        self.canvas.bind('<Key>', self._on_key)
        self.canvas.bind('<KeyPress>', self._on_key_press)
        self.canvas.bind('<Button-1>', lambda e: self.canvas.focus_set())
        
        # Mouse wheel for scrolling
        self.canvas.bind('<MouseWheel>', self._on_mousewheel)
        self.canvas.bind('<Button-4>', self._on_mousewheel)
        self.canvas.bind('<Button-5>', self._on_mousewheel)
        
        # Copy/paste
        self.canvas.bind('<Control-c>', self._on_copy)
        self.canvas.bind('<Control-v>', self._on_paste)
        self.canvas.bind('<Control-C>', self._on_copy)
        self.canvas.bind('<Control-V>', self._on_paste)
    
    def _start_pty(self):
        """Start the PTY handler."""
        self.pty_handler = PTYHandler(callback=self._on_pty_output)
        self.pty_handler.start(self.rows, self.cols)
    
    def _on_pty_output(self, data: bytes):
        """Handle output from PTY."""
        # Parse and process the data
        text = data.decode('utf-8', errors='replace')
        self._process_text(text)
        
        # Schedule redraw
        self.after_idle(self._redraw)
    
    def _process_text(self, text: str):
        """Process incoming text, handling ANSI codes."""
        i = 0
        while i < len(text):
            # Check for escape sequences
            if text[i] == '\x1b' and i + 1 < len(text) and text[i + 1] == '[':
                # Find the end of the escape sequence
                end = i + 2
                while end < len(text) and text[end] not in 'ABCDEFGHJKSTfmnsu':
                    end += 1
                if end < len(text):
                    end += 1
                    seq = text[i:end]
                    self._handle_escape_sequence(seq)
                    i = end
                    continue
            
            # Handle control characters
            if text[i] == '\r':
                self.cursor_col = 0
            elif text[i] == '\n':
                self._newline()
            elif text[i] == '\t':
                # Tab: move to next tab stop (every 8 columns)
                self.cursor_col = ((self.cursor_col // 8) + 1) * 8
                if self.cursor_col >= self.cols:
                    self.cursor_col = self.cols - 1
            elif text[i] == '\b':
                # Backspace
                if self.cursor_col > 0:
                    self.cursor_col -= 1
                    self._put_char(' ', self.cursor_row, self.cursor_col)
            elif ord(text[i]) >= 32:  # Printable character
                self._put_char(text[i], self.cursor_row, self.cursor_col)
                self.cursor_col += 1
                if self.cursor_col >= self.cols:
                    self.cursor_col = 0
                    self._newline()
            
            i += 1
    
    def _handle_escape_sequence(self, seq: str):
        """Handle ANSI escape sequence."""
        result = self.ansi_parser.parse_escape_sequence(seq)
        if not result:
            return
        
        if result.get('type') == 'sgr':
            # Update current attributes
            if result.get('reset'):
                self.current_fg = ANSIColor.WHITE
                self.current_bg = ANSIColor.BLACK
                self.current_attrs = set()
                self.bright = False
            else:
                if result.get('fg_color') is not None:
                    self.current_fg = result['fg_color']
                if result.get('bg_color') is not None:
                    self.current_bg = result['bg_color']
                # Use current_attributes from parser which reflects all changes (additions and removals)
                if 'current_attributes' in result:
                    self.current_attrs = result['current_attributes'].copy()
                elif result.get('attributes'):
                    # Fallback: if current_attributes not available, update with new attributes
                    self.current_attrs.update(result['attributes'])
                # Update bright flag if explicitly set (can be True or False)
                if 'bright' in result:
                    self.bright = result['bright']
        elif result.get('type') == 'cursor_position':
            self.cursor_row = min(result.get('row', 1) - 1, self.rows - 1)
            self.cursor_col = min(result.get('col', 1) - 1, self.cols - 1)
        elif result.get('type') == 'cursor_up':
            self.cursor_row = max(0, self.cursor_row - result.get('n', 1))
        elif result.get('type') == 'cursor_down':
            self.cursor_row = min(self.rows - 1, self.cursor_row + result.get('n', 1))
        elif result.get('type') == 'cursor_right':
            self.cursor_col = min(self.cols - 1, self.cursor_col + result.get('n', 1))
        elif result.get('type') == 'cursor_left':
            self.cursor_col = max(0, self.cursor_col - result.get('n', 1))
        elif result.get('type') == 'erase_line':
            mode = result.get('mode', 0)
            if mode == 0:  # Erase from cursor to end
                for col in range(self.cursor_col, self.cols):
                    self._put_char(' ', self.cursor_row, col)
            elif mode == 1:  # Erase from start to cursor
                for col in range(0, self.cursor_col + 1):
                    self._put_char(' ', self.cursor_row, col)
            elif mode == 2:  # Erase entire line
                for col in range(self.cols):
                    self._put_char(' ', self.cursor_row, col)
        elif result.get('type') == 'erase_screen':
            mode = result.get('mode', 0)
            if mode == 0:  # Erase from cursor to end
                for row in range(self.cursor_row, self.rows):
                    start_col = self.cursor_col if row == self.cursor_row else 0
                    for col in range(start_col, self.cols):
                        self._put_char(' ', row, col)
            elif mode == 1:  # Erase from start to cursor
                for row in range(0, self.cursor_row + 1):
                    end_col = self.cursor_col + 1 if row == self.cursor_row else self.cols
                    for col in range(0, end_col):
                        self._put_char(' ', row, col)
            elif mode == 2:  # Erase entire screen
                for row in range(self.rows):
                    for col in range(self.cols):
                        self._put_char(' ', row, col)
    
    def _put_char(self, char: str, row: int, col: int):
        """Put a character at the specified position."""
        if 0 <= row < self.rows and 0 <= col < self.cols:
            self.buffer[row][col] = (char, self.current_fg, self.current_bg, self.current_attrs.copy())
    
    def _newline(self):
        """Handle newline: move cursor down, scroll if needed."""
        self.cursor_row += 1
        if self.cursor_row >= self.rows:
            # Move scrollback
            self.scrollback_buffer.append(self.buffer[0].copy())
            if len(self.scrollback_buffer) > self.max_scrollback:
                self.scrollback_buffer.pop(0)
            
            # Scroll buffer up
            self.buffer.pop(0)
            self.buffer.append([(' ', ANSIColor.WHITE, ANSIColor.BLACK, set()) for _ in range(self.cols)])
            self.cursor_row = self.rows - 1
    
    def _on_key(self, event: tk.Event):
        """Handle key press."""
        if not self.pty_handler or not self.pty_handler.is_running():
            return
        
        char = event.char
        keysym = event.keysym
        
        # Handle special keys
        if keysym == 'Return':
            self.pty_handler.write(b'\r')
        elif keysym == 'BackSpace':
            self.pty_handler.write(b'\x7f')
        elif keysym == 'Tab':
            self.pty_handler.write(b'\t')
        elif keysym == 'Escape':
            self.pty_handler.write(b'\x1b')
        elif keysym == 'Up':
            self.pty_handler.write(b'\x1b[A')
        elif keysym == 'Down':
            self.pty_handler.write(b'\x1b[B')
        elif keysym == 'Right':
            self.pty_handler.write(b'\x1b[C')
        elif keysym == 'Left':
            self.pty_handler.write(b'\x1b[D')
        elif keysym == 'Home':
            self.pty_handler.write(b'\x1b[H')
        elif keysym == 'End':
            self.pty_handler.write(b'\x1b[F')
        elif keysym == 'Delete':
            self.pty_handler.write(b'\x1b[3~')
        elif keysym == 'Page_Up':
            self.pty_handler.write(b'\x1b[5~')
        elif keysym == 'Page_Down':
            self.pty_handler.write(b'\x1b[6~')
        elif keysym == 'F1':
            self.pty_handler.write(b'\x1bOP')
        elif keysym == 'F2':
            self.pty_handler.write(b'\x1bOQ')
        elif keysym == 'F3':
            self.pty_handler.write(b'\x1bOR')
        elif keysym == 'F4':
            self.pty_handler.write(b'\x1bOS')
        elif keysym == 'F5':
            self.pty_handler.write(b'\x1b[15~')
        elif keysym == 'F6':
            self.pty_handler.write(b'\x1b[17~')
        elif keysym == 'F7':
            self.pty_handler.write(b'\x1b[18~')
        elif keysym == 'F8':
            self.pty_handler.write(b'\x1b[19~')
        elif keysym == 'F9':
            self.pty_handler.write(b'\x1b[20~')
        elif keysym == 'F10':
            self.pty_handler.write(b'\x1b[21~')
        elif keysym == 'F11':
            self.pty_handler.write(b'\x1b[23~')
        elif keysym == 'F12':
            self.pty_handler.write(b'\x1b[24~')
        elif char and ord(char) >= 32:  # Printable character
            self.pty_handler.write(char.encode('utf-8'))
        
        # Redraw to show cursor
        self._redraw()
    
    def _on_key_press(self, event: tk.Event):
        """Handle key press (for modifiers)."""
        if not self.pty_handler or not self.pty_handler.is_running():
            return
        
        # Handle Ctrl+C, Ctrl+D, etc.
        if event.state & 0x4:  # Control key
            if event.keysym == 'c':
                self.pty_handler.write(b'\x03')
            elif event.keysym == 'd':
                self.pty_handler.write(b'\x04')
            elif event.keysym == 'z':
                self.pty_handler.write(b'\x1a')
    
    def _on_scroll(self, *args):
        """Handle scrollbar movement."""
        # For now, just update scroll offset
        # In a full implementation, this would show scrollback buffer
        pass
    
    def _on_mousewheel(self, event: tk.Event):
        """Handle mouse wheel scrolling."""
        if event.num == 4 or event.delta > 0:
            self.scroll_offset = max(0, self.scroll_offset - 1)
        elif event.num == 5 or event.delta < 0:
            self.scroll_offset += 1
        self._redraw()
    
    def _on_copy(self, event: tk.Event):
        """Handle copy operation."""
        try:
            selection = self.canvas.selection_get()
            self.clipboard_clear()
            self.clipboard_append(selection)
        except tk.TclError:
            pass
        return "break"
    
    def _on_paste(self, event: tk.Event):
        """Handle paste operation."""
        try:
            text = self.clipboard_get()
            if self.pty_handler:
                self.pty_handler.write(text.encode('utf-8'))
        except tk.TclError:
            pass
        return "break"
    
    def _redraw(self):
        """Redraw the terminal display."""
        self.canvas.delete("all")
        
        # Draw terminal content
        for row in range(self.rows):
            y = row * self.char_height
            
            # First pass: draw backgrounds
            current_bg = None
            bg_start = 0
            
            for col in range(self.cols + 1):
                if col < self.cols:
                    char, fg, bg, attrs = self.buffer[row][col]
                else:
                    bg = None  # Force flush at end
                
                if bg != current_bg:
                    if current_bg is not None:
                        # Draw background rectangle
                        x1 = bg_start * self.char_width
                        x2 = col * self.char_width
                        bg_hex = self._bg_color_to_hex(current_bg)
                        if bg_hex != self.bg_color:
                            self.canvas.create_rectangle(
                                x1, y,
                                x2, y + self.char_height,
                                fill=bg_hex,
                                outline="",
                                tags=[f"bg_{row}_{bg_start}"]
                            )
                    current_bg = bg
                    bg_start = col
            
            # Second pass: draw text
            line_text = ""
            current_fg = None
            current_bg = None
            current_attrs = None
            text_start = 0
            
            for col in range(self.cols + 1):
                if col < self.cols:
                    char, fg, bg, attrs = self.buffer[row][col]
                else:
                    fg = bg = None  # Force flush at end
                
                # Check if we need to change color/attributes
                if fg != current_fg or bg != current_bg or attrs != current_attrs:
                    # Draw previous segment if any
                    if line_text:
                        x = text_start * self.char_width
                        tag = f"text_{row}_{text_start}"
                        fg_hex = self._fg_color_to_hex(current_fg, current_attrs)
                        self.canvas.create_text(
                            x, y + self.char_height // 2,
                            text=line_text,
                            font=self._get_font(current_attrs),
                            fill=fg_hex,
                            anchor="w",
                            tags=[tag]
                        )
                        line_text = ""
                    
                    current_fg = fg
                    current_bg = bg
                    current_attrs = attrs
                    text_start = col
                
                if col < self.cols:
                    line_text += char
            
            # Draw remaining text
            if line_text:
                x = text_start * self.char_width
                tag = f"text_{row}_{text_start}"
                fg_hex = self._fg_color_to_hex(current_fg, current_attrs)
                self.canvas.create_text(
                    x, y + self.char_height // 2,
                    text=line_text,
                    font=self._get_font(current_attrs),
                    fill=fg_hex,
                    anchor="w",
                    tags=[tag]
                )
        
        # Draw cursor (block cursor)
        cursor_x = self.cursor_col * self.char_width
        cursor_y = self.cursor_row * self.char_height
        # Draw cursor as a rectangle with foreground color fill
        if 0 <= self.cursor_row < self.rows and 0 <= self.cursor_col < self.cols:
            char, fg, bg, attrs = self.buffer[self.cursor_row][self.cursor_col]
            cursor_fg = self._fg_color_to_hex(fg, attrs)
            cursor_bg = self._bg_color_to_hex(bg)
            # Invert colors for cursor
            self.canvas.create_rectangle(
                cursor_x, cursor_y,
                cursor_x + self.char_width, cursor_y + self.char_height,
                fill=cursor_fg,
                outline="",
                tags=["cursor"]
            )
            # Draw character on cursor in background color
            if char != ' ':
                self.canvas.create_text(
                    cursor_x + self.char_width // 2, cursor_y + self.char_height // 2,
                    text=char,
                    font=self._get_font(attrs),
                    fill=cursor_bg,
                    anchor="center",
                    tags=["cursor_text"]
                )
    
    def _fg_color_to_hex(self, fg: ANSIColor, attrs: set) -> str:
        """Convert ANSI foreground color to hex color string."""
        bright = ANSIAttribute.BOLD in attrs
        fg_rgb = self.ansi_parser.get_color_rgb(fg, bright)
        return f"#{fg_rgb[0]:02x}{fg_rgb[1]:02x}{fg_rgb[2]:02x}"
    
    def _bg_color_to_hex(self, bg: ANSIColor) -> str:
        """Convert ANSI background color to hex color string."""
        bg_rgb = self.ansi_parser.get_color_rgb(bg, False)
        return f"#{bg_rgb[0]:02x}{bg_rgb[1]:02x}{bg_rgb[2]:02x}"
    
    def _get_font(self, attrs: set):
        """Get font with appropriate attributes."""
        if ANSIAttribute.BOLD in attrs:
            return font.Font(family=self.font_family, size=self.font_size, weight="bold")
        elif ANSIAttribute.DIM in attrs:
            return font.Font(family=self.font_family, size=self.font_size - 2)
        else:
            return self.term_font
    
    def set_font_size(self, size: int):
        """Change font size."""
        self.font_size = size
        self.term_font.configure(size=size)
        self.char_width = self.term_font.measure('M')
        self.char_height = self.term_font.metrics('linespace')
        self._update_canvas_size()
        self._redraw()
    
    def resize_terminal(self, rows: int, cols: int):
        """Resize terminal."""
        # Adjust buffer
        if rows > self.rows:
            for _ in range(rows - self.rows):
                # Use new cols parameter, not self.cols
                self.buffer.append([(' ', ANSIColor.WHITE, ANSIColor.BLACK, set()) for _ in range(cols)])
        elif rows < self.rows:
            self.buffer = self.buffer[:rows]
        
        if cols != self.cols:
            for row in self.buffer:
                if cols > self.cols:
                    row.extend([(' ', ANSIColor.WHITE, ANSIColor.BLACK, set()) for _ in range(cols - self.cols)])
                elif cols < self.cols:
                    row[:] = row[:cols]
        
        self.rows = rows
        self.cols = cols
        
        if self.pty_handler:
            self.pty_handler.set_size(rows, cols)
        
        self._update_canvas_size()
        self._redraw()
    
    def destroy(self):
        """Cleanup on destroy."""
        if self.pty_handler:
            self.pty_handler.stop()
        super().destroy()
