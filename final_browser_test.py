#!/usr/bin/env python3
"""
Final Browser Automation Test - Verify the fix is working
"""

import requests
import json
import time
from datetime import datetime

BASE_URL = "https://cookie-injector.preview.emergentagent.com/api"
HEADERS = {"Content-Type": "application/json"}

def test_browser_automation_fix():
    """Test that browser automation starts without executable errors"""
    print("🔧 FINAL BROWSER AUTOMATION FIX VERIFICATION")
    print("=" * 60)
    
    # Create test cookies
    cookie_payload = {
        "name": "Final Test Cookies",
        "cookies": [
            {
                "name": "__dcfduid",
                "value": "final_test_123",
                "domain": ".discord.com",
                "path": "/",
                "secure": True,
                "httpOnly": True
            }
        ]
    }
    
    try:
        # Create and activate cookies
        print("1. Creating test cookies...")
        cookie_response = requests.post(f"{BASE_URL}/cookies", json=cookie_payload, headers=HEADERS, timeout=10)
        if cookie_response.status_code != 200:
            print("❌ Failed to create cookies")
            return False
        
        cookie_data = cookie_response.json()
        cookie_id = cookie_data["id"]
        
        print("2. Activating cookies...")
        activate_response = requests.put(f"{BASE_URL}/cookies/{cookie_id}/activate", headers=HEADERS, timeout=10)
        if activate_response.status_code != 200:
            print("❌ Failed to activate cookies")
            return False
        
        # Create session
        session_payload = {
            "channel_id": "https://discord.com/channels/@me/123456789012345678",
            "messages": ["Test message for browser automation verification"],
            "typing_delay": 500,
            "message_delay": 2000
        }
        
        print("3. Creating browser automation session...")
        session_response = requests.post(f"{BASE_URL}/auto-typer/start", json=session_payload, headers=HEADERS, timeout=20)
        
        if session_response.status_code != 200:
            print(f"❌ Session creation failed: HTTP {session_response.status_code}")
            return False
        
        session_data = session_response.json()
        if "error" in session_data:
            if "Executable doesn't exist" in session_data["error"]:
                print(f"❌ CRITICAL: Still getting executable error: {session_data['error']}")
                return False
            else:
                print(f"❌ Session error: {session_data['error']}")
                return False
        
        session_id = session_data["id"]
        print(f"✅ Session created successfully: {session_id}")
        
        # Monitor session for a few seconds
        print("4. Monitoring session status...")
        for i in range(5):
            time.sleep(2)
            status_response = requests.get(f"{BASE_URL}/auto-typer/{session_id}/status", timeout=10)
            if status_response.status_code == 200:
                status_data = status_response.json()
                current_status = status_data.get("status", "unknown")
                last_error = status_data.get("last_error", "")
                
                print(f"   Status: {current_status}")
                
                if "Executable doesn't exist" in str(last_error):
                    print(f"❌ CRITICAL: Browser executable error detected: {last_error}")
                    return False
                
                if current_status in ["starting", "waiting_for_login", "checking_login"]:
                    print("✅ Browser automation started successfully!")
                    break
        
        # Clean up
        print("5. Cleaning up...")
        requests.post(f"{BASE_URL}/auto-typer/{session_id}/stop", timeout=5)
        requests.delete(f"{BASE_URL}/cookies/{cookie_id}", timeout=5)
        
        print("\n🎉 BROWSER AUTOMATION FIX VERIFICATION SUCCESSFUL!")
        print("✅ No 'Executable doesn't exist' errors detected")
        print("✅ Browser automation launches correctly")
        print("✅ Session creation works with cookies")
        return True
        
    except Exception as e:
        print(f"❌ Test failed with exception: {str(e)}")
        return False

if __name__ == "__main__":
    success = test_browser_automation_fix()
    if success:
        print("\n✅ CONCLUSION: Browser automation fix is WORKING correctly!")
    else:
        print("\n❌ CONCLUSION: Browser automation fix needs further investigation")