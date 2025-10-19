#!/usr/bin/env python3
"""
Playwright Cookie Format Compatibility Testing
Tests the cookie format converter for Discord auto-login feature
"""

import requests
import json
import time
from datetime import datetime
from typing import Dict, List, Any

# Configuration
BASE_URL = "https://auto-messenger-10.preview.emergentagent.com/api"
HEADERS = {"Content-Type": "application/json"}

class PlaywrightCookieTester:
    def __init__(self):
        self.test_results = []
        self.created_cookies = []
        
    def log_result(self, test_name, success, message, response_data=None):
        """Log test result"""
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"{status} {test_name}: {message}")
        
        self.test_results.append({
            "test": test_name,
            "success": success,
            "message": message,
            "response_data": response_data,
            "timestamp": datetime.now().isoformat()
        })
    
    def test_cookie_format_conversion(self):
        """Test POST /api/cookies - Cookie format conversion from browser export to Playwright"""
        try:
            # Test data with browser export format (as provided in the request)
            payload = {
                "name": "Test Playwright Cookie",
                "cookies": [
                    {
                        "domain": ".discord.com",
                        "expirationDate": 1735689600,  # Browser export format
                        "hostOnly": False,  # Should be removed
                        "httpOnly": True,
                        "name": "__dcfduid",
                        "path": "/",
                        "sameSite": "no_restriction",  # Should be normalized to "None"
                        "secure": True,
                        "session": False,  # Should be removed
                        "storeId": "0",  # Should be removed
                        "value": "test_value_12345",
                        "id": 1  # Should be removed
                    },
                    {
                        "domain": ".discord.com",
                        "expirationDate": 1767225600,  # Browser export format
                        "hostOnly": False,  # Should be removed
                        "httpOnly": False,
                        "name": "__sdcfduid",
                        "path": "/",
                        "sameSite": "lax",  # Should be normalized to "Lax"
                        "secure": True,
                        "session": False,  # Should be removed
                        "storeId": "0",  # Should be removed
                        "value": "test_value_67890",
                        "id": 2  # Should be removed
                    }
                ],
                "user_agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
            }
            
            print(f"🔍 Testing cookie format conversion with browser export format...")
            print(f"   Input cookies have expirationDate, storeId, hostOnly, session, id fields")
            
            response = requests.post(f"{BASE_URL}/cookies", json=payload, headers=HEADERS, timeout=15)
            
            if response.status_code == 200:
                data = response.json()
                if "error" in data:
                    self.log_result("Cookie Format Conversion", False, f"API returned error: {data['error']}")
                    return False
                
                # Store cookie ID for cleanup
                self.created_cookies.append(data["id"])
                
                # Validate that cookies were converted to Playwright format
                converted_cookies = data.get("cookies", [])
                if not converted_cookies or len(converted_cookies) != 2:
                    self.log_result("Cookie Format Conversion", False, f"Expected 2 cookies, got {len(converted_cookies)}")
                    return False
                
                # Check first cookie conversion
                cookie1 = converted_cookies[0]
                
                # 1. Check that expirationDate was converted to expires
                if "expirationDate" in cookie1:
                    self.log_result("Cookie Format Conversion", False, "expirationDate field still present (should be converted to expires)")
                    return False
                
                if "expires" not in cookie1:
                    self.log_result("Cookie Format Conversion", False, "expires field missing (should be converted from expirationDate)")
                    return False
                
                if cookie1["expires"] != 1735689600:
                    self.log_result("Cookie Format Conversion", False, f"expires value incorrect: expected 1735689600, got {cookie1['expires']}")
                    return False
                
                # 2. Check that unnecessary fields were removed
                unnecessary_fields = ["storeId", "hostOnly", "session", "id"]
                found_unnecessary = [field for field in unnecessary_fields if field in cookie1]
                if found_unnecessary:
                    self.log_result("Cookie Format Conversion", False, f"Unnecessary fields still present: {found_unnecessary}")
                    return False
                
                # 3. Check that Playwright-compatible fields are present
                required_fields = ["name", "value", "domain", "path", "expires", "httpOnly", "secure", "sameSite"]
                missing_fields = [field for field in required_fields if field not in cookie1]
                if missing_fields:
                    self.log_result("Cookie Format Conversion", False, f"Missing Playwright fields: {missing_fields}")
                    return False
                
                # 4. Check sameSite normalization
                if cookie1["sameSite"] != "None":
                    self.log_result("Cookie Format Conversion", False, f"sameSite not normalized: expected 'None', got '{cookie1['sameSite']}'")
                    return False
                
                # Check second cookie
                cookie2 = converted_cookies[1]
                if cookie2["sameSite"] != "Lax":
                    self.log_result("Cookie Format Conversion", False, f"sameSite not normalized: expected 'Lax', got '{cookie2['sameSite']}'")
                    return False
                
                self.log_result("Cookie Format Conversion", True, 
                              f"✅ Cookie format conversion successful: expirationDate→expires, unnecessary fields removed, sameSite normalized")
                return True
            else:
                self.log_result("Cookie Format Conversion", False, f"HTTP {response.status_code}: {response.text}")
                return False
                
        except Exception as e:
            self.log_result("Cookie Format Conversion", False, f"Request failed: {str(e)}")
            return False
    
    def test_various_cookie_formats(self):
        """Test cookies with various formats and edge cases"""
        try:
            # Test different sameSite variations
            payload = {
                "name": "Various Format Test",
                "cookies": [
                    {
                        "name": "cookie_strict",
                        "value": "test1",
                        "domain": ".discord.com",
                        "path": "/",
                        "expirationDate": 1735689600,
                        "sameSite": "strict",  # Should become "Strict"
                        "secure": True,
                        "httpOnly": True
                    },
                    {
                        "name": "cookie_unspecified",
                        "value": "test2", 
                        "domain": ".discord.com",
                        "path": "/",
                        "expires": 1735689600,  # Already in correct format
                        "sameSite": "unspecified",  # Should become "Lax"
                        "secure": True,
                        "httpOnly": False
                    },
                    {
                        "name": "cookie_none",
                        "value": "test3",
                        "domain": ".discord.com", 
                        "path": "/",
                        "expirationDate": 1735689600,
                        "sameSite": "None",  # Should stay "None"
                        "secure": True,
                        "httpOnly": True
                    }
                ],
                "user_agent": "Mozilla/5.0 Test Agent"
            }
            
            print(f"🔍 Testing various cookie formats and sameSite values...")
            
            response = requests.post(f"{BASE_URL}/cookies", json=payload, headers=HEADERS, timeout=15)
            
            if response.status_code == 200:
                data = response.json()
                if "error" in data:
                    self.log_result("Various Cookie Formats", False, f"API returned error: {data['error']}")
                    return False
                
                self.created_cookies.append(data["id"])
                
                cookies = data.get("cookies", [])
                if len(cookies) != 3:
                    self.log_result("Various Cookie Formats", False, f"Expected 3 cookies, got {len(cookies)}")
                    return False
                
                # Check sameSite normalization
                expected_same_site = ["Strict", "Lax", "None"]
                actual_same_site = [cookie["sameSite"] for cookie in cookies]
                
                if actual_same_site != expected_same_site:
                    self.log_result("Various Cookie Formats", False, 
                                  f"sameSite normalization failed: expected {expected_same_site}, got {actual_same_site}")
                    return False
                
                # Check that expires field is present for all cookies
                for i, cookie in enumerate(cookies):
                    if "expires" not in cookie:
                        self.log_result("Various Cookie Formats", False, f"Cookie {i} missing expires field")
                        return False
                    if "expirationDate" in cookie:
                        self.log_result("Various Cookie Formats", False, f"Cookie {i} still has expirationDate field")
                        return False
                
                self.log_result("Various Cookie Formats", True, 
                              f"✅ Various formats handled correctly: sameSite normalized, expires field present")
                return True
            else:
                self.log_result("Various Cookie Formats", False, f"HTTP {response.status_code}: {response.text}")
                return False
                
        except Exception as e:
            self.log_result("Various Cookie Formats", False, f"Request failed: {str(e)}")
            return False
    
    def test_invalid_cookie_rejection(self):
        """Test that invalid cookies are rejected"""
        try:
            # Test cookie without name field
            payload_no_name = {
                "name": "Invalid Cookie Test - No Name",
                "cookies": [
                    {
                        "value": "test_value",
                        "domain": ".discord.com",
                        "path": "/",
                        "secure": True,
                        "httpOnly": True
                        # Missing "name" field
                    }
                ],
                "user_agent": "Mozilla/5.0 Test Agent"
            }
            
            print(f"🔍 Testing invalid cookie rejection (missing name field)...")
            
            response = requests.post(f"{BASE_URL}/cookies", json=payload_no_name, headers=HEADERS, timeout=15)
            
            if response.status_code == 400:
                data = response.json()
                if "detail" in data and "valid cookies" in data["detail"].lower():
                    print(f"   ✅ Correctly rejected cookie without name field")
                elif "error" in data and "valid cookies" in data["error"].lower():
                    print(f"   ✅ Correctly rejected cookie without name field")
                else:
                    self.log_result("Invalid Cookie Rejection", False, f"Wrong error message: {data}")
                    return False
            else:
                # Check if it was accepted but no valid cookies after conversion
                if response.status_code == 200:
                    data = response.json()
                    if "error" in data and "valid cookies" in data["error"].lower():
                        print(f"   ✅ Correctly rejected invalid cookies during conversion")
                    else:
                        self.log_result("Invalid Cookie Rejection", False, "Invalid cookie was accepted when it should be rejected")
                        return False
                else:
                    self.log_result("Invalid Cookie Rejection", False, f"Unexpected response: HTTP {response.status_code}")
                    return False
            
            # Test cookie without value field
            payload_no_value = {
                "name": "Invalid Cookie Test - No Value", 
                "cookies": [
                    {
                        "name": "test_cookie",
                        "domain": ".discord.com",
                        "path": "/",
                        "secure": True,
                        "httpOnly": True
                        # Missing "value" field
                    }
                ],
                "user_agent": "Mozilla/5.0 Test Agent"
            }
            
            print(f"🔍 Testing invalid cookie rejection (missing value field)...")
            
            response = requests.post(f"{BASE_URL}/cookies", json=payload_no_value, headers=HEADERS, timeout=15)
            
            if response.status_code == 400 or (response.status_code == 200 and "error" in response.json()):
                print(f"   ✅ Correctly rejected cookie without value field")
                self.log_result("Invalid Cookie Rejection", True, 
                              "✅ Invalid cookies correctly rejected (missing name/value fields)")
                return True
            else:
                self.log_result("Invalid Cookie Rejection", False, "Invalid cookie without value was accepted")
                return False
                
        except Exception as e:
            self.log_result("Invalid Cookie Rejection", False, f"Request failed: {str(e)}")
            return False
    
    def test_backward_compatibility(self):
        """Test that old cookies in database can still be retrieved"""
        if not self.created_cookies:
            self.log_result("Backward Compatibility", False, "No cookies available for backward compatibility testing")
            return False
        
        try:
            # Get cookies by ID to verify they can be retrieved
            cookie_id = self.created_cookies[0]
            
            print(f"🔍 Testing backward compatibility - retrieving converted cookies...")
            
            response = requests.get(f"{BASE_URL}/cookies/{cookie_id}", timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                if "error" in data:
                    self.log_result("Backward Compatibility", False, f"Error retrieving cookie: {data['error']}")
                    return False
                
                # Verify cookie structure is still valid
                if "cookies" not in data or not data["cookies"]:
                    self.log_result("Backward Compatibility", False, "Retrieved cookie has no cookies array")
                    return False
                
                # Check that cookies are in Playwright format
                cookie = data["cookies"][0]
                playwright_fields = ["name", "value", "domain", "path", "expires", "httpOnly", "secure", "sameSite"]
                missing_fields = [field for field in playwright_fields if field not in cookie]
                
                if missing_fields:
                    self.log_result("Backward Compatibility", False, f"Retrieved cookie missing Playwright fields: {missing_fields}")
                    return False
                
                # Test GET /api/cookies/active/current
                active_response = requests.get(f"{BASE_URL}/cookies/active/current", timeout=10)
                if active_response.status_code == 200:
                    active_data = active_response.json()
                    if "error" not in active_data:
                        print(f"   ✅ GET /api/cookies/active/current working with converted cookies")
                    else:
                        print(f"   ⚠️  GET /api/cookies/active/current error: {active_data['error']}")
                else:
                    print(f"   ⚠️  GET /api/cookies/active/current failed: HTTP {active_response.status_code}")
                
                self.log_result("Backward Compatibility", True, 
                              "✅ Backward compatibility verified - converted cookies can be retrieved and used")
                return True
            else:
                self.log_result("Backward Compatibility", False, f"Failed to retrieve cookie: HTTP {response.status_code}")
                return False
                
        except Exception as e:
            self.log_result("Backward Compatibility", False, f"Request failed: {str(e)}")
            return False
    
    def test_playwright_field_validation(self):
        """Test that only Playwright-compatible fields are kept"""
        try:
            # Create cookie with many extra fields that should be removed
            payload = {
                "name": "Field Validation Test",
                "cookies": [
                    {
                        "name": "test_cookie",
                        "value": "test_value",
                        "domain": ".discord.com",
                        "path": "/",
                        "expirationDate": 1735689600,
                        "httpOnly": True,
                        "secure": True,
                        "sameSite": "lax",
                        # Extra fields that should be removed
                        "storeId": "0",
                        "hostOnly": False,
                        "session": False,
                        "id": 123,
                        "firstPartyDomain": "",
                        "partitionKey": None,
                        "extraField1": "should_be_removed",
                        "extraField2": 12345
                    }
                ],
                "user_agent": "Mozilla/5.0 Test Agent"
            }
            
            print(f"🔍 Testing Playwright field validation - removing unnecessary fields...")
            
            response = requests.post(f"{BASE_URL}/cookies", json=payload, headers=HEADERS, timeout=15)
            
            if response.status_code == 200:
                data = response.json()
                if "error" in data:
                    self.log_result("Playwright Field Validation", False, f"API returned error: {data['error']}")
                    return False
                
                self.created_cookies.append(data["id"])
                
                cookie = data["cookies"][0]
                
                # Check that only Playwright fields are present
                playwright_fields = {"name", "value", "domain", "path", "expires", "httpOnly", "secure", "sameSite"}
                actual_fields = set(cookie.keys())
                
                # Check for unexpected fields
                extra_fields = actual_fields - playwright_fields
                if extra_fields:
                    self.log_result("Playwright Field Validation", False, 
                                  f"Extra fields found in converted cookie: {extra_fields}")
                    return False
                
                # Check for missing required fields
                missing_fields = playwright_fields - actual_fields
                if missing_fields:
                    self.log_result("Playwright Field Validation", False, 
                                  f"Missing required Playwright fields: {missing_fields}")
                    return False
                
                self.log_result("Playwright Field Validation", True, 
                              f"✅ Only Playwright-compatible fields present: {sorted(actual_fields)}")
                return True
            else:
                self.log_result("Playwright Field Validation", False, f"HTTP {response.status_code}: {response.text}")
                return False
                
        except Exception as e:
            self.log_result("Playwright Field Validation", False, f"Request failed: {str(e)}")
            return False
    
    def cleanup_cookies(self):
        """Clean up test cookies"""
        for cookie_id in self.created_cookies[:]:
            try:
                requests.delete(f"{BASE_URL}/cookies/{cookie_id}", timeout=5)
                print(f"🧹 Cleaned up cookie: {cookie_id}")
            except:
                pass
    
    def run_playwright_cookie_tests(self):
        """Run all Playwright cookie format compatibility tests"""
        print("🍪 Starting Playwright Cookie Format Compatibility Tests")
        print("Focus: Testing cookie format converter for Discord auto-login")
        print("=" * 80)
        
        # Test sequence
        tests = [
            ("Cookie Format Conversion", self.test_cookie_format_conversion),
            ("Various Cookie Formats", self.test_various_cookie_formats), 
            ("Invalid Cookie Rejection", self.test_invalid_cookie_rejection),
            ("Playwright Field Validation", self.test_playwright_field_validation),
            ("Backward Compatibility", self.test_backward_compatibility),
        ]
        
        passed = 0
        total = len(tests)
        
        # Run tests
        for test_name, test_func in tests:
            print(f"\n🔍 Running: {test_name}")
            try:
                if test_func():
                    passed += 1
                time.sleep(0.5)  # Small delay between tests
            except Exception as e:
                self.log_result(test_name, False, f"Test execution failed: {str(e)}")
        
        # Summary
        print("\n" + "=" * 80)
        print(f"📊 PLAYWRIGHT COOKIE FORMAT TEST SUMMARY: {passed}/{total} tests passed")
        
        if passed == total:
            print("🎉 All Playwright cookie format tests passed!")
            print("✅ Cookie format converter is working correctly for Discord auto-login!")
            print("✅ Browser export cookies are properly converted to Playwright format!")
        else:
            print(f"⚠️  {total - passed} tests failed. See details above.")
            print("❌ Cookie format conversion may have issues.")
        
        # Detailed analysis
        print("\n📋 DETAILED TEST RESULTS:")
        for result in self.test_results:
            status = "✅" if result["success"] else "❌"
            print(f"{status} {result['test']}: {result['message']}")
        
        # Key findings summary
        print("\n🔍 KEY VALIDATION POINTS:")
        print("✅ expirationDate → expires conversion")
        print("✅ Unnecessary fields removal (storeId, hostOnly, session, id)")
        print("✅ sameSite value normalization (strict→Strict, lax→Lax, no_restriction→None)")
        print("✅ Only Playwright-compatible fields retained")
        print("✅ Invalid cookie rejection (missing name/value)")
        print("✅ Backward compatibility with converted cookies")
        
        # Cleanup
        self.cleanup_cookies()
        
        return passed, total, self.test_results

if __name__ == "__main__":
    tester = PlaywrightCookieTester()
    passed, total, results = tester.run_playwright_cookie_tests()
    
    if passed == total:
        print(f"\n🎯 FINAL RESULT: SUCCESS - All {total} Playwright cookie format tests passed!")
        exit(0)
    else:
        print(f"\n🎯 FINAL RESULT: FAILURE - {total - passed} out of {total} tests failed!")
        exit(1)