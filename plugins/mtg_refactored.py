"""
Refactored MTG plugin using the base framework

This demonstrates handling of double-sided cards and complex filtering logic.
Features the most comprehensive API integration with Scryfall.
"""

import os
import sys
import re
import json
from typing import List, Set, Optional, Tuple

# Add the parent directory to the Python path for imports
current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(current_dir)
if parent_dir not in sys.path:
    sys.path.insert(0, parent_dir)

from plugins.base import BaseDeckParser, BaseCardFetcher, BasePlugin, CardData, ImageInfo, create_simple_parser


class MTGCardFetcher(BaseCardFetcher):
    """Fetcher for Magic: The Gathering cards from Scryfall"""
    
    DOUBLE_SIDED_LAYOUTS = {'transform', 'modal_dfc'}
    
    def __init__(self, 
                 ignore_set_and_collector_number: bool = False,
                 prefer_older_sets: bool = False,
                 preferred_sets: Optional[Set[str]] = None,
                 prefer_showcase: bool = False,
                 prefer_extra_art: bool = False,
                 **kwargs):
        super().__init__(**kwargs)
        self.ignore_set_and_collector_number = ignore_set_and_collector_number
        self.prefer_older_sets = prefer_older_sets
        self.preferred_sets = preferred_sets or set()
        self.prefer_showcase = prefer_showcase
        self.prefer_extra_art = prefer_extra_art
    
    def get_card_images(self, card_data: CardData) -> List[ImageInfo]:
        metadata = card_data.metadata or {}
        card_name = metadata.get('name', card_data.identifier)
        card_set = metadata.get('set', '')
        collector_number = metadata.get('collector_number', '')
        
        # Use specific set/collector number if available and not ignored
        if (not self.ignore_set_and_collector_number and 
            card_set and collector_number):
            card_info = self._fetch_specific_card(card_set, collector_number)
        else:
            card_info = self._fetch_card_by_name(card_name)
        
        return self._get_image_info(card_info)
    
    def _fetch_specific_card(self, card_set: str, collector_number: str) -> dict:
        """Fetch card by specific set and collector number"""
        url = f"https://api.scryfall.com/cards/{card_set}/{collector_number}"
        response = self.http_client.request(url)
        return response.json()
    
    def _fetch_card_by_name(self, card_name: str) -> dict:
        """Fetch card by name with filtering preferences"""
        # Clean card name
        clean_name = re.sub(r'[^\w\s]', '', card_name)
        url = f'https://api.scryfall.com/cards/named?exact={clean_name}'
        
        response = self.http_client.request(url)
        card_info = response.json()
        
        # Apply filtering if preferences are set
        if (self.prefer_older_sets or self.preferred_sets or 
            self.prefer_showcase or self.prefer_extra_art):
            card_info = self._apply_printing_preferences(card_info)
        
        return card_info
    
    def _apply_printing_preferences(self, card_info: dict) -> dict:
        """Apply printing preferences by fetching all printings"""
        prints_response = self.http_client.request(card_info['prints_search_uri'])
        printings = prints_response.json()['data']
        
        if self.prefer_older_sets:
            printings.reverse()  # Older sets first
        
        # Define filters in order of preference
        filters = [
            lambda c: c['nonfoil'],
            lambda c: not c['digital'],
            lambda c: not c['promo'],
            lambda c: c['set'] in self.preferred_sets if self.preferred_sets else True,
            lambda c: self._check_showcase_preference(c),
            lambda c: self._check_extra_art_preference(c)
        ]
        
        # Apply progressive filtering
        filtered = self._progressive_filter(printings, filters)
        return filtered[0] if filtered else card_info
    
    def _check_showcase_preference(self, card: dict) -> bool:
        """Check if card matches showcase preference"""
        has_showcase = 'frame_effects' in card and 'showcase' in card['frame_effects']
        return not self.prefer_showcase ^ has_showcase
    
    def _check_extra_art_preference(self, card: dict) -> bool:
        """Check if card matches extra art preference"""
        has_extra_art = (card['full_art'] or 
                        card['border_color'] == "borderless" or
                        ('frame_effects' in card and 'extendedart' in card['frame_effects']))
        return not self.prefer_extra_art ^ has_extra_art
    
    def _progressive_filter(self, items: List[dict], filters: List) -> List[dict]:
        """Apply filters progressively, falling back if no matches"""
        pool = items
        
        for filter_func in filters:
            matching = [item for item in pool if filter_func(item)]
            if matching:
                pool = matching
        
        return pool
    
    def _get_image_info(self, card_info: dict) -> List[ImageInfo]:
        """Generate ImageInfo for front and back faces"""
        card_set = card_info['set']
        collector_number = card_info['collector_number']
        layout = card_info['layout']
        clean_name = re.sub(r'[^\w]', '', card_info['name'])
        
        images = []
        
        # Front face
        front_url = f'https://api.scryfall.com/cards/{card_set}/{collector_number}/?format=image&version=png'
        front_filename = f"{clean_name}.png"
        
        if layout in self.DOUBLE_SIDED_LAYOUTS:
            images.append(ImageInfo(url=front_url, filename=front_filename, is_double_sided=True, face="front"))
            
            # Back face
            back_url = f'{front_url}&face=back'
            back_filename = f"{clean_name}_back.png"
            images.append(ImageInfo(url=back_url, filename=back_filename, is_double_sided=True, face="back"))
        else:
            images.append(ImageInfo(url=front_url, filename=front_filename))
        
        return images


