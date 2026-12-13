#!/usr/bin/env python3
"""
Example: Using Multi-Page Configuration in Scripts
===================================================
This shows how to adapt existing scripts to work with multiple pages.
"""
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

from src.utils.page_manager import get_page_manager, load_config, get_data_dir
from src.models.schemas import Config


def example_basic_usage():
    """Basic usage - load config for a specific page"""
    print("=" * 60)
    print("EXAMPLE 1: Basic Usage")
    print("=" * 60)
    
    # Option 1: Load by folder name (exact)
    config = load_config(page_folder="My_Page_123456789")
    
    # Option 2: Load by page name (fuzzy match)
    # config = load_config(page_name="My Page")
    
    # Option 3: Load by page ID
    # config = load_config(page_id="123456789")
    
    # Option 4: Load current context (from root .env or last loaded)
    # config = load_config()
    
    if config:
        print(f"Page ID: {config.page_id}")
        print(f"IG User ID: {config.ig_user_id}")
        print(f"App ID: {config.meta_app_id}")
    else:
        print("No config loaded - need to run setup_multi_page.py first")


def example_list_all_pages():
    """List all configured pages"""
    print("\n" + "=" * 60)
    print("EXAMPLE 2: List All Pages")
    print("=" * 60)
    
    pm = get_page_manager()
    pages = pm.list_pages()
    
    if not pages:
        print("No pages configured yet.")
        print("Run setup_multi_page.py with a valid token first.")
        return
    
    for p in pages:
        status = "✅" if p['has_env'] else "❌"
        print(f"  {status} {p['folder']}")
        print(f"      Name: {p['name']} ({p['id']})")
        print(f"      Category: {p['category']}")
        print(f"      Instagram: @{p['ig_username']}")
        print()


def example_work_with_page_data():
    """Work with page-specific data directories"""
    print("\n" + "=" * 60)
    print("EXAMPLE 3: Page-Specific Data Directories")
    print("=" * 60)
    
    pm = get_page_manager()
    pages = pm.list_pages()
    
    if not pages:
        print("No pages configured.")
        return
    
    # Use first page as example
    page_folder = pages[0]['folder']
    
    # Get page-specific data directory
    data_dir = get_data_dir(page_folder)
    print(f"Data directory for {page_folder}:")
    print(f"  {data_dir}")
    
    # Files that would be page-specific:
    scheduled_jobs = data_dir / "scheduled_jobs.json"
    review_state = data_dir / "review_state.json"
    thumbnails = data_dir / "thumbnails"
    
    print(f"  Scheduled jobs: {scheduled_jobs}")
    print(f"  Review state: {review_state}")
    print(f"  Thumbnails: {thumbnails}")


def example_iterate_all_pages():
    """Run same operation for all pages"""
    print("\n" + "=" * 60)
    print("EXAMPLE 4: Iterate All Pages")
    print("=" * 60)
    
    pm = get_page_manager()
    pages = pm.discover_pages()
    
    for page in pages:
        print(f"\nProcessing: {page['page_name']} ({page['page_id']})")
        
        # Load this page's config
        config = pm.load_page(page['folder'])
        if not config:
            print("  ❌ Failed to load config")
            continue
        
        # Get page-specific data dir
        data_dir = pm.get_data_dir(page['folder'])
        
        # Do your work here...
        # e.g., schedule posts, check insights, etc.
        print(f"  ✅ Config loaded: Page={config.page_id}, IG={config.ig_user_id}")
        print(f"  📁 Data dir: {data_dir}")


def example_legacy_compatibility():
    """How to maintain backward compatibility with root .env"""
    print("\n" + "=" * 60)
    print("EXAMPLE 5: Legacy Compatibility")
    print("=" * 60)
    
    pm = get_page_manager()
    
    # Method 1: Switch root .env to a specific page (for old scripts)
    pages = pm.list_pages()
    if pages:
        page_folder = pages[0]['folder']
        print(f"Switching root .env to: {page_folder}")
        pm.switch_to_page(page_folder)
        print("Now legacy scripts reading root .env will use this page")
    
    # Method 2: Load root .env directly (old way)
    from src.utils.page_manager import load_root_config
    config = load_root_config()
    print(f"Root .env config: Page={config.page_id}")


if __name__ == "__main__":
    example_list_all_pages()
    example_basic_usage()
    example_work_with_page_data()
    example_iterate_all_pages()
    example_legacy_compatibility()
    
    print("\n" + "=" * 60)
    print("NEXT STEPS")
    print("=" * 60)
    print("1. Get a valid user token from Facebook Developer Tools")
    print("2. Run: $env:NEW_USER_TOKEN='your_token'; python setup_multi_page.py")
    print("3. Then run this script again to see your pages")
    print("4. Adapt your scripts to use load_config(page_folder=...)")