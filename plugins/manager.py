"""
Plugin Discovery and Management System

This module provides automatic discovery and management of card game plugins,
allowing users to easily find and use available plugins without manual imports.
"""

import os
import sys
import importlib
import inspect
from typing import Dict, List, Optional, Type
import click

# Add the parent directory to the Python path to allow imports
current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(current_dir)
if parent_dir not in sys.path:
    sys.path.insert(0, parent_dir)

# Now we can import the base module
from plugins.base import BasePlugin


class PluginManager:
    """Manages discovery and execution of card game plugins"""
    
    def __init__(self, plugins_directory: str = "plugins"):
        self.plugins_directory = plugins_directory
        self._discovered_plugins: Optional[Dict[str, BasePlugin]] = None
    
    def discover_plugins(self) -> Dict[str, BasePlugin]:
        """Discover all available plugins in the plugins directory"""
        if self._discovered_plugins is not None:
            return self._discovered_plugins
        
        plugins = {}
        plugins_path = os.path.abspath(self.plugins_directory)
        
        # Look for refactored plugins
        for filename in os.listdir(plugins_path):
            if filename.endswith('_refactored.py'):
                plugin_name = filename[:-len('_refactored.py')]
                
                try:
                    # Import the plugin module
                    module_name = f"{self.plugins_directory}.{filename[:-3]}"
                    module = importlib.import_module(module_name)
                    
                    # Look for plugin instance or create one
                    plugin = self._extract_plugin_from_module(module, plugin_name)
                    if plugin:
                        plugins[plugin_name] = plugin
                        print(f"Discovered plugin: {plugin_name}")
                    
                except Exception as e:
                    print(f"Failed to load plugin {plugin_name}: {e}")
        
        self._discovered_plugins = plugins
        return plugins
    
    def _extract_plugin_from_module(self, module, plugin_name: str) -> Optional[BasePlugin]:
        """Extract BasePlugin instance from a module"""
        
        # Look for common plugin instance names
        instance_names = [
            f"{plugin_name}_plugin",
            "plugin",
            "cli"  # Some plugins might export the CLI directly
        ]
        
        for name in instance_names:
            if hasattr(module, name):
                obj = getattr(module, name)
                if isinstance(obj, BasePlugin):
                    return obj
                # If it's a click command, try to find the plugin
                elif hasattr(obj, 'callback'):
                    # This might be a CLI command, see if we can find the plugin
                    continue
        
        # Look for any BasePlugin instance in the module
        for name in dir(module):
            obj = getattr(module, name)
            if isinstance(obj, BasePlugin):
                return obj
        
        # If we can't find a plugin instance, try to create one from available components
        return self._try_create_plugin_from_module(module)
    
    def _try_create_plugin_from_module(self, module) -> Optional[BasePlugin]:
        """Try to create a plugin instance from module components"""
        
        # Look for factory functions
        factory_names = ['create_plugin', 'get_plugin', 'make_plugin']
        for name in factory_names:
            if hasattr(module, name):
                try:
                    factory = getattr(module, name)
                    return factory()
                except Exception:
                    continue
        
        return None
    
    def list_plugins(self) -> List[str]:
        """List all available plugin names"""
        plugins = self.discover_plugins()
        return sorted(plugins.keys())
    
    def get_plugin(self, plugin_name: str) -> Optional[BasePlugin]:
        """Get a specific plugin by name"""
        plugins = self.discover_plugins()
        return plugins.get(plugin_name)
    
    def get_supported_formats(self, plugin_name: str) -> List[str]:
        """Get supported formats for a specific plugin"""
        plugin = self.get_plugin(plugin_name)
        if plugin:
            return plugin.parser.supported_formats()
        return []


# Global plugin manager instance
plugin_manager = PluginManager()


@click.group()
def cli():
    """Silhouette Card Maker - Universal card game plugin system"""
    pass


@cli.command('list')
def list_plugins():
    """List all available plugins"""
    plugins = plugin_manager.list_plugins()
    
    if not plugins:
        click.echo("No plugins found.")
        return
    
    click.echo("Available plugins:")
    for plugin_name in plugins:
        formats = plugin_manager.get_supported_formats(plugin_name)
        click.echo(f"  {plugin_name}: {', '.join(formats)}")


@cli.command('info')
@click.argument('plugin_name')
def plugin_info(plugin_name: str):
    """Show detailed information about a plugin"""
    plugin = plugin_manager.get_plugin(plugin_name)
    
    if not plugin:
        click.echo(f"Plugin '{plugin_name}' not found.")
        return
    
    formats = plugin.parser.supported_formats()
    
    click.echo(f"Plugin: {plugin_name}")
    click.echo(f"Supported formats: {', '.join(formats)}")
    click.echo(f"Parser type: {type(plugin.parser).__name__}")
    click.echo(f"Fetcher type: {type(plugin.fetcher).__name__}")


@cli.command('fetch')
@click.argument('plugin_name')
@click.argument('deck_path')
@click.argument('format_name')
@click.option('--front-dir', default='game/front', help='Directory for front-side images')
@click.option('--double-sided-dir', default='game/double_sided', help='Directory for double-sided images')
def fetch_cards(plugin_name: str, deck_path: str, format_name: str, front_dir: str, double_sided_dir: str):
    """Fetch cards using a specific plugin"""
    
    plugin = plugin_manager.get_plugin(plugin_name)
    if not plugin:
        click.echo(f"Plugin '{plugin_name}' not found.")
        click.echo("Available plugins:")
        for name in plugin_manager.list_plugins():
            click.echo(f"  {name}")
        return
    
    if format_name not in plugin.parser.supported_formats():
        click.echo(f"Format '{format_name}' not supported by plugin '{plugin_name}'.")
        click.echo(f"Supported formats: {', '.join(plugin.parser.supported_formats())}")
        return
    
    if not os.path.isfile(deck_path):
        click.echo(f"File '{deck_path}' not found.")
        return
    
    try:
        with open(deck_path, 'r') as f:
            deck_content = f.read()
        
        click.echo(f"Processing deck with {plugin_name} plugin...")
        saved_files = plugin.process_deck(deck_content, format_name, front_dir, double_sided_dir)
        
        click.echo(f"Successfully processed {len(saved_files)} images.")
        
    except Exception as e:
        click.echo(f"Error processing deck: {e}")


@cli.command('formats')
@click.argument('plugin_name')
def list_formats(plugin_name: str):
    """List supported formats for a plugin"""
    plugin = plugin_manager.get_plugin(plugin_name)
    
    if not plugin:
        click.echo(f"Plugin '{plugin_name}' not found.")
        return
    
    formats = plugin.parser.supported_formats()
    click.echo(f"Supported formats for {plugin_name}:")
    for fmt in formats:
        click.echo(f"  {fmt}")


if __name__ == '__main__':
    cli()
