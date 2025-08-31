"""
Refactored Yu-Gi-Oh plugin using the base framework

This shows how the more complex YDK/YDKE parsing becomes much cleaner.
"""

import os
import sys
import numpy as np
import base64
from typing import List, Union

# Add the parent directory to the Python path for imports
current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(current_dir)
if parent_dir not in sys.path:
    sys.path.insert(0, parent_dir)

from plugins.base import BaseDeckParser, BaseCardFetcher, BasePlugin, CardData, ImageInfo


class YugiohCardFetcher(BaseCardFetcher):
    """Fetcher for Yu-Gi-Oh card images from YGOProDeck"""
    
    def get_card_images(self, card_data: CardData) -> List[ImageInfo]:
        # For Yu-Gi-Oh, the identifier is the passcode
        passcode = card_data.identifier
        image_url = f'https://images.ygoprodeck.com/images/cards/{passcode}.jpg'
        filename = f"{passcode}.jpg"
        
        return [ImageInfo(url=image_url, filename=filename)]


class YugiohDeckParser(BaseDeckParser):
    """Parser for Yu-Gi-Oh deck formats (YDK and YDKE)"""
    
    def parse(self, deck_content: Union[str, bytes]) -> List[CardData]:
        if isinstance(deck_content, bytes):
            deck_content = deck_content.decode('utf-8')
            
        deck_content = deck_content.strip()
        
        # Determine format and parse accordingly
        if deck_content.startswith("ydke://"):
            return self._parse_ydke(deck_content)
        else:
            # Assume YDK format
            return self._parse_ydk_content(deck_content)
    
    def _parse_ydke(self, ydke_string: str) -> List[CardData]:
        """Parse YDKE format"""
        components = ydke_string[len("ydke://"):].split("!")
        if len(components) != 4:
            raise ValueError('Invalid YDKE format. Expected "ydke://[main]![extra]![side]!"')
        
        # Decode each section
        all_cards = []
        for component in components[:3]:  # main, extra, side
            if component:  # Skip empty sections
                passcodes = self._base64_to_passcodes(component)
                all_cards.extend(passcodes)
        
        # Convert to CardData with quantities
        return self._cards_to_carddata(all_cards)
    
    def _parse_ydk_content(self, ydk_content: str) -> List[CardData]:
        """Parse YDK format from content"""
        deck = {"#main": [], "#extra": [], "!side": []}
        current_section = None
        
        for line in ydk_content.split('\n'):
            line = line.strip()
            if not line:
                continue
                
            if line in deck:
                current_section = line
                continue
                
            if current_section is not None and line.isdigit():
                deck[current_section].append(int(line))
        
        # Combine all sections
        all_cards = deck["#main"] + deck["#extra"] + deck["!side"]
        return self._cards_to_carddata(all_cards)
    
    def _base64_to_passcodes(self, b64_string: str) -> List[int]:
        """Convert base64 string to list of passcodes"""
        return np.frombuffer(base64.b64decode(b64_string), dtype=np.uint32).tolist()
    
    def _cards_to_carddata(self, passcodes: List[int]) -> List[CardData]:
        """Convert list of passcodes to CardData with quantities"""
        card_counts = {}
        for passcode in passcodes:
            card_counts[passcode] = card_counts.get(passcode, 0) + 1
        
        return [
            CardData(identifier=str(passcode), quantity=quantity)
            for passcode, quantity in card_counts.items()
        ]
    
    def supported_formats(self) -> List[str]:
        return ['ydke', 'ydk']


# Create the plugin instance
yugioh_plugin = BasePlugin(
    parser=YugiohDeckParser(),
    fetcher=YugiohCardFetcher()
)

# Create CLI command
cli = yugioh_plugin.create_cli()

if __name__ == '__main__':
    cli()
