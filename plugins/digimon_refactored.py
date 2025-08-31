"""
Refactored Digimon plugin using the base framework

This demonstrates how to handle multiple deck formats with automatic detection.
"""

import os
import sys
import re
from ast import literal_eval
from typing import List

# Add the parent directory to the Python path for imports
current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(current_dir)
if parent_dir not in sys.path:
    sys.path.insert(0, parent_dir)

from plugins.base import BaseDeckParser, BaseCardFetcher, BasePlugin, CardData, ImageInfo, create_simple_parser
from typing import List
from plugins.base import BaseDeckParser, BaseCardFetcher, BasePlugin, CardData, ImageInfo, create_simple_parser


class DigimonCardFetcher(BaseCardFetcher):
    """Fetcher for Digimon card images"""
    
    def get_card_images(self, card_data: CardData) -> List[ImageInfo]:
        card_number = card_data.identifier
        image_url = f'https://world.digimoncard.com/images/cardlist/card/{card_number}.png'
        filename = f"{card_number}.jpg"  # Keep original JPG extension
        
        return [ImageInfo(url=image_url, filename=filename)]


class DigimonDeckParser(BaseDeckParser):
    """Parser for various Digimon deck formats"""
    
    def parse(self, deck_content: str) -> List[CardData]:
        deck_content = deck_content.strip()
        
        # Try to detect format and parse accordingly
        
        # TTS format detection (Python list-like)
        if deck_content.startswith('[') and deck_content.endswith(']'):
            return self._parse_tts(deck_content)
        
        # Try other formats line by line
        for line in deck_content.split('\n')[:3]:  # Check first few lines
            line = line.strip()
            if not line:
                continue
                
            # Digimon Card IO format: "3 Agumon BT1-010"
            if re.match(r'^\d+\s+.+?\s+[A-Z0-9]+-\d+\s*$', line):
                return self._parse_digimoncardio(deck_content)
            
            # Digimon Card App format: "BT1-010 Agumon 3"
            if re.match(r'^[A-Z0-9]+-\d+\s+.+?\s+\d+\s*$', line):
                return self._parse_digimoncardapp(deck_content)
            
            # Digimon Meta format: "3 (BT1-010)"
            if re.match(r'^\d+\s+\([a-zA-Z0-9]+-\d+\)\s*$', line):
                return self._parse_digimonmeta(deck_content)
            
            # Untap format: "3 Agumon (DCG) (BT1-010)" or "3 Agumon [DCG] (BT1-010)"
            if re.match(r'^\d+\s+.+?\s+(?:\(DCG\)|\[DCG\])\s+\([A-Z0-9]+-\d+\)\s*$', line):
                return self._parse_untap(deck_content)
        
        raise ValueError("Could not detect Digimon deck format")
    
    def _parse_tts(self, deck_content: str) -> List[CardData]:
        """Parse TTS format (Python list of card codes)"""
        card_codes = literal_eval(deck_content.strip())
        return [CardData(identifier=code, quantity=1) for code in card_codes]
    
    def _parse_digimoncardio(self, deck_content: str) -> List[CardData]:
        """Parse Digimon Card IO format: '{quantity} {name} {card code}'"""
        pattern = re.compile(r'^(\d+)\s+(.+?)\s+([A-Z0-9]+-\d+)\s*$')
        cards = []
        
        for line in deck_content.strip().split('\n'):
            line = line.strip()
            if not line:
                continue
                
            match = pattern.match(line)
            if match:
                quantity = int(match.group(1))
                name = match.group(2).strip()
                card_code = match.group(3).strip()
                
                cards.append(CardData(
                    identifier=card_code,
                    quantity=quantity,
                    metadata={'name': name}
                ))
        
        return cards
    
    def _parse_digimoncardapp(self, deck_content: str) -> List[CardData]:
        """Parse Digimon Card App format: '{card code} {name} {quantity}'"""
        pattern = re.compile(r'^([A-Z0-9]+-\d+)\s+(.+?)\s+(\d+)\s*$')
        cards = []
        
        for line in deck_content.strip().split('\n'):
            line = line.strip()
            if not line:
                continue
                
            match = pattern.match(line)
            if match:
                card_code = match.group(1).strip()
                name = match.group(2).strip()
                quantity = int(match.group(3))
                
                cards.append(CardData(
                    identifier=card_code,
                    quantity=quantity,
                    metadata={'name': name}
                ))
        
        return cards
    
    def _parse_digimonmeta(self, deck_content: str) -> List[CardData]:
        """Parse Digimon Meta format: '{quantity} ({card code})'"""
        pattern = re.compile(r'^(\d+)\s+\(([a-zA-Z0-9]+-\d+)\)\s*$')
        cards = []
        
        for line in deck_content.strip().split('\n'):
            line = line.strip()
            if not line:
                continue
                
            match = pattern.match(line)
            if match:
                quantity = int(match.group(1))
                card_code = match.group(2).strip()
                
                cards.append(CardData(identifier=card_code, quantity=quantity))
        
        return cards
    
    def _parse_untap(self, deck_content: str) -> List[CardData]:
        """Parse Untap format: '{quantity} {name} (DCG) ({card code})' or '{quantity} {name} [DCG] ({card code})'"""
        pattern = re.compile(r'^(\d+)\s+(.+?)\s+(?:\(DCG\)|\[DCG\])\s+\(([A-Z0-9]+-\d+)\)\s*$')
        cards = []
        
        for line in deck_content.strip().split('\n'):
            line = line.strip()
            if not line:
                continue
                
            match = pattern.match(line)
            if match:
                quantity = int(match.group(1))
                name = match.group(2).strip()
                card_code = match.group(3).strip()
                
                cards.append(CardData(
                    identifier=card_code,
                    quantity=quantity,
                    metadata={'name': name}
                ))
        
        return cards
    
    def supported_formats(self) -> List[str]:
        return ['tts', 'digimoncardio', 'digimoncarddev', 'digimoncardapp', 'digimonmeta', 'untap']


# Create the plugin instance
digimon_plugin = BasePlugin(
    parser=DigimonDeckParser(),
    fetcher=DigimonCardFetcher()
)

# Create CLI command
cli = digimon_plugin.create_cli()

if __name__ == '__main__':
    cli()
