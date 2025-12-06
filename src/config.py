"""
Configuration management for terminal emulator.
"""

import json
import os
from typing import Dict, Any
from pathlib import Path


class TerminalConfig:
    """Manages terminal emulator configuration."""
    
    DEFAULT_CONFIG = {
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
        },
        "shell": None  # Use system default
    }
    
    def __init__(self, config_path: str = None):
        """
        Initialize configuration.
        
        Args:
            config_path: Path to config file (default: ~/.config/terminal-emulator/config.json)
        """
        if config_path is None:
            config_dir = Path.home() / ".config" / "terminal-emulator"
            config_dir.mkdir(parents=True, exist_ok=True)
            config_path = config_dir / "config.json"
        
        self.config_path = Path(config_path)
        self.config = self._load_config()
    
    def _load_config(self) -> Dict[str, Any]:
        """Load configuration from file."""
        if self.config_path.exists():
            try:
                with open(self.config_path, 'r') as f:
                    user_config = json.load(f)
                    # Merge with defaults
                    config = self.DEFAULT_CONFIG.copy()
                    self._merge_dict(config, user_config)
                    return config
            except (json.JSONDecodeError, IOError):
                pass
        
        # Return defaults and save
        self._save_config(self.DEFAULT_CONFIG)
        return self.DEFAULT_CONFIG.copy()
    
    def _merge_dict(self, base: Dict, update: Dict):
        """Recursively merge update into base."""
        for key, value in update.items():
            if key in base and isinstance(base[key], dict) and isinstance(value, dict):
                self._merge_dict(base[key], value)
            else:
                base[key] = value
    
    def _save_config(self, config: Dict[str, Any]):
        """Save configuration to file."""
        try:
            self.config_path.parent.mkdir(parents=True, exist_ok=True)
            with open(self.config_path, 'w') as f:
                json.dump(config, f, indent=2)
        except IOError:
            pass
    
    def get(self, key: str, default: Any = None) -> Any:
        """Get configuration value."""
        keys = key.split('.')
        value = self.config
        for k in keys:
            if isinstance(value, dict) and k in value:
                value = value[k]
            else:
                return default
        return value
    
    def set(self, key: str, value: Any):
        """Set configuration value."""
        keys = key.split('.')
        config = self.config
        for k in keys[:-1]:
            if k not in config:
                config[k] = {}
            config = config[k]
        config[keys[-1]] = value
        self._save_config(self.config)
    
    def save(self):
        """Save current configuration."""
        self._save_config(self.config)
