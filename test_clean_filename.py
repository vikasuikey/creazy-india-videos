#!/usr/bin/env python3
"""
Test the filename cleaning function
"""
import re

def clean_filename(filename):
    """Remove numeric suffixes like _1938214 from filename but keep identifier"""
    # Remove .mp4 extension
    cleaned = filename.replace('.mp4', '')
    # Replace underscore before 6-8 digits with space (Taegan_Hyland_1938214 -> Taegan Hyland 1938214)
    cleaned = re.sub(r'_(\d{6,8})$', r' \1', cleaned)
    # Replace remaining underscores with spaces
    cleaned = cleaned.replace('_', ' ')
    return cleaned.strip()

# Test with all videos
test_files = [
    "Taegan_Hyland_1938214.mp4",
    "Taegan_Hyland_1950227.mp4",
    "Taegan_Hyland_1952004.mp4",
    "Taegan_Hyland_1952006.mp4",
    "Taegan_Hyland_1952007.mp4",
    "Taegan_Hyland_2006368.mp4",
    "Taegan_Hyland_2006691.mp4",
    "Taegan_Hyland_2141262.mp4",
    "Taegan_Hyland_2280770.mp4",
    "Taegan_Hyland_2336793.mp4",
    "Taegan_Hyland_2358926.mp4",
]

print("Filename Cleaning Test:")
print("="*60)
for f in test_files:
    cleaned = clean_filename(f)
    print(f"  {f} -> {cleaned}")

print("\nCaption Examples:")
print("="*60)
for f in test_files[:3]:
    cleaned = clean_filename(f)
    caption = f"""{cleaned}

Amazing content! 💪

#CreazyIndia #Fitness #Reels #Viral #Workout"""
    print(f"\n--- {f} ---")
    print(caption)