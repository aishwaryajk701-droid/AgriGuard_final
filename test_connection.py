import pystac_client
import planetary_computer
import requests

def verify_stac_connection():
    print("Testing connection to Microsoft Planetary Computer STAC API...")
    
    # 1. Test STAC Catalog Connection
    try:
        catalog = pystac_client.Client.open(
            "https://planetarycomputer.microsoft.com/api/stac/v1",
            modifier=planetary_computer.sign_inplace
        )
        print("[SUCCESS] Connected to Planetary Computer STAC endpoint.")
    except Exception as e:
        print(f"[FAIL] Could not connect to STAC catalog: {e}")
        return

    # 2. Test Sentinel-1 Search Query (Using coordinates for a sample field region)
    try:
        # Bounding box format: [min_lon, min_lat, max_lon, max_lat]
        sample_bbox = [74.5, 15.8, 74.6, 15.9] 
        
        search = catalog.search(
            collections=["sentinel-1-rtc"],
            bbox=sample_bbox,
            datetime="2026-10-01/2026-11-11",
            max_items=1
        )
        
        items = list(search.items())
        if items:
            item = items[0]
            print(f"[SUCCESS] Successfully retrieved Sentinel-1 item ID: {item.id}")
            print(f"          Acquisition Date: {item.datetime}")
            print(f"          Available Assets: {list(item.assets.keys())}")
        else:
            print("[WARNING] STAC API responded, but no Sentinel-1 items found for the given bounding box/date window.")
            
    except Exception as e:
        print(f"[FAIL] STAC search query failed: {e}")

if __name__ == "__main__":
    verify_stac_connection()