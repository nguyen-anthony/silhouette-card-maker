"""
Refactored Gundam plugin using the base framework

This demonstrates a simple card number-based fetching system.
"""

import re
from typing import List
from plugins.base import BaseDeckParser, BaseCardFetcher, BasePlugin, CardData, ImageInfo, create_simple_parser


class GundamCardFetcher(BaseCardFetcher):
    """Fetcher for Gundam GCG card images"""
    
    def get_card_images(self, card_data: CardData) -> List[ImageInfo]:
        card_number = card_data.identifier
        image_url = f'https://www.gundam-gcg.com/en/images/cards/card/{card_number}.webp'
        filename = f"{card_number}.png"  # Save as PNG regardless of source format
        
        return [ImageInfo(url=image_url, filename=filename)]


def create_gundam_parser() -> BaseDeckParser:
    """Create parser for Gundam deck formats"""
    
    # Deckplanet format: "{Quantity} {Name} [{Card Number}]"
    deckplanet_pattern = re.compile(r'^(\d+)\s+(.+)\s+\[(.+)\]$')
    
    def is_deckplanet_line(line: str) -> bool:
        return bool(deckplanet_pattern.match(line))
    
    def extract_deckplanet_data(line: str) -> CardData:
        match = deckplanet_pattern.match(line)
        if not match:
            raise ValueError(f"Invalid deckplanet line: {line}")
        
        quantity = int(match.group(1).strip())
        name = match.group(2).strip()
        card_number = match.group(3).strip()
        
        return CardData(
            identifier=card_number,
            quantity=quantity,
            metadata={'name': name}
        )
    
    # Limitless format: "{Quantity} {Name} {Card Number}"
    limitless_pattern = re.compile(r'^(\d+)\s+(.+)\s+([A-Z0-9]+-\d+)$')
    
    def is_limitless_line(line: str) -> bool:
        return bool(limitless_pattern.match(line))
    
    def extract_limitless_data(line: str) -> CardData:
        match = limitless_pattern.match(line)
        if not match:
            raise ValueError(f"Invalid limitless line: {line}")
        
        quantity = int(match.group(1))
        name = match.group(2).strip()
        card_number = match.group(3).strip()
        
        return CardData(
            identifier=card_number,
            quantity=quantity,
            metadata={'name': name}
        )
    
    format_patterns = {
        'deckplanet': (is_deckplanet_line, extract_deckplanet_data),
        'limitless': (is_limitless_line, extract_limitless_data),
    }
    
    return create_simple_parser(format_patterns)


# Create the plugin instance
gundam_plugin = BasePlugin(
    parser=create_gundam_parser(),
    fetcher=GundamCardFetcher()
)

# Create CLI command
cli = gundam_plugin.create_cli()

if __name__ == '__main__':
    cli()
