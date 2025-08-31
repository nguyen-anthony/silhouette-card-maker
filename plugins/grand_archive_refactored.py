"""
Refactored Grand Archive plugin using the base framework

This shows a simpler plugin with just card name-based fetching.
"""

import re
from typing import List
from plugins.base import BaseDeckParser, BaseCardFetcher, BasePlugin, CardData, ImageInfo, create_simple_parser


class GrandArchiveCardFetcher(BaseCardFetcher):
    """Fetcher for Grand Archive card images"""
    
    def get_card_images(self, card_data: CardData) -> List[ImageInfo]:
        card_name = card_data.identifier
        
        # Sanitize and slugify card name for API
        sanitized = re.sub(r'[^A-Za-z0-9 \-]+', '', card_name)
        slugified = re.sub(r'\s+', '-', sanitized).lower()
        
        # Query for card info
        card_url = f'https://api.gatcg.com/cards/{slugified}'
        response = self.http_client.request(card_url)
        
        card_data_json = response.json()
        editions = card_data_json.get('editions', [])
        
        if not editions:
            raise ValueError(f"No editions found for card: {card_name}")
        
        card_art_suffix = editions[0].get('image')
        if not card_art_suffix:
            raise ValueError(f"No image found for card: {card_name}")
        
        image_url = f'https://api.gatcg.com/{card_art_suffix}'
        filename = f"{sanitized}.png"
        
        return [ImageInfo(url=image_url, filename=filename)]


def create_grand_archive_parser() -> BaseDeckParser:
    """Create parser for Grand Archive deck formats"""
    
    # Omnideck format: "{quantity} {card name}"
    omnideck_pattern = re.compile(r'^(\d+)\s+(.+)$')
    
    def is_omnideck_line(line: str) -> bool:
        return bool(omnideck_pattern.match(line))
    
    def extract_omnideck_data(line: str) -> CardData:
        match = omnideck_pattern.match(line)
        if not match:
            raise ValueError(f"Invalid omnideck line: {line}")
        
        quantity = int(match.group(1).strip())
        card_name = match.group(2).strip()
        
        return CardData(identifier=card_name, quantity=quantity)
    
    format_patterns = {
        'omnideck': (is_omnideck_line, extract_omnideck_data)
    }
    
    return create_simple_parser(format_patterns)


# Create the plugin instance
grand_archive_plugin = BasePlugin(
    parser=create_grand_archive_parser(),
    fetcher=GrandArchiveCardFetcher()
)

# Create CLI command
cli = grand_archive_plugin.create_cli()

if __name__ == '__main__':
    cli()
