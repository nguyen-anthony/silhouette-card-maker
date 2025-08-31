"""
Refactored One Piece plugin using the base framework

This demonstrates handling multiple deck formats for the same game.
"""

import re
from typing import List
from plugins.base import BaseDeckParser, BaseCardFetcher, BasePlugin, CardData, ImageInfo, create_simple_parser


class OnePieceCardFetcher(BaseCardFetcher):
    """Fetcher for One Piece card images"""
    
    def get_card_images(self, card_data: CardData) -> List[ImageInfo]:
        card_number = card_data.identifier
        image_url = f'https://en.onepiece-cardgame.com/images/cardlist/card/{card_number}.png'
        filename = f"{card_number}.png"
        
        return [ImageInfo(url=image_url, filename=filename)]


def create_one_piece_parser() -> BaseDeckParser:
    """Create parser for One Piece deck formats"""
    
    # OPTCG Sim format: "{quantity}x{card number}"
    optcgsim_pattern = re.compile(r'^(\d{1})x([A-Z0-9]+-\d+)$')
    
    def is_optcgsim_line(line: str) -> bool:
        return bool(optcgsim_pattern.match(line))
    
    def extract_optcgsim_data(line: str) -> CardData:
        match = optcgsim_pattern.match(line)
        if not match:
            raise ValueError(f"Invalid OPTCG Sim line: {line}")
        
        quantity = int(match.group(1).strip())
        card_code = match.group(2).strip()
        
        return CardData(identifier=card_code, quantity=quantity)
    
    # EG Man format: "{quantity} {card number} {name}"
    egman_pattern = re.compile(r'^\s*(\d+)\s+([A-Z0-9]+-\d+)\s+(.+?)\s*$')
    
    def is_egman_line(line: str) -> bool:
        return bool(egman_pattern.match(line))
    
    def extract_egman_data(line: str) -> CardData:
        match = egman_pattern.match(line)
        if not match:
            raise ValueError(f"Invalid EG Man line: {line}")
        
        quantity = int(match.group(1))
        card_code = match.group(2).strip()
        name = match.group(3).strip()
        
        return CardData(
            identifier=card_code,
            quantity=quantity,
            metadata={'name': name}
        )
    
    format_patterns = {
        'optcgsim': (is_optcgsim_line, extract_optcgsim_data),
        'egman': (is_egman_line, extract_egman_data),
    }
    
    return create_simple_parser(format_patterns)


# Create the plugin instance
one_piece_plugin = BasePlugin(
    parser=create_one_piece_parser(),
    fetcher=OnePieceCardFetcher()
)

# Create CLI command
cli = one_piece_plugin.create_cli()

if __name__ == '__main__':
    cli()
