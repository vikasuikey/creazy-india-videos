#!/usr/bin/env python3
"""
Page Switcher for App 2406630480151845 (Creazy India)
"""
import os
import sys
import shutil
import json
from pathlib import Path

BASE_DIR = Path(r"D:\Claude\facebook\Creazy India")
PAGES_DIR = BASE_DIR / "pages"

def list_pages():
    if not PAGES_DIR.exists():
        print("No pages directory found.")
        return []
    
    pages = []
    for item in PAGES_DIR.iterdir():
        if item.is_dir():
            config_file = item / "config.json"
            env_file = item / ".env"
            if config_file.exists():
                with open(config_file) as f:
                    config = json.load(f)
                pages.append({
                    "folder": item.name,
                    "name": config.get("page_name", "Unknown"),
                    "id": config.get("page_id", "Unknown"),
                    "category": config.get("page_category", "N/A"),
                    "ig_username": config.get("ig_username", "N/A"),
                    "has_env": env_file.exists()
                })
    return pages

def switch_page(page_folder_name):
    page_dir = PAGES_DIR / page_folder_name
    if not page_dir.exists():
        print(f"Page folder not found: {page_folder_name}")
        return False
    
    env_file = page_dir / ".env"
    if not env_file.exists():
        print(f"No .env found in {page_folder_name}")
        return False
    
    root_env = BASE_DIR / ".env"
    shutil.copy2(env_file, root_env)
    print(f"✅ Switched to page: {page_folder_name}")
    print(f"   Copied {env_file} -> {root_env}")
    return True

def show_current():
    root_env = BASE_DIR / ".env"
    if not root_env.exists():
        print("No root .env found")
        return
    
    from dotenv import load_dotenv
    load_dotenv(root_env)
    
    page_name = os.getenv('PAGE_NAME', 'Unknown')
    page_id = os.getenv('PAGE_ID', 'Unknown')
    ig_user = os.getenv('IG_USERNAME', 'N/A')
    
    print(f"Current page: {page_name} ({page_id})")
    print(f"Instagram: @{ig_user}")

def main():
    if len(sys.argv) < 2:
        print("Page Switcher - App 2406630480151845")
        print("=" * 40)
        print()
        print("Usage:")
        print("  python switch_page.py list          - List all pages")
        print("  python switch_page.py current       - Show current page")
        print("  python switch_page.py <folder_name> - Switch to page")
        print()
        
        pages = list_pages()
        if pages:
            print("Available pages:")
            for p in pages:
                status = "✅" if p['has_env'] else "❌"
                print(f"  {status} {p['folder']}")
                print(f"      {p['name']} ({p['id']})")
                print(f"      Category: {p['category']} | IG: @{p['ig_username']}")
        return
    
    cmd = sys.argv[1]
    
    if cmd == "list":
        pages = list_pages()
        if not pages:
            print("No pages found.")
        else:
            print("Available pages:")
            for p in pages:
                status = "✅" if p['has_env'] else "❌"
                print(f"  {status} {p['folder']}")
                print(f"      {p['name']} ({p['id']})")
                print(f"      Category: {p['category']} | IG: @{p['ig_username']}")
    
    elif cmd == "current":
        show_current()
    
    else:
        switch_page(cmd)

if __name__ == "__main__":
    main()
