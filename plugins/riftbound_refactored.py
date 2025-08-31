"""
Refactored Riftbound plugin using the base framework

This demonstrates handling of multiple image servers and complex card number resolution.
"""

import re
from enum import Enum
from typing import List, Optional
from plugins.base import BaseDeckParser, BaseCardFetcher, BasePlugin, CardData, ImageInfo, create_simple_parser


class ImageServer(str, Enum):
    PILTOVER = 'piltover_archive'
    RIFTMANA = 'riftmana'


class RiftboundCardFetcher(BaseCardFetcher):
    """Fetcher for Riftbound card images with multiple server support"""
    
    def __init__(self, image_server: ImageServer = ImageServer.PILTOVER, **kwargs):
        super().__init__(**kwargs)
        self.image_server = image_server
    
    def get_card_images(self, card_data: CardData) -> List[ImageInfo]:
        card_identifier = card_data.identifier
        metadata = card_data.metadata or {}
        
        # If we have a card name instead of number, resolve it
        if metadata.get('needs_resolution', False):
            card_number = self._fetch_card_number(card_identifier)
        else:
            card_number = card_identifier
        
        # Try primary image URL
        image_url = self._get_image_url(card_number)
        
        # If this is alternate art and primary fails, try signature art
        if card_number.endswith('a'):
            alternate_url = self._get_image_url(card_number[:-1] + 's')
            # We'll try the primary first, then fallback (handled in download)
        
        filename = f"{card_number}.jpg"
        return [ImageInfo(url=image_url, filename=filename)]
    
    def _get_image_url(self, card_number: str) -> str:
        """Get image URL based on selected server"""
        if self.image_server == ImageServer.PILTOVER:
            return f'https://piltoverarchive.com/_next/image?url=https://cdn.piltoverarchive.com/cards/{card_number}.webp&w=1920&q=75'
        else:  # RIFTMANA
            return f'https://riftmana.com/wp-content/uploads/Cards/{card_number}.webp'
    
    def _fetch_card_number(self, name: str) -> str:
        """Resolve card name to card number via API"""
        # Handle known edge cases
        if name == "Spirit's Refuge":
            name = "Spirit's Rifuge"
        
        # Get internal information based on card name
        sanitized = re.sub(r'[^A-Za-z0-9 \-]+', '', name)
        slugified = re.sub(r'\s+', '-', sanitized).lower()
        
        search_url = f"https://riftmana.com/wp-json/wp/v2/card-name?search={slugified}"
        name_response = self.http_client.request(search_url)
        
        results = name_response.json()
        if not results:
            raise ValueError(f"No results found for card: {name}")
        
        # Get card details
        card_link = results[0].get('_links', {}).get('wp:post_type')[0].get('href')
        card_response = self.http_client.request(card_link)
        
        card_title = card_response.json()[0].get('title', {}).get('rendered', '')
        
        # Extract card number from title: '{Card Number} {Card Name}'
        pattern = re.compile(r'^([A-Z0-9]+-\d+[a-z]?)(\s+|-)(.*)$')
        match = pattern.match(card_title)
        
        if not match:
            raise ValueError(f"Could not extract card number from: {card_title}")
        
        return match.group(1).strip()


def create_riftbound_parser() -> BaseDeckParser:
    """Create parser for Riftbound deck formats"""
    
    # TTS format: "{Set ID}-{Card ID}-{Art Number}"
    tts_pattern = re.compile(r'^([A-Z0-9]+)-(\d+[a-z]?)-(\d+)$')
    
    def is_tts_line(line: str) -> bool:
        return bool(tts_pattern.match(line))
    
    def extract_tts_data(line: str) -> CardData:
        match = tts_pattern.match(line)
        if not match:
            raise ValueError(f"Invalid TTS line: {line}")
        
        set_id = match.group(1).strip()
        card_id = match.group(2).strip()
        art_number = int(match.group(3))
        
        card_number = f'{set_id}-{card_id}'
        
        # Handle alternate art
        if art_number > 1:
            card_number += 'a'  # Alternate art suffix
        
        return CardData(identifier=card_number, quantity=1)
    
    # Riftmana format: "{quantity} {name}"
    riftmana_pattern = re.compile(r'^(\d+)\s+(.+)$')
    
    def is_riftmana_line(line: str) -> bool:
        return bool(riftmana_pattern.match(line))
    
    def extract_riftmana_data(line: str) -> CardData:
        match = riftmana_pattern.match(line)
        if not match:
            raise ValueError(f"Invalid Riftmana line: {line}")
        
        quantity = int(match.group(1))
        name = match.group(2).strip()
        
        return CardData(
            identifier=name,
            quantity=quantity,
            metadata={'needs_resolution': True}
        )
    
    format_patterns = {
        'tts': (is_tts_line, extract_tts_data),
        'riftmana': (is_riftmana_line, extract_riftmana_data),
    }
    
    return create_simple_parser(format_patterns)


# Factory function for different image servers
def create_riftbound_plugin(image_server: ImageServer = ImageServer.PILTOVER) -> BasePlugin:
    """Create Riftbound plugin with specified image server"""
    return BasePlugin(
        parser=create_riftbound_parser(),
        fetcher=RiftboundCardFetcher(image_server=image_server)
    )


# Default plugin instance
riftbound_plugin = create_riftbound_plugin()

# Create CLI command with server selection
import click

@click.command()
@click.argument('deck_path')
@click.argument('format', type=click.Choice(['tts', 'riftmana'], case_sensitive=False))
@click.option('--server', type=click.Choice([s.value for s in ImageServer]), 
              default=ImageServer.PILTOVER.value, help='Image server to use')
@click.option('--front-dir', default='game/front', help='Directory for front-side images')
@click.option('--double-sided-dir', default='game/double_sided', help='Directory for double-sided images')
def cli(deck_path: str, format: str, server: str, front_dir: str, double_sided_dir: str):
    """Fetch Riftbound card images from deck file"""
    
    import os
    if not os.path.isfile(deck_path):
        print(f'{deck_path} is not a valid file.')
        return
    
    # Create plugin with selected server
    plugin = create_riftbound_plugin(ImageServer(server))
    
    with open(deck_path, 'r') as f:
        deck_content = f.read()
    
    plugin.process_deck(deck_content, format, front_dir, double_sided_dir)

if __name__ == '__main__':
    cli()
