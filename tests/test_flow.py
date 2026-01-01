import os
import sys
import asyncio
from unittest.mock import MagicMock

# Mock dependencies before importing app modules
sys.modules['aiogram'] = MagicMock()
sys.modules['aiogram.types'] = MagicMock()
sys.modules['aiogram.filters'] = MagicMock()
sys.modules['aiohttp'] = MagicMock()

# Now we can import the modules
import app.storage
# We need to import stream_utils, but since it imports aiohttp (which we mocked), it should work.
from app.stream_utils import parse_range_header

async def test_storage_expiry():
    print("Testing Storage Expiry...")
    s = app.storage.TokenStorage(ttl_seconds=1)
    s.set("token1", "data")
    assert s.get("token1") == "data"

    await asyncio.sleep(1.1)
    assert s.get("token1") is None
    print("Storage Expiry Passed.")

def test_range_parser():
    print("Testing Range Parser...")
    # Full file
    start, end, length = parse_range_header(None, 100)
    assert (start, end, length) == (0, 99, 100)

    # Bytes=0-
    start, end, length = parse_range_header("bytes=0-", 100)
    assert (start, end, length) == (0, 99, 100)

    # Bytes=10-50
    start, end, length = parse_range_header("bytes=10-50", 100)
    assert (start, end, length) == (10, 50, 41)

    # Bytes=90- (tail)
    start, end, length = parse_range_header("bytes=90-", 100)
    assert (start, end, length) == (90, 99, 10)

    print("Range Parser Passed.")

async def main():
    await test_storage_expiry()
    test_range_parser()
    print("All tests passed.")

if __name__ == "__main__":
    asyncio.run(main())
