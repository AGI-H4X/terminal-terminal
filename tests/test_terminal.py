"""
Unit tests for terminal emulator.
"""

import pytest
from src.ansi_parser import ANSIParser, ANSIColor, ANSIAttribute


class TestANSIParser:
    """Tests for ANSI parser."""
    
    def test_parse_sgr_reset(self):
        """Test SGR reset sequence."""
        parser = ANSIParser()
        result = parser.parse_escape_sequence('\x1b[0m')
        assert result is not None
        assert result.get('reset') is True
    
    def test_parse_sgr_colors(self):
        """Test SGR color sequences."""
        parser = ANSIParser()
        
        # Test foreground red
        result = parser.parse_escape_sequence('\x1b[31m')
        assert result is not None
        assert result.get('fg_color') == ANSIColor.RED
        
        # Test background blue
        result = parser.parse_escape_sequence('\x1b[44m')
        assert result is not None
        assert result.get('bg_color') == ANSIColor.BLUE
    
    def test_parse_sgr_bold(self):
        """Test SGR bold attribute."""
        parser = ANSIParser()
        result = parser.parse_escape_sequence('\x1b[1m')
        assert result is not None
        assert ANSIAttribute.BOLD in result.get('attributes', set())
    
    def test_parse_cursor_position(self):
        """Test cursor position sequence."""
        parser = ANSIParser()
        result = parser.parse_escape_sequence('\x1b[10;20H')
        assert result is not None
        assert result.get('type') == 'cursor_position'
        assert result.get('row') == 10
        assert result.get('col') == 20
    
    def test_parse_cursor_movement(self):
        """Test cursor movement sequences."""
        parser = ANSIParser()
        
        # Cursor up
        result = parser.parse_escape_sequence('\x1b[5A')
        assert result is not None
        assert result.get('type') == 'cursor_up'
        assert result.get('n') == 5
        
        # Cursor down
        result = parser.parse_escape_sequence('\x1b[3B')
        assert result is not None
        assert result.get('type') == 'cursor_down'
        assert result.get('n') == 3
    
    def test_get_color_rgb(self):
        """Test color to RGB conversion."""
        parser = ANSIParser()
        
        # Test basic colors
        rgb = parser.get_color_rgb(ANSIColor.RED, False)
        assert len(rgb) == 3
        assert all(0 <= c <= 255 for c in rgb)
        
        # Test bright colors
        rgb_bright = parser.get_color_rgb(ANSIColor.RED, True)
        assert rgb_bright != rgb  # Bright should be different


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
