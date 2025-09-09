#!/usr/bin/env python3
"""
Ubuntu-Inspired Image Fetcher

A mindful, practical tool to collect images from the web into Fetched_Images.
- Prompts the user for an image URL
- Creates Fetched_Images if needed
- Downloads with requests (timeout, HTTP errors handled)
- Derives a safe filename (from URL, Content-Type, or content hash)
- Avoids overwriting existing files
- Saves bytes in binary mode
"""

import os
import re
import sys
import hashlib
from urllib.parse import urlparse, unquote
from typing import Optional, Tuple

import requests

FETCH_DIR = "Fetched_Images"
TIMEOUT_SECONDS = 10

MIME_TO_EXT = {
    "image/jpeg": ".jpg",
    "image/jpg": ".jpg",
    "image/png": ".png",
    "image/gif": ".gif",
    "image/webp": ".webp",
    "image/bmp": ".bmp",
    "image/svg+xml": ".svg",
    "image/tiff": ".tiff",
    "image/x-icon": ".ico",
    "image/vnd.microsoft.icon": ".ico",
}

def ensure_directory(path: str) -> None:
    os.makedirs(path, exist_ok=True)

def fetch_url(url: str, timeout: int = TIMEOUT_SECONDS) -> requests.Response:
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/115.0.0.0 Safari/537.36"
        )
    }
    resp = requests.get(url, timeout=timeout, headers=headers)
    resp.raise_for_status()
    return resp

def sanitize_filename(name: str) -> str:
    name = unquote(name)
    name = re.sub(r"[^A-Za-z0-9._-]+", "_", name)
    name = name.strip("._")
    return name or "downloaded_image"

def split_name_ext(name: str) -> Tuple[str, str]:
    stem, ext = os.path.splitext(name)
    return stem, ext.lower()

def parse_content_disposition_filename(header_value: str) -> Optional[str]:
    if not header_value:
        return None
    m = re.search(r'filename\*\s*=\s*[^\'"]*\'\'([^;]+)', header_value, flags=re.IGNORECASE)
    if m:
        return sanitize_filename(m.group(1))
    m = re.search(r'filename\s*=\s*"([^"]+)"', header_value, flags=re.IGNORECASE)
    if m:
        return sanitize_filename(m.group(1))
    m = re.search(r'filename\s*=\s*([^;]+)', header_value, flags=re.IGNORECASE)
    if m:
        return sanitize_filename(m.group(1).strip())
    return None

def infer_ext_from_mime(content_type: str) -> Optional[str]:
    if not content_type:
        return None
    ct = content_type.split(";")[0].strip().lower()
    return MIME_TO_EXT.get(ct)

def derive_filename(
    url: str,
    response: Optional[requests.Response] = None,
    content: Optional[bytes] = None,
    target_dir: str = FETCH_DIR,
) -> str:
    cd_name = None
    if response is not None:
        cd_name = parse_content_disposition_filename(response.headers.get("Content-Disposition", ""))
    parsed = urlparse(url)
    url_basename = sanitize_filename(os.path.basename(parsed.path))
    candidate = cd_name or url_basename
    if not candidate:
        candidate = "downloaded_image"
    stem, ext = split_name_ext(candidate)
    if not ext:
        inferred = None
        if response is not None:
            inferred = infer_ext_from_mime(response.headers.get("Content-Type", ""))
        if not inferred:
            inferred = ".jpg"
        ext = inferred
    if content:
        digest = hashlib.sha256(content).hexdigest()[:8]
        if stem in {"", "downloaded_image", "image", "file"}:
            stem = f"{stem or 'downloaded_image'}_{digest}"
    filename = f"{stem}{ext}".lower()
    filename = sanitize_filename(filename)
    if not filename or filename.startswith("."):
        filename = f"downloaded_image{ext}"
    return filename

def unique_filepath(directory: str, filename: str) -> str:
    base_stem, base_ext = split_name_ext(filename)
    candidate = os.path.join(directory, filename)
    if not os.path.exists(candidate):
        return candidate
    i = 1
    while True:
        new_name = f"{base_stem}_{i}{base_ext}"
        candidate = os.path.join(directory, new_name)
        if not os.path.exists(candidate):
            return candidate
        i += 1

def save_bytes(filepath: str, content: bytes) -> None:
    with open(filepath, "wb") as f:
        f.write(content)

def is_image_response(response: requests.Response) -> bool:
    ct = response.headers.get("Content-Type", "")
    return ct.lower().startswith("image/")

def main() -> None:
    print("Welcome to the Ubuntu Image Fetcher")
    print("A tool for mindfully collecting images from the web\n")

    url = input("Please enter the image URL: ").strip()
    if not url:
        print("✗ Invalid input: URL is empty.")
        sys.exit(1)

    parsed = urlparse(url)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        print("✗ Invalid URL: please provide an http(s) URL.")
        sys.exit(1)

    ensure_directory(FETCH_DIR)

    try:
        response = fetch_url(url, timeout=TIMEOUT_SECONDS)
        if not is_image_response(response):
            ct = response.headers.get("Content-Type", "unknown")
            print(f"✗ The URL did not return an image (Content-Type: {ct}).")
            sys.exit(1)
        content = response.content
        filename = derive_filename(url, response=response, content=content, target_dir=FETCH_DIR)
        filepath = unique_filepath(FETCH_DIR, filename)
        save_bytes(filepath, content)
        print(f"✓ Successfully fetched: {os.path.basename(filepath)}")
        print(f"✓ Image saved to {FETCH_DIR}/{os.path.basename(filepath)}\n")
        print("Connection strengthened. Community enriched.")
    except requests.exceptions.Timeout as e:
        print(f"✗ Connection timeout: {e}")
        sys.exit(1)
    except requests.exceptions.ConnectionError as e:
        print(f"✗ Connection error: {e}")
        sys.exit(1)
    except requests.exceptions.HTTPError as e:
        status = getattr(e.response, "status_code", "unknown")
        reason = getattr(e.response, "reason", str(e))
        print(f"✗ HTTP error {status}: {reason}")
        sys.exit(1)
    except Exception as e:
        print(f"✗ An error occurred: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
    input("Press Enter to exit...")