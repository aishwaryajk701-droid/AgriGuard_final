import urllib.request
import urllib.parse
import json

def test_textbelt():
    print("Testing Textbelt...")
    try:
        data = urllib.parse.urlencode({
            'phone': '+918277670758',
            'message': 'Your AgriGuard Test OTP is 123456',
            'key': 'textbelt',
        }).encode('utf-8')
        
        req = urllib.request.Request("https://textbelt.com/text", data=data)
        with urllib.request.urlopen(req) as resp:
            print("SUCCESS:", resp.read().decode())
    except Exception as e:
        print("FAILED:", e)

test_textbelt()
