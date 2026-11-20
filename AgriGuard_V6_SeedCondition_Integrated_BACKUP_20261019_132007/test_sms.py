import os
import urllib.request
import json
from dotenv import load_dotenv

load_dotenv("backend/.env")
key = os.getenv("FAST2SMS_API_KEY")

def test_sms(payload, desc):
    print(f"\nTesting {desc}...")
    try:
        req_data = json.dumps(payload).encode('utf-8')
        req = urllib.request.Request(
            "https://www.fast2sms.com/dev/bulkV2",
            data=req_data,
            headers={
                "authorization": key,
                "Content-Type": "application/json"
            }
        )
        with urllib.request.urlopen(req) as resp:
            print("SUCCESS:", resp.read().decode())
    except urllib.error.HTTPError as e:
        print("FAILED:", e.code, e.read().decode())
    except Exception as e:
        print("FAILED:", e)

# Test 1: v2 OTP route
test_sms({
    "route": "otp",
    "variables_values": "123456",
    "numbers": "8277670758" # The number from the user's screenshot
}, "V2 OTP Route")

# Test 2: v2 Quick route
test_sms({
    "route": "q",
    "message": "Your OTP is 123456",
    "numbers": "8277670758"
}, "V2 Quick Route")
