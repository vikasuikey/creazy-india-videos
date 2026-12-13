#!/usr/bin/env python3
"""
Multi-Page Configuration Manager
Allows scripts to easily work with multiple pages/accounts
"""
import os
import json
from pathlib import Path
from typing import Optional, List, Dict, Any
from dotenv import load_dotenv
from src.models.schemas import Config

BASE_DIR = Path(__file__).parent
PAGES_DIR = BASE_DIR / "pages"


class PageManager:
    """Manages multi-page configuration and context switching"""
    
    def __init__(self):
        self.pages_dir = PAGES_DIR
        self._current_page: Optional[Dict] = None
        self._current_config: Optional[Config] = None
    
    def discover_pages(self) -> List[Dict]:
        """Discover all configured pages from pages/ directory"""
        pages = []
        if not self.pages_dir.exists():
            return pages
        
        for item in self.pages_dir.iterdir():
            if item.is_dir():
                config_file = item / "config.json"
                env_file = item / ".env"
                if config_file.exists():
                    try:
                        with open(config_file) as f:
                            config = json.load(f)
                        config["folder"] = item.name
                        config["path"] = str(item)
                        config["has_env"] = env_file.exists()
                        pages.append(config)
                    except Exception as e:
                        print(f"Warning: Failed to read {config_file}: {e}")
        return pages
    
    def list_pages(self) -> List[Dict]:
        """Get list of pages with summary info"""
        pages = self.discover_pages()
        return [
            {
                "folder": p["folder"],
                "name": p.get("page_name", "Unknown"),
                "id": p.get("page_id", "Unknown"),
                "category": p.get("page_category", "N/A"),
                "ig_username": p.get("ig_username", "N/A"),
                "has_env": p.get("has_env", False)
            }
            for p in pages
        ]
    
    def load_page(self, folder_name: str) -> Optional[Config]:
        """Load a specific page's configuration"""
        page_dir = self.pages_dir / folder_name
        env_file = page_dir / ".env"
        
        if not env_file.exists():
            print(f"No .env found in {folder_name}")
            return None
        
        # Load env file
        load_dotenv(env_file, override=True)
        
        # Create Config object
        config = Config()
        self._current_page = {"folder": folder_name, "path": str(page_dir)}
        self._current_config = config
        
        return config
    
    def load_page_by_name(self, page_name: str) -> Optional[Config]:
        """Load page by page name (fuzzy match)"""
        pages = self.discover_pages()
        for page in pages:
            if page_name.lower() in page.get("page_name", "").lower():
                return self.load_page(page["folder"])
        return None
    
    def load_page_by_id(self, page_id: str) -> Optional[Config]:
        """Load page by page ID"""
        pages = self.discover_pages()
        for page in pages:
            if page.get("page_id") == page_id:
                return self.load_page(page["folder"])
        return None
    
    def get_current_config(self) -> Optional[Config]:
        """Get currently loaded config"""
        if self._current_config is None:
            # Try loading from root .env as fallback
            root_env = BASE_DIR / ".env"
            if root_env.exists():
                load_dotenv(root_env, override=True)
                self._current_config = Config()
        return self._current_config
    
    def get_current_page_info(self) -> Optional[Dict]:
        """Get info about currently loaded page"""
        if self._current_page:
            return self._current_page
        
        # Try to detect from root .env
        root_env = BASE_DIR / ".env"
        if root_env.exists():
            load_dotenv(root_env)
            page_id = os.getenv('PAGE_ID')
            if page_id:
                pages = self.discover_pages()
                for p in pages:
                    if p.get("page_id") == page_id:
                        return {"folder": p["folder"], "path": p["path"]}
        return None
    
    def get_data_dir(self, page_folder: Optional[str] = None) -> Path:
        """Get data directory for a page (or current page)"""
        if page_folder:
            return self.pages_dir / page_folder / "data"
        elif self._current_page:
            return Path(self._current_page["path"]) / "data"
        else:
            # Fallback to root data
            return BASE_DIR / "data"
    
    def switch_to_page(self, folder_name: str) -> bool:
        """Switch root .env to point to a specific page (for legacy scripts)"""
        page_dir = self.pages_dir / folder_name
        env_file = page_dir / ".env"
        root_env = BASE_DIR / ".env"
        
        if not env_file.exists():
            print(f"No .env found in {folder_name}")
            return False
        
        import shutil
        shutil.copy2(env_file, root_env)
        print(f"✅ Switched root .env to page: {folder_name}")
        return True
    
    def create_page_config(self, page_data: Dict) -> Path:
        """Create a new page folder structure from API response"""
        page_name = page_data['name'].replace(' ', '_').replace('/', '_')
        page_id = page_data['id']
        folder_name = f"{page_name}_{page_id}"
        page_dir = self.pages_dir / folder_name
        
        # Create directories
        page_dir.mkdir(parents=True, exist_ok=True)
        (page_dir / "data").mkdir(exist_ok=True)
        (page_dir / "data" / "thumbnails").mkdir(exist_ok=True)
        
        # Save config.json
        config_file = page_dir / "config.json"
        with open(config_file, 'w') as f:
            json.dump(page_data, f, indent=2)
        
        return page_dir


# Convenience functions for scripts
def get_page_manager() -> PageManager:
    """Get singleton PageManager instance"""
    if not hasattr(get_page_manager, '_instance'):
        get_page_manager._instance = PageManager()
    return get_page_manager._instance


def load_config(page_folder: Optional[str] = None, 
                page_name: Optional[str] = None,
                page_id: Optional[str] = None) -> Config:
    """
    Load configuration for a page.
    
    Priority:
    1. Explicit page_folder
    2. Explicit page_name (fuzzy match)
    3. Explicit page_id
    4. Current context
    5. Root .env fallback
    """
    pm = get_page_manager()
    
    if page_folder:
        return pm.load_page(page_folder)
    elif page_name:
        return pm.load_page_by_name(page_name)
    elif page_id:
        return pm.load_page_by_id(page_id)
    else:
        return pm.get_current_config()


def get_data_dir(page_folder: Optional[str] = None) -> Path:
    """Get data directory for a page"""
    pm = get_page_manager()
    return pm.get_data_dir(page_folder)


# For backward compatibility - load from root .env
def load_root_config() -> Config:
    """Load config from root .env (legacy)"""
    load_dotenv(BASE_DIR / ".env", override=True)
    return Config()