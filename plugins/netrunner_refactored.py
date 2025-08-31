"""
Refactored Netrunner plugin using the base framework

This demonstrates handling of complex name normalization and multiple deck formats.
"""

import re
from unicodedata import normalize, category
from typing import List
from plugins.base import BaseDeckParser, BaseCardFetcher, BasePlugin, CardData, ImageInfo, create_simple_parser


class NetrunnerCardFetcher(BaseCardFetcher):
    """Fetcher for Netrunner card images"""
    
    def get_card_images(self, card_data: CardData) -> List[ImageInfo]:
        name = card_data.identifier
        
        # Normalize card name for API (handling Unicode characters)
        sanitized = re.sub(r'[^A-Za-z0-9 \-]+', '', 
                          ''.join(c for c in normalize('NFD', name) if category(c) != 'Mn'))
        slugified = re.sub(r'\s+|-', '_', sanitized).lower()
        
        # Query NetrunnerDB API for card info
        card_url = f'https://api-preview.netrunnerdb.com/api/v3/public/cards/{slugified}'
        response = self.http_client.request(card_url)
        
        data = response.json().get('data')
        if isinstance(data, list):
            raise ValueError(f'Could not parse data for card "{name}"')
        
        # Get the latest printing ID
        latest_print_id = data.get('attributes', {}).get('latest_printing_id')
        if not latest_print_id:
            raise ValueError(f'No printing ID found for card "{name}"')
        
        # Build image URL
        image_url = f'https://nro-public.s3.nl-ams.scw.cloud/nro/card-printings/v2/webp/english/card/{latest_print_id}.webp'
        filename = f"{name}.png"  # Save as PNG regardless of source format
        
        return [ImageInfo(url=image_url, filename=filename)]


def create_netrunner_parser() -> BaseDeckParser:
    """Create parser for Netrunner deck formats"""
    
    # Text format: "{Quantity}x {Name} ({Set})" possibly followed by influence pips "•"
    text_pattern = re.compile(r'^(\d+)x\s+(.+?)\s+\((.+?)\)\s*(?:[•\s]+)?$')
    
    def is_text_line(line: str) -> bool:
        return bool(text_pattern.match(line))
    
    def extract_text_data(line: str) -> CardData:
        match = text_pattern.match(line)
        if not match:
            raise ValueError(f"Invalid text line: {line}")
        
        quantity = int(match.group(1).strip())
        name = match.group(2).strip()
        set_name = match.group(3).strip()
        
        return CardData(
            identifier=name,
            quantity=quantity,
            metadata={'set': set_name}
        )
    
    # BBCode format: "{Quantity}x [url={URL}]{Name}[/url] [i]({Set})[/i]"
    bbcode_pattern = re.compile(r'(\d+)x \[url=(https://netrunnerdb.com/en/card/\d+)\](.+)\[/url\] \[i\]\((.+)\)\[/i\].+')
    
    def is_bbcode_line(line: str) -> bool:
        return bool(bbcode_pattern.match(line))
    
    def extract_bbcode_data(line: str) -> CardData:
        match = bbcode_pattern.match(line)
        if not match:
            raise ValueError(f"Invalid BBCode line: {line}")
        
        quantity = int(match.group(1))
        url = match.group(2).strip()
        name = match.group(3).strip()
        set_name = match.group(4).strip()
        
        return CardData(
            identifier=name,
            quantity=quantity,
            metadata={'set': set_name, 'url': url}
        )
    
    # Markdown format: "{Quantity}x [{Name}]({URL}) _({Set})_"
    markdown_pattern = re.compile(r'(\d+)x \[(.+)\]\((https://netrunnerdb.com/en/card/\d+)\) _\((.+)\)_.+')
    
    def is_markdown_line(line: str) -> bool:
        return bool(markdown_pattern.match(line))
    
    def extract_markdown_data(line: str) -> CardData:
        match = markdown_pattern.match(line)
        if not match:
            raise ValueError(f"Invalid Markdown line: {line}")
        
        quantity = int(match.group(1))
        name = match.group(2).strip()
        url = match.group(3).strip()
        set_name = match.group(4).strip()
        
        return CardData(
            identifier=name,
            quantity=quantity,
            metadata={'set': set_name, 'url': url}
        )
    
    format_patterns = {
        'text': (is_text_line, extract_text_data),
        'bbcode': (is_bbcode_line, extract_bbcode_data),
        'markdown': (is_markdown_line, extract_markdown_data),
    }
    
    return create_simple_parser(format_patterns)


# Create the plugin instance
netrunner_plugin = BasePlugin(
    parser=create_netrunner_parser(),
    fetcher=NetrunnerCardFetcher()
)

# Create CLI command
cli = netrunner_plugin.create_cli()

if __name__ == '__main__':
    cli()
