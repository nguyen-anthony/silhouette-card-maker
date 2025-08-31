"""
Refactored Altered plugin using the base framework

This demonstrates how much simpler the plugin code becomes with the abstraction.
"""

import os
import sys
import re
from typing import List

# Add the parent directory to the Python path for imports
current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(current_dir)
if parent_dir not in sys.path:
    sys.path.insert(0, parent_dir)

from plugins.base import BaseDeckParser, BaseCardFetcher, BasePlugin, CardData, ImageInfo, create_simple_parser


class AlteredCardFetcher(BaseCardFetcher):
    """Fetcher for Altered card images"""
    
    def get_card_images(self, card_data: CardData) -> List[ImageInfo]:
        # Get card info from API
        response = self.http_client.request(f'https://api.altered.gg/cards/{card_data.identifier}')
        card_info = response.json()
        
        image_url = card_info.get('imagePath')
        if not image_url:
            raise ValueError(f"No image found for card {card_data.identifier}")
            
        # Clean up the identifier for filename
        clean_id = re.sub(r'[^\w]', '', card_data.identifier)
        filename = f"{clean_id}.png"
        
        return [ImageInfo(url=image_url, filename=filename)]


def create_altered_parser() -> BaseDeckParser:
    """Create parser for Altered deck formats"""
    
    # Define parsing patterns for each format
    ajordat_pattern = re.compile(r'^(\d{1})\s+(.+)$')  # '{Quantity} {QR}'
    
    def is_ajordat_line(line: str) -> bool:
        return bool(ajordat_pattern.match(line))
    
    def extract_ajordat_data(line: str) -> CardData:
        match = ajordat_pattern.match(line)
        if not match:
            raise ValueError(f"Invalid ajordat line: {line}")
            
        quantity = int(match.group(1).strip())
        qr_code = match.group(2).strip()
        
        return CardData(identifier=qr_code, quantity=quantity)
    
    format_patterns = {
        'ajordat': (is_ajordat_line, extract_ajordat_data)
    }
    
    return create_simple_parser(format_patterns)


# Create the plugin instance
altered_plugin = BasePlugin(
    parser=create_altered_parser(),
    fetcher=AlteredCardFetcher()
)

# Create CLI command
cli = altered_plugin.create_cli()

if __name__ == '__main__':
    cli()
