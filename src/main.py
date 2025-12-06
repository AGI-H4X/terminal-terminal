#!/usr/bin/env python3
"""
Main entry point for terminal emulator.

Creates the main window with tab support and manages terminal instances.
"""

import tkinter as tk
from tkinter import ttk
import sys
from .terminal_widget import TerminalWidget
from .config import TerminalConfig


class TerminalApplication:
    """Main application class for terminal emulator."""
    
    def __init__(self):
        """Initialize the application."""
        self.root = tk.Tk()
        self.root.title("Terminal Emulator")
        
        # Load configuration
        self.config = TerminalConfig()
        
        # Setup UI
        self._setup_ui()
        
        # Bind global shortcuts
        self._bind_shortcuts()
        
        # Create first tab
        self._new_tab()
    
    def _setup_ui(self):
        """Setup the main UI."""
        # Create notebook for tabs
        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill=tk.BOTH, expand=True)
        
        # Bind tab events
        self.notebook.bind('<Button-2>', self._on_middle_click_tab)  # Middle click to close
        self.notebook.bind('<Button-3>', self._on_middle_click_tab)  # Right click to close (on some systems)
    
    def _bind_shortcuts(self):
        """Bind keyboard shortcuts."""
        self.root.bind('<Control-Shift-T>', lambda e: self._new_tab())
        self.root.bind('<Control-Shift-W>', lambda e: self._close_current_tab())
        self.root.bind('<Control-Shift-N>', lambda e: self._next_tab())
        self.root.bind('<Control-Shift-P>', lambda e: self._prev_tab())
        self.root.bind('<Control-plus>', lambda e: self._increase_font())
        self.root.bind('<Control-equal>', lambda e: self._increase_font())  # + without shift
        self.root.bind('<Control-minus>', lambda e: self._decrease_font())
        self.root.bind('<Control-0>', lambda e: self._reset_font())
    
    def _new_tab(self, event=None):
        """Create a new terminal tab."""
        # Get configuration
        rows = self.config.get('terminal.rows', 24)
        cols = self.config.get('terminal.cols', 80)
        font_family = self.config.get('font.family', 'Courier')
        font_size = self.config.get('font.size', 12)
        bg_color = self.config.get('colors.background', '#000000')
        fg_color = self.config.get('colors.foreground', '#FFFFFF')
        
        # Create frame for tab
        frame = ttk.Frame(self.notebook)
        
        # Create terminal widget
        terminal = TerminalWidget(
            frame,
            rows=rows,
            cols=cols,
            font_family=font_family,
            font_size=font_size,
            bg_color=bg_color,
            fg_color=fg_color
        )
        terminal.pack(fill=tk.BOTH, expand=True)
        
        # Add tab
        tab_index = self.notebook.index('end')
        self.notebook.add(frame, text=f"Terminal {tab_index + 1}")
        self.notebook.select(tab_index)
        
        return terminal
    
    def _close_current_tab(self, event=None):
        """Close the current tab."""
        if self.notebook.index('end') > 1:
            current = self.notebook.index(self.notebook.select())
            frame = self.notebook.nametowidget(self.notebook.select())
            # Cleanup terminal widget
            for widget in frame.winfo_children():
                if isinstance(widget, TerminalWidget):
                    widget.destroy()
            self.notebook.forget(current)
        else:
            # Last tab - quit application
            self.quit()
    
    def _next_tab(self, event=None):
        """Switch to next tab."""
        current = self.notebook.index(self.notebook.select())
        next_idx = (current + 1) % self.notebook.index('end')
        self.notebook.select(next_idx)
    
    def _prev_tab(self, event=None):
        """Switch to previous tab."""
        current = self.notebook.index(self.notebook.select())
        prev_idx = (current - 1) % self.notebook.index('end')
        self.notebook.select(prev_idx)
    
    def _on_middle_click_tab(self, event):
        """Handle middle click on tab to close it."""
        if event.num in (2, 3):  # Middle or right button
            try:
                tab_index = self.notebook.index(f"@{event.x},{event.y}")
                # notebook.index() returns empty string when clicking outside tabs, not None
                # Also check it's a valid integer index (not empty string or None)
                if isinstance(tab_index, int) and tab_index >= 0:
                    frame = self.notebook.nametowidget(self.notebook.tabs()[tab_index])
                    for widget in frame.winfo_children():
                        if isinstance(widget, TerminalWidget):
                            widget.destroy()
                    self.notebook.forget(tab_index)
            except (tk.TclError, IndexError, ValueError, TypeError):
                # Handle case where tab was already closed, invalid index, or click outside tabs
                pass
    
    def _increase_font(self, event=None):
        """Increase font size in current terminal."""
        terminal = self._get_current_terminal()
        if terminal:
            terminal.set_font_size(terminal.font_size + 1)
            self.config.set('font.size', terminal.font_size)
    
    def _decrease_font(self, event=None):
        """Decrease font size in current terminal."""
        terminal = self._get_current_terminal()
        if terminal:
            if terminal.font_size > 6:
                terminal.set_font_size(terminal.font_size - 1)
                self.config.set('font.size', terminal.font_size)
    
    def _reset_font(self, event=None):
        """Reset font size to default."""
        terminal = self._get_current_terminal()
        if terminal:
            default_size = self.config.DEFAULT_CONFIG['font']['size']
            terminal.set_font_size(default_size)
            self.config.set('font.size', default_size)
    
    def _get_current_terminal(self) -> TerminalWidget:
        """Get the terminal widget in the current tab."""
        try:
            frame = self.notebook.nametowidget(self.notebook.select())
            for widget in frame.winfo_children():
                if isinstance(widget, TerminalWidget):
                    return widget
        except tk.TclError:
            pass
        return None
    
    def quit(self):
        """Quit the application."""
        # Cleanup all terminals
        for tab_id in self.notebook.tabs():
            frame = self.notebook.nametowidget(tab_id)
            for widget in frame.winfo_children():
                if isinstance(widget, TerminalWidget):
                    widget.destroy()
        
        self.root.quit()
        self.root.destroy()
    
    def run(self):
        """Run the application."""
        # Handle window close
        self.root.protocol("WM_DELETE_WINDOW", self.quit)
        
        # Start main loop
        self.root.mainloop()


def main():
    """Main entry point."""
    app = TerminalApplication()
    app.run()


if __name__ == '__main__':
    main()
