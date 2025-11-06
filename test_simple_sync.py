#!/usr/bin/env python3
"""Simplest possible test - synchronous API call."""

import requests
import os
from dotenv import load_dotenv

load_dotenv()

api_key = os.getenv('BING_API_KEY')
print(f"API Key: {api_key[:10]}...")

url = "https://www.searchapi.io/api/v1/search"
params = {
    'engine': 'bing_images',
    'q': 'Tbilisi architecture',
    'api_key': api_key,
    'num': 3,
    'size': 'large',
    'min_size': '1920x1080'
}

print("\nMaking request...")
response = requests.get(url, params=params, timeout=30)

print(f"Status: {response.status_code}")

if response.status_code == 200:
    data = response.json()
    images = data.get('images', [])
    print(f"✓ Found {len(images)} images\n")

    for i, img in enumerate(images, 1):
        original = img.get('original', {})
        print(f"{i}. {img.get('title', '')[:50]}")
        print(f"   {original.get('width')} x {original.get('height')}")
        print(f"   {original.get('link', '')[:60]}...\n")
else:
    print(f"Error: {response.text[:200]}")
