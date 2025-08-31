"""
Base framework for card game plugins

This module provides abstract base classes and utilities that eliminate code duplication
across different card game integrations (MTG, Yu-Gi-Oh, Digimon, etc.)
"""

from abc import ABC, abstractmethod
from typing import Dict, List, Tuple, Any, Optional, Callable, Union
from enum import Enum
import os
import requests
import time
import click
from dataclasses import dataclass


@dataclass
class CardData:
    """Standardized card data structure"""
    identifier: str  # Card ID/passcode/name - whatever uniquely identifies the card
    quantity: int
    metadata: Optional[Dict[str, Any]] = None  # Game-specific extra data (set, pitch, etc.)


@dataclass
class ImageInfo:
    """Information about a card image"""
    url: str
    filename: str
    is_double_sided: bool = False
    face: str = "front"  # "front", "back"


class BaseHTTPClient:
    """Standardized HTTP client with rate limiting and error handling"""
    
    def __init__(self, rate_limit_seconds: float = 0.15, user_agent: str = "silhouette-card-maker/0.1"):
        self.rate_limit = rate_limit_seconds
        self.user_agent = user_agent
        
    def request(self, url: str, **kwargs) -> requests.Response:
        """Make HTTP request with rate limiting"""
        headers = kwargs.get('headers', {})
        headers.update({
            'user-agent': self.user_agent,
            'accept': '*/*'
        })
        kwargs['headers'] = headers
        
        response = requests.get(url, **kwargs)
        response.raise_for_status()
        
        time.sleep(self.rate_limit)
        return response


class BaseDeckParser(ABC):
    """Abstract base class for deck format parsers"""
    
    @abstractmethod
    def parse(self, deck_content: Union[str, bytes]) -> List[CardData]:
        """Parse deck content and return list of CardData objects"""
        pass
    
    @abstractmethod
    def supported_formats(self) -> List[str]:
        """Return list of supported format names"""
        pass


class BaseCardFetcher(ABC):
    """Abstract base class for card data/image fetchers"""
    
    def __init__(self, http_client: Optional[BaseHTTPClient] = None):
        self.http_client = http_client or BaseHTTPClient()
    
    @abstractmethod
    def get_card_images(self, card_data: CardData) -> List[ImageInfo]:
        """Get image URLs/info for a card"""
        pass
    
    def download_image(self, image_info: ImageInfo, output_dir: str) -> str:
        """Download image and return saved file path"""
        response = self.http_client.request(image_info.url)
        
        file_path = os.path.join(output_dir, image_info.filename)
        os.makedirs(output_dir, exist_ok=True)
        
        with open(file_path, 'wb') as f:
            f.write(response.content)
            
        return file_path


class BasePlugin:
    """Base plugin class that combines parser and fetcher"""
    
    def __init__(self, parser: BaseDeckParser, fetcher: BaseCardFetcher):
        self.parser = parser
        self.fetcher = fetcher
        
    def process_deck(
        self,
        deck_content: Union[str, bytes],
        format_name: str,
        front_dir: str = "game/front",
        double_sided_dir: str = "game/double_sided"
    ) -> List[str]:
        """Process entire deck and return list of saved image paths"""
        
        if format_name not in self.parser.supported_formats():
            raise ValueError(f"Unsupported format: {format_name}")
            
        cards = self.parser.parse(deck_content)
        saved_files = []
        
        for index, card_data in enumerate(cards, 1):
            print(f"Processing card {index}: {card_data.identifier} (qty: {card_data.quantity})")
            
            try:
                images = self.fetcher.get_card_images(card_data)
                
                for img_info in images:
                    # Determine output directory
                    output_dir = double_sided_dir if img_info.is_double_sided else front_dir
                    
                    # Generate multiple copies based on quantity
                    for copy_num in range(card_data.quantity):
                        # Modify filename to include copy number
                        base_name, ext = os.path.splitext(img_info.filename)
                        final_filename = f"{index}{base_name}_{copy_num + 1}{ext}"
                        
                        final_img_info = ImageInfo(
                            url=img_info.url,
                            filename=final_filename,
                            is_double_sided=img_info.is_double_sided,
                            face=img_info.face
                        )
                        
                        file_path = self.fetcher.download_image(final_img_info, output_dir)
                        saved_files.append(file_path)
                        print(f"Saved: {file_path}")
                        
            except Exception as e:
                print(f"Error processing {card_data.identifier}: {e}")
                
        return saved_files
    
    def create_cli(self) -> click.Command:
        """Generate a standardized CLI command for this plugin"""
        
        @click.command()
        @click.argument('deck_path')
        @click.argument('format', type=click.Choice(self.parser.supported_formats(), case_sensitive=False))
        @click.option('--front-dir', default='game/front', help='Directory for front-side images')
        @click.option('--double-sided-dir', default='game/double_sided', help='Directory for double-sided images')
        def cli(deck_path: str, format: str, front_dir: str, double_sided_dir: str):
            """Fetch card images from deck file"""
            
            if not os.path.isfile(deck_path):
                print(f'{deck_path} is not a valid file.')
                return
                
            with open(deck_path, 'r') as f:
                deck_content = f.read()
                
            self.process_deck(deck_content, format, front_dir, double_sided_dir)
            
        return cli


def create_simple_parser(
    format_patterns: Dict[str, Tuple[Callable[[str], bool], Callable[[str], CardData]]]
) -> BaseDeckParser:
    """Factory function to create simple regex-based parsers
    
    Args:
        format_patterns: Dict mapping format names to (line_matcher, data_extractor) tuples
    """
    
    class SimpleDeckParser(BaseDeckParser):
        def __init__(self):
            self.patterns = format_patterns
            
        def parse(self, deck_content: Union[str, bytes]) -> List[CardData]:
            if isinstance(deck_content, bytes):
                deck_content = deck_content.decode('utf-8')
                
            # Try each format until one works
            for format_name, (line_matcher, data_extractor) in self.patterns.items():
                cards = []
                errors = []
                
                for line in deck_content.strip().split('\n'):
                    line = line.strip()
                    if not line:
                        continue
                        
                    if line_matcher(line):
                        try:
                            card_data = data_extractor(line)
                            cards.append(card_data)
                        except Exception as e:
                            errors.append((line, e))
                    else:
                        print(f"Skipping: {line}")
                        
                # If we successfully parsed some cards, assume this is the right format
                if cards:
                    if errors:
                        print(f"Errors in {format_name} format: {errors}")
                    return cards
                    
            raise ValueError("Could not parse deck with any supported format")
            
        def supported_formats(self) -> List[str]:
            return list(self.patterns.keys())
            
    return SimpleDeckParser()
