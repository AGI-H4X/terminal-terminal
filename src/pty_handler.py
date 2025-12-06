"""
PTY (pseudo-terminal) handler for terminal emulator.

Manages the PTY process, handles I/O, and provides an interface
for the terminal widget to interact with the shell.
"""

import os
import pty
import select
import subprocess
import threading
import termios
import struct
import fcntl
from typing import Callable, Optional


class PTYHandler:
    """Handles PTY communication with shell processes."""
    
    def __init__(self, shell: Optional[str] = None, callback: Optional[Callable[[bytes], None]] = None):
        """
        Initialize PTY handler.
        
        Args:
            shell: Path to shell executable (default: $SHELL or /bin/bash)
            callback: Function to call when output is received
        """
        self.shell = shell or os.environ.get('SHELL', '/bin/bash')
        self.callback = callback
        self.master_fd = None
        self.slave_fd = None
        self.pid = None
        self.running = False
        self.read_thread = None
        
    def start(self, rows: int = 24, cols: int = 80):
        """Start the PTY process."""
        if self.running:
            return
            
        # Create PTY
        self.master_fd, self.slave_fd = pty.openpty()
        
        # Set terminal size
        self.set_size(rows, cols)
        
        # Fork process
        self.pid = os.fork()
        
        if self.pid == 0:  # Child process
            # Close master fd in child
            os.close(self.master_fd)
            
            # Make slave fd the controlling terminal
            os.setsid()
            os.dup2(self.slave_fd, 0)  # stdin
            os.dup2(self.slave_fd, 1)  # stdout
            os.dup2(self.slave_fd, 2)  # stderr
            
            if self.slave_fd > 2:
                os.close(self.slave_fd)
            
            # Set environment
            env = os.environ.copy()
            env['TERM'] = 'xterm-256color'
            env['COLORTERM'] = 'truecolor'
            
            # Execute shell
            os.execvpe(self.shell, [self.shell], env)
        else:  # Parent process
            # Close slave fd in parent
            os.close(self.slave_fd)
            self.slave_fd = None
            
            # Set non-blocking mode
            fcntl.fcntl(self.master_fd, fcntl.F_SETFL, os.O_NONBLOCK)
            
            self.running = True
            
            # Start read thread
            self.read_thread = threading.Thread(target=self._read_loop, daemon=True)
            self.read_thread.start()
    
    def set_size(self, rows: int, cols: int):
        """Set terminal size."""
        if self.master_fd is not None:
            # Pack terminal size
            size = struct.pack('HHHH', rows, cols, 0, 0)
            fcntl.ioctl(self.master_fd, termios.TIOCSWINSZ, size)
    
    def write(self, data: bytes):
        """Write data to PTY."""
        if self.master_fd is not None and self.running:
            try:
                os.write(self.master_fd, data)
            except OSError:
                pass
    
    def _read_loop(self):
        """Read loop for PTY output."""
        while self.running:
            try:
                # Use select to check if data is available
                if select.select([self.master_fd], [], [], 0.1)[0]:
                    data = os.read(self.master_fd, 4096)
                    if data and self.callback:
                        self.callback(data)
            except (OSError, ValueError):
                break
        
        self.running = False
    
    def stop(self):
        """Stop the PTY process."""
        if not self.running:
            return
            
        self.running = False
        
        if self.pid:
            try:
                # Send SIGHUP to process group
                os.killpg(os.getpgid(self.pid), 15)
                os.waitpid(self.pid, 0)
            except (OSError, ProcessLookupError):
                pass
        
        if self.master_fd is not None:
            try:
                os.close(self.master_fd)
            except OSError:
                pass
            
        self.master_fd = None
        
        if self.read_thread:
            self.read_thread.join(timeout=1.0)
    
    def is_running(self) -> bool:
        """Check if PTY is running."""
        return self.running
    
    def __del__(self):
        """Cleanup on deletion."""
        self.stop()
