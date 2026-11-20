import os
import requests
from dotenv import load_dotenv

load_dotenv(override=True) # override=True purane cache ko hata kar fresh .env load karega

client_id = os.getenv("SENTINEL_HUB_CLIENT_ID")
client_secret = os.getenv("SENTINEL_HUB_CLIENT_SECRET")

print("Checking Copernicus Credentials...")
print("ID:", client_id)
print("Secret:", client_secret)

# Copernicus Data Space Ecosystem (CDSE) Token URL
token_url = "https://identity.dataspace.copernicus.eu/auth/realms/CDSE/protocol/openid-connect/token"

token_res = requests.post(
    token_url,
    data={
        "client_id": client_id,
        "client_secret": client_secret,
        "grant_type": "client_credentials"
    }
)

print("Status Code:", token_res.status_code)
if token_res.status_code == 200:
    print("✅ SUCCESS! Copernicus Sentinel Hub Token Generated!")
else:
    print("❌ Response Text:", token_res.text)