def create_mtg_parser() -> BaseDeckParser:
    """Create parser for various MTG deck formats"""
    
    # MTGO format: "1 Card Name"
    mtgo_pattern = re.compile(r'^(\d+)\s+(.+)$')
    
    def is_mtgo_line(line: str) -> bool:
        return bool(mtgo_pattern.match(line) and not line.strip().startswith('//'))
    
    def extract_mtgo_data(line: str) -> CardData:
        match = mtgo_pattern.match(line)
        if not match:
            raise ValueError(f"Invalid MTGO line: {line}")
        
        quantity = int(match.group(1))
        name = match.group(2).strip()
        
        return CardData(
            identifier=name,
            quantity=quantity,
            metadata={'name': name}
        )
    
    # Archidekt format: "1x Card Name (SET) 123"
    archidekt_pattern = re.compile(r'^(\d+)x?\s+(.+?)\s+\((\w+)\)\s+(\d+).*')
    
    def is_archidekt_line(line: str) -> bool:
        return bool(archidekt_pattern.match(line))
    
    def extract_archidekt_data(line: str) -> CardData:
        match = archidekt_pattern.match(line)
        if not match:
            raise ValueError(f"Invalid Archidekt line: {line}")
        
        quantity = int(match.group(1))
        name = match.group(2).strip()
        card_set = match.group(3).strip()
        collector_number = match.group(4).strip()
        
        return CardData(
            identifier=name,
            quantity=quantity,
            metadata={
                'name': name,
                'set': card_set,
                'collector_number': collector_number
            }
        )
    
    # MTGA format: "2 Card Name (SET) 123" or "2x Card Name"
    mtga_pattern = re.compile(r'(\d+)x?\s+(.+?)\s+\((\w+)\)\s+(\d+)', re.IGNORECASE)
    mtga_fallback_pattern = re.compile(r'(\d+)x?\s+(.+)')
    
    def is_mtga_line(line: str) -> bool:
        return bool(mtga_pattern.match(line) or mtga_fallback_pattern.match(line))
    
    def extract_mtga_data(line: str) -> CardData:
        match = mtga_pattern.match(line)
        if match:
            quantity = int(match.group(1))
            name = match.group(2).strip()
            card_set = match.group(3).strip()
            collector_number = match.group(4).strip()
            
            return CardData(
                identifier=name,
                quantity=quantity,
                metadata={
                    'name': name,
                    'set': card_set,
                    'collector_number': collector_number
                }
            )
        else:
            # Fallback pattern
            match = mtga_fallback_pattern.match(line)
            if not match:
                raise ValueError(f"Invalid MTGA line: {line}")
            
            quantity = int(match.group(1))
            name = match.group(2).strip()
            
            return CardData(
                identifier=name,
                quantity=quantity,
                metadata={'name': name}
            )
    
    # Simple format: just card names, one per line
    def is_simple_line(line: str) -> bool:
        return bool(line.strip()) and not line.strip().startswith('//')
    
    def extract_simple_data(line: str) -> CardData:
        name = line.strip()
        return CardData(
            identifier=name,
            quantity=1,
            metadata={'name': name}
        )
    
    # Deckstats format: "1 [SET#123] Card Name" or "1 Card Name"
    deckstats_pattern = re.compile(r'^(\d+)\s+(?:\[(\w+)?#(\w+)\]\s+)?(.+)$')
    
    def is_deckstats_line(line: str) -> bool:
        return bool(deckstats_pattern.match(line)) and not line.strip().startswith('//')
    
    def extract_deckstats_data(line: str) -> CardData:
        match = deckstats_pattern.match(line)
        if not match:
            raise ValueError(f"Invalid Deckstats line: {line}")
        
        quantity = int(match.group(1))
        card_set = match.group(2) or ""
        collector_number = match.group(3) or ""
        name = match.group(4).strip()
        
        return CardData(
            identifier=name,
            quantity=quantity,
            metadata={
                'name': name,
                'set': card_set,
                'collector_number': collector_number
            }
        )
    
    # Moxfield format: "1 Card Name (SET) 123"
    moxfield_pattern = re.compile(r'^(\d+)\s+(.+?)\s+\((\w+)\)\s+([\w\-]+)')
    
    def is_moxfield_line(line: str) -> bool:
        return bool(moxfield_pattern.match(line))
    
    def extract_moxfield_data(line: str) -> CardData:
        match = moxfield_pattern.match(line)
        if not match:
            raise ValueError(f"Invalid Moxfield line: {line}")
        
        quantity = int(match.group(1))
        name = match.group(2).strip()
        card_set = match.group(3).strip()
        collector_number = match.group(4).strip()
        
        return CardData(
            identifier=name,
            quantity=quantity,
            metadata={
                'name': name,
                'set': card_set,
                'collector_number': collector_number
            }
        )
    
    # Scryfall JSON format
    def parse_scryfall_json(deck_content: str) -> List[CardData]:
        """Parse Scryfall deck builder JSON format"""
        data = json.loads(deck_content)
        entries = data.get("entries", {})
        items = (entries.get("mainboard", []) + 
                entries.get("sideboard", []) + 
                entries.get("maybeboard", []))
        
        cards = []
        for item in items:
            card_id = item.get("card_digest", {}).get("scryfall_id")
            quantity = item.get("count", 1)
            name = item.get("card_digest", {}).get("name", "")
            
            cards.append(CardData(
                identifier=card_id or name,
                quantity=quantity,
                metadata={
                    'name': name,
                    'scryfall_id': card_id,
                    'from_json': True
                }
            ))
        
        return cards
    
    format_patterns = {
        'simple': (is_simple_line, extract_simple_data),
        'mtgo': (is_mtgo_line, extract_mtgo_data),
        'mtga': (is_mtga_line, extract_mtga_data),
        'archidekt': (is_archidekt_line, extract_archidekt_data),
        'deckstats': (is_deckstats_line, extract_deckstats_data),
        'moxfield': (is_moxfield_line, extract_moxfield_data),
    }
    
    # Create parser with JSON support
    class MTGDeckParser(BaseDeckParser):
        def parse(self, deck_content: str) -> List[CardData]:
            deck_content = deck_content.strip()
            
            # Check if it's JSON format
            if deck_content.startswith('{'):
                return parse_scryfall_json(deck_content)
            
            # Try each format in order of specificity (most specific first)
            format_order = ['moxfield', 'archidekt', 'deckstats', 'mtga', 'mtgo', 'simple']
            
            for format_name in format_order:
                line_matcher, data_extractor = format_patterns[format_name]
                cards = []
                errors = []
                
                for line in deck_content.strip().split('\n'):
                    line = line.strip()
                    if not line or line.startswith('//') or line.startswith('#'):
                        continue
                    
                    if line_matcher(line):
                        try:
                            card_data = data_extractor(line)
                            cards.append(card_data)
                        except Exception as e:
                            errors.append((line, e))
                    else:
                        # If this line doesn't match the current format, 
                        # this format is not the right one
                        break
                else:
                    # If we got here, all lines matched this format
                    if cards:
                        if errors:
                            print(f"Errors in {format_name} format: {errors}")
                        return cards
            
            # If no format worked, raise an error
            raise ValueError("Could not parse deck with any supported format")
        
        def supported_formats(self) -> List[str]:
            return ['simple', 'mtgo', 'mtga', 'archidekt', 'deckstats', 'moxfield', 'scryfall_json']
    
    return MTGDeckParser()


# Create the plugin with customizable options
def create_mtg_plugin(**fetcher_options) -> BasePlugin:
    """Create MTG plugin with customizable fetcher options"""
    return BasePlugin(
        parser=create_mtg_parser(),
        fetcher=MTGCardFetcher(**fetcher_options)
    )


# Default plugin instance
mtg_plugin = create_mtg_plugin()

# Create CLI command
cli = mtg_plugin.create_cli()

if __name__ == '__main__':
    cli()
