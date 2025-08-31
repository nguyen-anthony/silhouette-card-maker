"""
Refactored Lorcana plugin using the base framework

This demonstrates handling of special image processing (PIL) and API search queries.
"""

import os
import re
from io import BytesIO
from typing import List
from PIL import Image
from plugins.base import BaseDeckParser, BaseCardFetcher, BasePlugin, CardData, ImageInfo, create_simple_parser


class LorcanaCardFetcher(BaseCardFetcher):
    """Fetcher for Lorcana card images with special image processing"""
    
    def get_card_images(self, card_data: CardData) -> List[ImageInfo]:
        name = card_data.identifier
        metadata = card_data.metadata or {}
        enchanted = metadata.get('enchanted', False)
        
        # Format search query
        card_query = self._format_lorcast_query(name, enchanted)
        search_url = f'https://api.lorcast.com/v0/cards/search?q={card_query}'
        
        # Search for card
        response = self.http_client.request(search_url)
        results = response.json().get('results', [])
        
        if not results:
            raise ValueError(f"No results found for card: {name}")
        
        card_info = results[0]
        image_uris = card_info.get('image_uris', {}).get('digital', {})
        
        # Find best available image
        image_url = None
        for size in ['large', 'medium', 'small']:
            if size in image_uris:
                image_url = image_uris[size]
                break
        
        if not image_url:
            raise ValueError(f'No images available for "{name}"')
        
        # Clean filename
        clean_name = re.sub(r'[^\w]', '', name)
        filename = f"{clean_name}.png"
        
        return [ImageInfo(url=image_url, filename=filename)]
    
    def _format_lorcast_query(self, name: str, enchanted: bool) -> str:
        """Format card name for Lorcast API query"""
        query = re.sub(r'[^\w]', '+', name)
        if enchanted:
            query += "+rarity:enchanted"
        return query
    
    def download_image(self, image_info: ImageInfo, output_dir: str) -> str:
        """Custom image download with PIL processing"""
        response = self.http_client.request(image_info.url)
        
        # Process image with PIL
        image = Image.open(BytesIO(response.content))
        
        file_path = os.path.join(output_dir, image_info.filename)
        os.makedirs(output_dir, exist_ok=True)
        
        # Save as PNG
        image.save(file_path, format="PNG")
        
        return file_path


def create_lorcana_parser() -> BaseDeckParser:
    """Create parser for Lorcana deck formats"""
    
    # Dreamborn format: "{quantity} {name} [enchanted]"
    dreamborn_pattern = re.compile(r'^(\d+)\s+(.+?)(?:\s+\[enchanted\])?\s*$', re.IGNORECASE)
    
    def is_dreamborn_line(line: str) -> bool:
        return bool(dreamborn_pattern.match(line))
    
    def extract_dreamborn_data(line: str) -> CardData:
        match = dreamborn_pattern.match(line)
        if not match:
            raise ValueError(f"Invalid dreamborn line: {line}")
        
        quantity = int(match.group(1))
        name = match.group(2).strip()
        enchanted = '[enchanted]' in line.lower()
        
        return CardData(
            identifier=name,
            quantity=quantity,
            metadata={'enchanted': enchanted}
        )
    
    format_patterns = {
        'dreamborn': (is_dreamborn_line, extract_dreamborn_data)
    }
    
    return create_simple_parser(format_patterns)


# Create the plugin instance
lorcana_plugin = BasePlugin(
    parser=create_lorcana_parser(),
    fetcher=LorcanaCardFetcher()
)

# Create CLI command
cli = lorcana_plugin.create_cli()

if __name__ == '__main__':
    cli()
