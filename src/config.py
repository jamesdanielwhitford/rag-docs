"""Configuration management for RAG Docs application."""
import json
import os
from pathlib import Path
from typing import Dict, List, Optional
from dataclasses import dataclass, asdict


@dataclass
class FolderArea:
    """Represents a folder area/collection."""
    name: str
    path: str
    description: Optional[str] = None
    collection_name: str = None

    def __post_init__(self):
        if self.collection_name is None:
            # Create a safe collection name from the area name
            self.collection_name = self.name.lower().replace(' ', '_').replace('-', '_')


class Config:
    """Manages application configuration."""

    def __init__(self, config_path: str = "config.json"):
        self.config_path = Path(config_path)
        self.db_path = Path("chroma_db")
        self.areas: Dict[str, FolderArea] = {}
        self.load()

    def load(self):
        """Load configuration from file."""
        if self.config_path.exists():
            with open(self.config_path, 'r') as f:
                data = json.load(f)
                self.db_path = Path(data.get('db_path', 'chroma_db'))

                areas_data = data.get('areas', {})
                self.areas = {
                    name: FolderArea(**area_data)
                    for name, area_data in areas_data.items()
                }
        else:
            # Create default config
            self.save()

    def save(self):
        """Save configuration to file."""
        data = {
            'db_path': str(self.db_path),
            'areas': {
                name: asdict(area)
                for name, area in self.areas.items()
            }
        }

        with open(self.config_path, 'w') as f:
            json.dump(data, f, indent=2)

    def add_area(self, name: str, path: str, description: Optional[str] = None) -> FolderArea:
        """Add a new folder area."""
        if name in self.areas:
            raise ValueError(f"Area '{name}' already exists")

        if not Path(path).exists():
            raise ValueError(f"Path '{path}' does not exist")

        area = FolderArea(name=name, path=path, description=description)
        self.areas[name] = area
        self.save()
        return area

    def remove_area(self, name: str):
        """Remove a folder area."""
        if name not in self.areas:
            raise ValueError(f"Area '{name}' does not exist")

        del self.areas[name]
        self.save()

    def get_area(self, name: str) -> Optional[FolderArea]:
        """Get a folder area by name."""
        return self.areas.get(name)

    def list_areas(self) -> List[FolderArea]:
        """List all folder areas."""
        return list(self.areas.values())
