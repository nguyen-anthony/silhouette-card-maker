"""
Refactored Flesh and Blood plugin using the base framework

This demonstrates handling of game-specific metadata (pitch values).
"""

import re
from enum import Enum
from typing import List
from plugins.base import BaseDeckParser, BaseCardFetcher, BasePlugin, CardData, ImageInfo, create_simple_parser


class Pitch(str, Enum):
    RED = '1'
    YELLOW = '2'
    BLUE = '3'
    NONE = ''


class FleshAndBloodCardFetcher(BaseCardFetcher):
    """Fetcher for Flesh and Blood card images"""
    
    def get_card_images(self, card_data: CardData) -> List[ImageInfo]:
        name = card_data.identifier
        metadata = card_data.metadata or {}
        pitch = metadata.get('pitch', Pitch.NONE)
        
        # Sanitize card name for URL
        sanitized = re.sub(r'[^A-Za-z0-9 ]+', '', name)
        slugified = re.sub(r'\s+', '+', sanitized).lower()
        
        # Build pitch parameter
        pitch_argument = f'&pitch_lookup=exact&pitch={pitch.value}' if pitch != Pitch.NONE else ''
        
        # Query for card info
        search_url = f'https://cards.fabtcg.com/api/search/v1/cards/?name={slugified}{pitch_argument}'
        search_response = self.http_client.request(search_url)
        
        results = search_response.json().get('results', [])
        if not results:
            raise ValueError(f"No results found for card: {name}")
        
        card_art_url = results[0].get('image', {}).get('normal')
        if not card_art_url:
            raise ValueError(f"No image found for card: {name}")
        
        # Clean filename
        clean_name = re.sub(r'[^A-Za-z0-9]', '', sanitized)
        filename = f"{clean_name}.png"
        
        return [ImageInfo(url=card_art_url, filename=filename)]


def create_fab_parser() -> BaseDeckParser:
    """Create parser for Flesh and Blood deck formats"""
    
    # Fabrary format: "{quantity}x {name} ({pitch})" where pitch is optional
    fabrary_pattern = re.compile(r'(\d+)x\s+([^(]+?)(?:\s+\((red|yellow|blue)\))?$')
    
    def is_fabrary_line(line: str) -> bool:
        return bool(fabrary_pattern.match(line))
    
    def extract_fabrary_data(line: str) -> CardData:
        match = fabrary_pattern.match(line)
        if not match:
            raise ValueError(f"Invalid fabrary line: {line}")
        
        quantity = int(match.group(1).strip())
        name = match.group(2).strip()
        pitch_str = match.group(3)
        
        # Convert pitch string to enum
        pitch = Pitch.NONE
        if pitch_str:
            pitch_str = pitch_str.strip().lower()
            if pitch_str == 'red':
                pitch = Pitch.RED
            elif pitch_str == 'yellow':
                pitch = Pitch.YELLOW
            elif pitch_str == 'blue':
                pitch = Pitch.BLUE
        
        return CardData(
            identifier=name,
            quantity=quantity,
            metadata={'pitch': pitch}
        )
    
    format_patterns = {
        'fabrary': (is_fabrary_line, extract_fabrary_data)
    }
    
    return create_simple_parser(format_patterns)


# Create the plugin instance
fab_plugin = BasePlugin(
    parser=create_fab_parser(),
    fetcher=FleshAndBloodCardFetcher()
)

# Create CLI command
cli = fab_plugin.create_cli()

if __name__ == '__main__':
    cli()
