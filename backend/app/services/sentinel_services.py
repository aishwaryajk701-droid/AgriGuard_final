from fastapi import HTTPException
import os
import requests

def fetch_sentinel_image_bytes(polygon: dict, band_type: str = "true_color"):
    client_id = os.getenv("SENTINEL_HUB_CLIENT_ID")
    client_secret = os.getenv("SENTINEL_HUB_CLIENT_SECRET")
    
    try:
        # 1. Authenticate with OAuth with a strict timeout (10 seconds)
        token_res = requests.post(
            "https://identity.dataspace.copernicus.eu/auth/realms/CDSE/protocol/openid-connect/token",
            data={
                "client_id": client_id,
                "client_secret": client_secret,
                "grant_type": "client_credentials"
            },
            timeout=10  # 10 seconds timeout taaki request hang na ho
        )
        print("DEBUG - Token Response Status:", token_res.status_code)
        print("DEBUG - Token Response Text:", token_res.text)

        if token_res.status_code == 200:
            token_data = token_res.json()
            access_token = token_data.get("access_token")  # Variable name: access_token
        else:
            raise HTTPException(
                status_code=500,
                detail=f"Token error: {token_res.text}"
            )

    except requests.exceptions.RequestException as e:
        raise HTTPException(
            status_code=503,
            detail=f"Copernicus authentication server timed out or is unreachable: {str(e)}"
        )
        
    # 2. Define Evalscripts
    evalscripts = {
        "true_color": """//VERSION=3
            function setup() { return { input: ["B04", "B03", "B02"], output: { bands: 3 } }; }
            function evaluatePixel(sample) { return [2.5 * sample.B04, 2.5 * sample.B03, 2.5 * sample.B02]; }""",
        "ndvi": """//VERSION=3
            function setup() { return { input: ["B04", "B08"], output: { bands: 3 } }; }
            function evaluatePixel(sample) {
                let ndvi = (sample.B08 - sample.B04) / (sample.B08 + sample.B04);
                return ndvi < 0.2 ? [1.0, 0.2, 0.2] : ndvi < 0.5 ? [1.0, 0.9, 0.2] : [0.1, 0.7, 0.2];
            }""",
        "ndwi": """//VERSION=3
            function setup() { return { input: ["B03", "B08"], output: { bands: 3 } }; }
            function evaluatePixel(sample) {
                let ndwi = (sample.B03 - sample.B08) / (sample.B03 + sample.B08);
                return ndwi > 0 ? [0.1, 0.3, 0.9] : [0.9, 0.9, 0.9];
            }""",
        "sar_composite": """//VERSION=3
            function setup() { return { input: ["B04", "B03", "B02"], output: { bands: 3 } }; }
            function evaluatePixel(sample) { return [3.0 * sample.B04, 2.0 * sample.B03, 2.5 * sample.B02]; }""",
        "aerosol": """//VERSION=3
            function setup() { return { input: ["B01"], output: { bands: 3 } }; }
            function evaluatePixel(sample) { return [sample.B01 * 5, sample.B01 * 3, sample.B01 * 2]; }"""
    }
    
    script = evalscripts.get(band_type, evalscripts["true_color"])
    
    # 3. Call Process API payload
    payload = {
        "input": {
            "bounds": {"geometry": polygon},
            "data": [{"type": "sentinel-2-l2a", "dataFilter": {"maxCloudCoverage": 30}}]
        },
        "output": {
            "width": 512,
            "height": 512,
            "responses": [{"identifier": "default", "format": {"type": "image/png"}}]
        },
        "evalscript": script
    }
    
    headers = {
        "Authorization": f"Bearer {access_token}",
        "Content-Type": "application/json"
    }
    
    process_api_url = "https://sh.dataspace.copernicus.eu/api/v1/process"
    
    print(">>> CHECKING FINAL URL:", process_api_url)
    
    img_res = requests.post(
        process_api_url, 
        json=payload, 
        headers=headers, 
        timeout=30
    )
    
    print(">>> RESPONSE STATUS:", img_res.status_code)
    print(">>> RESPONSE TEXT:", img_res.text)
    
    if img_res.status_code == 200:
        os.makedirs("./uploads", exist_ok=True)
        filename = f"sentinel_{band_type}.png"
        file_path = f"./uploads/{filename}"
        with open(file_path, "wb") as f:
            f.write(img_res.content)
        return f"/uploads/{filename}"
        
    # ✅ Error message ko single line mein rakho taaki syntax error na aaye
    raise Exception(f"Sentinel Hub Process API error: {img_res.status_code} - {img_res.text}")