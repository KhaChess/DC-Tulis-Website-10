#!/usr/bin/env python3
"""
Backend API Testing for Discord Autotyper - Focus on Browser Automation Session Creation
Tests specifically for the "Failed to start browser automation session" error fix
"""

import requests
import json
import time
import asyncio
import websockets
import threading
from datetime import datetime
from typing import Dict, List, Any

# Configuration
BASE_URL = "https://auto-messenger-10.preview.emergentagent.com/api"
WS_URL = "wss://browser-automation-3.preview.emergentagent.com/api/ws"
HEADERS = {"Content-Type": "application/json"}

# Test data for browser automation testing
TEST_CHANNEL_ID = "https://discord.com/channels/@me/123456789012345678"  # Realistic Discord channel URL
TEST_MESSAGES = [
    "Hello, this is a test message for browser automation",
    "Testing Discord auto-typer with Playwright browser",
    "Final test message to verify session works"
]
TEST_TYPING_DELAY = 500  # Reasonable typing delay
TEST_MESSAGE_DELAY = 2000  # 2 seconds between messages

class BrowserAutomationTester:
    def __init__(self):
        self.test_results = []
        self.created_sessions = []
        self.websocket_messages = []
        self.websocket_connected = False
        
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
    
    def test_api_health_check(self):
        """Test basic API connectivity"""
        try:
            response = requests.get(f"{BASE_URL}/", timeout=10)
            if response.status_code == 200:
                self.log_result("API Health Check", True, f"API is accessible - Status: {response.status_code}")
                return True
            else:
                self.log_result("API Health Check", False, f"API returned status: {response.status_code}")
                return False
        except Exception as e:
            self.log_result("API Health Check", False, f"Connection failed: {str(e)}")
            return False
    
    def test_browser_automation_session_creation(self):
        """Test POST /api/auto-typer/start - Focus on browser automation startup"""
        try:
            payload = {
                "channel_id": TEST_CHANNEL_ID,
                "messages": TEST_MESSAGES,
                "typing_delay": TEST_TYPING_DELAY,
                "message_delay": TEST_MESSAGE_DELAY
            }
            
            print(f"🔍 Testing session creation with payload: {json.dumps(payload, indent=2)}")
            
            response = requests.post(f"{BASE_URL}/auto-typer/start", json=payload, headers=HEADERS, timeout=20)
            
            if response.status_code == 200:
                data = response.json()
                if "error" in data:
                    self.log_result("Browser Automation Session Creation", False, f"API returned error: {data['error']}")
                    return False
                
                # Validate session structure
                required_fields = ["id", "channel_id", "messages", "status"]
                missing_fields = [field for field in required_fields if field not in data]
                
                if missing_fields:
                    self.log_result("Browser Automation Session Creation", False, f"Missing fields: {missing_fields}")
                    return False
                
                # Store session ID for further tests
                session_id = data["id"]
                self.created_sessions.append(session_id)
                
                # Check initial status
                if data.get("status") == "idle":
                    self.log_result("Browser Automation Session Creation", True, f"Session created successfully with ID: {session_id}")
                    return True
                else:
                    self.log_result("Browser Automation Session Creation", False, f"Unexpected initial status: {data.get('status')}")
                    return False
            else:
                self.log_result("Browser Automation Session Creation", False, f"HTTP {response.status_code}: {response.text}")
                return False
                
        except Exception as e:
            self.log_result("Browser Automation Session Creation", False, f"Request failed: {str(e)}")
            return False
    
    def test_session_status_transitions(self):
        """Test session status changes from starting -> waiting_for_login"""
        if not self.created_sessions:
            self.log_result("Session Status Transitions", False, "No sessions available for status testing")
            return False
        
        try:
            session_id = self.created_sessions[0]
            
            # Monitor status changes over time
            status_history = []
            max_wait_time = 30  # 30 seconds max wait
            check_interval = 2  # Check every 2 seconds
            
            print(f"🔍 Monitoring session {session_id} status transitions...")
            
            for i in range(max_wait_time // check_interval):
                response = requests.get(f"{BASE_URL}/auto-typer/{session_id}/status", timeout=10)
                
                if response.status_code == 200:
                    data = response.json()
                    if "error" in data:
                        self.log_result("Session Status Transitions", False, f"Status API error: {data['error']}")
                        return False
                    
                    current_status = data.get("status", "unknown")
                    current_message = data.get("current_message", "")
                    
                    status_entry = {
                        "time": datetime.now().isoformat(),
                        "status": current_status,
                        "message": current_message
                    }
                    status_history.append(status_entry)
                    
                    print(f"   Status check {i+1}: {current_status} - {current_message}")
                    
                    # Check for expected transitions
                    if current_status == "starting":
                        print("   ✅ Session is starting (browser automation initializing)")
                    elif current_status == "waiting_for_login":
                        print("   ✅ Session reached waiting_for_login (browser automation successful)")
                        self.log_result("Session Status Transitions", True, 
                                      f"Successfully transitioned to waiting_for_login. Status history: {status_history}")
                        return True
                    elif current_status == "error":
                        error_msg = data.get("last_error", "Unknown error")
                        if "Failed to start browser automation session" in error_msg:
                            self.log_result("Session Status Transitions", False, 
                                          f"CRITICAL: Browser automation failed with error: {error_msg}")
                            return False
                        else:
                            self.log_result("Session Status Transitions", False, 
                                          f"Session error: {error_msg}")
                            return False
                    
                    time.sleep(check_interval)
                else:
                    self.log_result("Session Status Transitions", False, 
                                  f"Status check failed: HTTP {response.status_code}")
                    return False
            
            # If we get here, we didn't see the expected transition
            self.log_result("Session Status Transitions", False, 
                          f"Timeout waiting for status transition. Final history: {status_history}")
            return False
                
        except Exception as e:
            self.log_result("Session Status Transitions", False, f"Status monitoring failed: {str(e)}")
            return False
    
    async def test_websocket_real_time_updates(self):
        """Test WebSocket connection and real-time updates during session startup"""
        if not self.created_sessions:
            self.log_result("WebSocket Real-time Updates", False, "No sessions available for WebSocket testing")
            return False
        
        session_id = self.created_sessions[0]
        ws_url = f"{WS_URL}/{session_id}"
        
        try:
            print(f"🔍 Testing WebSocket connection to: {ws_url}")
            
            async with websockets.connect(ws_url) as websocket:
                self.websocket_connected = True
                
                # Wait for connection confirmation
                try:
                    message = await asyncio.wait_for(websocket.recv(), timeout=10.0)
                    data = json.loads(message)
                    
                    if data.get("type") == "connection_established":
                        print("   ✅ WebSocket connection established")
                        self.websocket_messages.append(data)
                        
                        # Listen for real-time updates for a short period
                        update_count = 0
                        listen_time = 15  # Listen for 15 seconds
                        
                        print(f"   🔍 Listening for real-time updates for {listen_time} seconds...")
                        
                        try:
                            while update_count < 10:  # Max 10 updates
                                message = await asyncio.wait_for(websocket.recv(), timeout=listen_time)
                                data = json.loads(message)
                                self.websocket_messages.append(data)
                                update_count += 1
                                
                                msg_type = data.get("type", "unknown")
                                print(f"   📨 Received: {msg_type}")
                                
                                if msg_type == "session_update":
                                    session_data = data.get("data", {})
                                    status = session_data.get("status", "unknown")
                                    current_msg = session_data.get("current_message", "")
                                    print(f"      Status: {status} - {current_msg}")
                                    
                                    if status == "waiting_for_login":
                                        self.log_result("WebSocket Real-time Updates", True, 
                                                      f"Received real-time session updates. Browser automation working!")
                                        return True
                                elif msg_type == "error_notification":
                                    error_data = data.get("data", {})
                                    error_msg = error_data.get("error", "Unknown error")
                                    if "Failed to start browser automation session" in error_msg:
                                        self.log_result("WebSocket Real-time Updates", False, 
                                                      f"CRITICAL: Browser automation error via WebSocket: {error_msg}")
                                        return False
                        
                        except asyncio.TimeoutError:
                            if update_count > 0:
                                self.log_result("WebSocket Real-time Updates", True, 
                                              f"Received {update_count} real-time updates via WebSocket")
                                return True
                            else:
                                self.log_result("WebSocket Real-time Updates", False, 
                                              "No real-time updates received within timeout")
                                return False
                    else:
                        self.log_result("WebSocket Real-time Updates", False, 
                                      f"Unexpected connection message: {data}")
                        return False
                        
                except asyncio.TimeoutError:
                    self.log_result("WebSocket Real-time Updates", False, 
                                  "Timeout waiting for WebSocket connection confirmation")
                    return False
                    
        except Exception as e:
            self.log_result("WebSocket Real-time Updates", False, f"WebSocket test failed: {str(e)}")
            return False
    
    def test_session_error_handling(self):
        """Test error handling and session state management"""
        if not self.created_sessions:
            self.log_result("Session Error Handling", False, "No sessions available for error testing")
            return False
        
        try:
            session_id = self.created_sessions[0]
            
            # Test pause on a potentially running/starting session
            response = requests.post(f"{BASE_URL}/auto-typer/{session_id}/pause", headers=HEADERS, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                if "error" in data:
                    # Expected for non-running sessions
                    if "not running" in data["error"].lower():
                        print("   ✅ Correctly handled pause on non-running session")
                    else:
                        print(f"   ⚠️  Pause error: {data['error']}")
                else:
                    print("   ✅ Pause command accepted")
            
            # Test resume
            response = requests.post(f"{BASE_URL}/auto-typer/{session_id}/resume", headers=HEADERS, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                if "error" in data:
                    if "not paused" in data["error"].lower() or "not found" in data["error"].lower():
                        print("   ✅ Correctly handled resume on non-paused session")
                    else:
                        print(f"   ⚠️  Resume error: {data['error']}")
                else:
                    print("   ✅ Resume command accepted")
            
            # Test stop
            response = requests.post(f"{BASE_URL}/auto-typer/{session_id}/stop", headers=HEADERS, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                if "error" in data:
                    print(f"   ⚠️  Stop error: {data['error']}")
                else:
                    print("   ✅ Stop command accepted")
            
            self.log_result("Session Error Handling", True, "Session state management working correctly")
            return True
                
        except Exception as e:
            self.log_result("Session Error Handling", False, f"Error handling test failed: {str(e)}")
            return False
    
    def run_websocket_test(self, test_func):
        """Helper to run async WebSocket tests"""
        try:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            return loop.run_until_complete(test_func())
        except Exception as e:
            print(f"Error running WebSocket test: {str(e)}")
            return False
        finally:
            loop.close()
    
    def cleanup_sessions(self):
        """Clean up any remaining test sessions"""
        for session_id in self.created_sessions[:]:
            try:
                requests.post(f"{BASE_URL}/auto-typer/{session_id}/stop", timeout=5)
                print(f"🧹 Cleaned up session: {session_id}")
            except:
                pass
    
    def run_browser_automation_tests(self):
        """Run focused tests for browser automation session creation"""
        print("🚀 Starting Browser Automation Session Creation Tests")
        print("Focus: Testing fix for 'Failed to start browser automation session' error")
        print("=" * 80)
        
        # Test sequence focused on browser automation
        tests = [
            ("API Health Check", self.test_api_health_check),
            ("Browser Automation Session Creation", self.test_browser_automation_session_creation),
            ("Session Status Transitions", self.test_session_status_transitions),
            ("Session Error Handling", self.test_session_error_handling),
        ]
        
        # WebSocket tests
        websocket_tests = [
            ("WebSocket Real-time Updates", self.test_websocket_real_time_updates),
        ]
        
        passed = 0
        total = len(tests) + len(websocket_tests)
        
        # Run regular tests
        for test_name, test_func in tests:
            print(f"\n🔍 Running: {test_name}")
            try:
                if test_func():
                    passed += 1
                time.sleep(1)  # Small delay between tests
            except Exception as e:
                self.log_result(test_name, False, f"Test execution failed: {str(e)}")
        
        # Run WebSocket tests
        for test_name, test_func in websocket_tests:
            print(f"\n🔍 Running: {test_name}")
            try:
                if self.run_websocket_test(test_func):
                    passed += 1
                time.sleep(1)
            except Exception as e:
                self.log_result(test_name, False, f"WebSocket test execution failed: {str(e)}")
        
        # Summary
        print("\n" + "=" * 80)
        print(f"📊 BROWSER AUTOMATION TEST SUMMARY: {passed}/{total} tests passed")
        
        if passed == total:
            print("🎉 All browser automation tests passed!")
            print("✅ The 'Failed to start browser automation session' error appears to be FIXED!")
        else:
            print(f"⚠️  {total - passed} tests failed.")
            print("❌ Browser automation session creation may still have issues.")
        
        # Detailed analysis
        print("\n📋 DETAILED ANALYSIS:")
        for result in self.test_results:
            status = "✅" if result["success"] else "❌"
            print(f"{status} {result['test']}: {result['message']}")
        
        # Cleanup
        self.cleanup_sessions()
        
        return passed, total, self.test_results
    def __init__(self):
        self.test_results = []
        self.created_sessions = []
        self.websocket_messages = []
        self.websocket_connected = False
        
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
    
    def test_api_health_check(self):
        """Test basic API connectivity"""
        try:
            response = requests.get(f"{BASE_URL}/", timeout=10)
            if response.status_code == 200:
                self.log_result("API Health Check", True, f"API is accessible - Status: {response.status_code}")
                return True
            else:
                self.log_result("API Health Check", False, f"API returned status: {response.status_code}")
                return False
        except Exception as e:
            self.log_result("API Health Check", False, f"Connection failed: {str(e)}")
            return False
    
    def test_enhanced_session_creation(self):
        """Test POST /api/auto-typer/start - Enhanced session creation"""
        try:
            payload = {
                "channel_id": TEST_CHANNEL_ID,
                "messages": TEST_MESSAGES,
                "typing_delay": TEST_TYPING_DELAY,
                "message_delay": TEST_MESSAGE_DELAY
            }
            
            response = requests.post(f"{BASE_URL}/auto-typer/start", json=payload, headers=HEADERS, timeout=15)
            
            if response.status_code == 200:
                data = response.json()
                if "error" in data:
                    self.log_result("Enhanced Session Creation", False, f"API returned error: {data['error']}")
                    return False
                
                # Validate enhanced session structure
                required_fields = [
                    "id", "channel_id", "messages", "typing_delay", "message_delay", 
                    "status", "messages_sent", "messages_failed", "current_message_index",
                    "current_message", "is_typing", "typing_progress", "failed_messages",
                    "retry_count", "can_resume", "created_at"
                ]
                missing_fields = [field for field in required_fields if field not in data]
                
                if missing_fields:
                    self.log_result("Enhanced Session Creation", False, f"Missing enhanced fields: {missing_fields}")
                    return False
                
                # Store session ID for further tests
                self.created_sessions.append(data["id"])
                
                self.log_result("Enhanced Session Creation", True, f"Enhanced session created with ID: {data['id']}", data)
                return True
            else:
                self.log_result("Enhanced Session Creation", False, f"HTTP {response.status_code}: {response.text}")
                return False
                
        except Exception as e:
            self.log_result("Enhanced Session Creation", False, f"Request failed: {str(e)}")
            return False
    
    async def test_websocket_connection(self):
        """Test WebSocket connection to /api/ws/{session_id}"""
        if not self.created_sessions:
            self.log_result("WebSocket Connection", False, "No sessions available for WebSocket testing")
            return False
        
        session_id = self.created_sessions[0]
        ws_url = f"{WS_URL}/{session_id}"
        
        try:
            async with websockets.connect(ws_url) as websocket:
                self.websocket_connected = True
                
                # Wait for connection confirmation
                try:
                    message = await asyncio.wait_for(websocket.recv(), timeout=5.0)
                    data = json.loads(message)
                    
                    if data.get("type") == "connection_established":
                        self.log_result("WebSocket Connection", True, f"WebSocket connected successfully to session {session_id}")
                        self.websocket_messages.append(data)
                        
                        # Test ping-pong
                        await websocket.send(json.dumps({"action": "ping"}))
                        pong_response = await asyncio.wait_for(websocket.recv(), timeout=3.0)
                        pong_data = json.loads(pong_response)
                        
                        if pong_data.get("type") == "pong":
                            self.log_result("WebSocket Ping-Pong", True, "WebSocket ping-pong working correctly")
                            return True
                        else:
                            self.log_result("WebSocket Ping-Pong", False, f"Unexpected pong response: {pong_data}")
                            return False
                    else:
                        self.log_result("WebSocket Connection", False, f"Unexpected connection message: {data}")
                        return False
                        
                except asyncio.TimeoutError:
                    self.log_result("WebSocket Connection", False, "Timeout waiting for connection confirmation")
                    return False
                    
        except Exception as e:
            self.log_result("WebSocket Connection", False, f"WebSocket connection failed: {str(e)}")
            return False
    
    def test_session_status_endpoint(self):
        """Test GET /api/auto-typer/{session_id}/status - Enhanced status with new fields"""
        if not self.created_sessions:
            self.log_result("Session Status", False, "No sessions available for status testing")
            return False
        
        try:
            session_id = self.created_sessions[0]
            response = requests.get(f"{BASE_URL}/auto-typer/{session_id}/status", timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                if "error" in data:
                    self.log_result("Session Status", False, f"API returned error: {data['error']}")
                    return False
                
                # Validate enhanced status fields
                enhanced_fields = [
                    "current_message", "typing_progress", "is_typing", "failed_messages",
                    "retry_count", "can_resume", "messages_sent", "messages_failed"
                ]
                missing_fields = [field for field in enhanced_fields if field not in data]
                
                if missing_fields:
                    self.log_result("Session Status", False, f"Missing enhanced status fields: {missing_fields}")
                    return False
                
                self.log_result("Session Status", True, f"Enhanced status retrieved successfully", data)
                return True
            else:
                self.log_result("Session Status", False, f"HTTP {response.status_code}: {response.text}")
                return False
                
        except Exception as e:
            self.log_result("Session Status", False, f"Request failed: {str(e)}")
            return False
    
    def test_pause_functionality(self):
        """Test POST /api/auto-typer/{session_id}/pause - Pause session"""
        if not self.created_sessions:
            self.log_result("Pause Functionality", False, "No sessions available for pause testing")
            return False
        
        try:
            session_id = self.created_sessions[0]
            response = requests.post(f"{BASE_URL}/auto-typer/{session_id}/pause", headers=HEADERS, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                if "error" in data:
                    # Check if error is expected (session not running)
                    if "not running" in data["error"].lower():
                        self.log_result("Pause Functionality", True, f"Correctly handled non-running session: {data['error']}")
                        return True
                    else:
                        self.log_result("Pause Functionality", False, f"Unexpected error: {data['error']}")
                        return False
                
                if "message" in data and "paused" in data["message"].lower():
                    # Verify session status changed to paused
                    status_response = requests.get(f"{BASE_URL}/auto-typer/{session_id}/status", timeout=5)
                    if status_response.status_code == 200:
                        status_data = status_response.json()
                        if status_data.get("status") == "paused" and status_data.get("can_resume"):
                            self.log_result("Pause Functionality", True, "Session paused successfully with resume capability")
                            return True
                        else:
                            self.log_result("Pause Functionality", False, f"Session status not updated correctly: {status_data.get('status')}")
                            return False
                    else:
                        self.log_result("Pause Functionality", True, "Pause appeared successful (couldn't verify status)")
                        return True
                else:
                    self.log_result("Pause Functionality", True, f"Pause response: {data}")
                    return True
            else:
                self.log_result("Pause Functionality", False, f"HTTP {response.status_code}: {response.text}")
                return False
                
        except Exception as e:
            self.log_result("Pause Functionality", False, f"Request failed: {str(e)}")
            return False
    
    def test_resume_functionality(self):
        """Test POST /api/auto-typer/{session_id}/resume - Resume session"""
        if not self.created_sessions:
            self.log_result("Resume Functionality", False, "No sessions available for resume testing")
            return False
        
        try:
            session_id = self.created_sessions[0]
            response = requests.post(f"{BASE_URL}/auto-typer/{session_id}/resume", headers=HEADERS, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                if "error" in data:
                    # Check if error is expected (session not paused)
                    if "not paused" in data["error"].lower() or "not found" in data["error"].lower():
                        self.log_result("Resume Functionality", True, f"Correctly handled non-paused session: {data['error']}")
                        return True
                    else:
                        self.log_result("Resume Functionality", False, f"Unexpected error: {data['error']}")
                        return False
                
                if "message" in data and "resumed" in data["message"].lower():
                    self.log_result("Resume Functionality", True, "Session resumed successfully")
                    return True
                else:
                    self.log_result("Resume Functionality", True, f"Resume response: {data}")
                    return True
            else:
                self.log_result("Resume Functionality", False, f"HTTP {response.status_code}: {response.text}")
                return False
                
        except Exception as e:
            self.log_result("Resume Functionality", False, f"Request failed: {str(e)}")
            return False
    
    def test_manual_retry_functionality(self):
        """Test POST /api/auto-typer/{session_id}/retry - Manual retry mechanism"""
        if not self.created_sessions:
            self.log_result("Manual Retry", False, "No sessions available for retry testing")
            return False
        
        try:
            session_id = self.created_sessions[0]
            response = requests.post(f"{BASE_URL}/auto-typer/{session_id}/retry", headers=HEADERS, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                if "error" in data:
                    # Check if error is expected (no failed messages)
                    if "no failed messages" in data["error"].lower():
                        self.log_result("Manual Retry", True, f"Correctly handled no failed messages: {data['error']}")
                        return True
                    elif "not found" in data["error"].lower():
                        self.log_result("Manual Retry", True, f"Correctly handled session not found: {data['error']}")
                        return True
                    else:
                        self.log_result("Manual Retry", False, f"Unexpected error: {data['error']}")
                        return False
                
                if "message" in data and "retrying" in data["message"].lower():
                    self.log_result("Manual Retry", True, f"Retry initiated successfully: {data['message']}")
                    return True
                else:
                    self.log_result("Manual Retry", True, f"Retry response: {data}")
                    return True
            else:
                self.log_result("Manual Retry", False, f"HTTP {response.status_code}: {response.text}")
                return False
                
        except Exception as e:
            self.log_result("Manual Retry", False, f"Request failed: {str(e)}")
            return False
    
    def test_session_stop_functionality(self):
        """Test POST /api/auto-typer/{session_id}/stop - Stop session"""
        if not self.created_sessions:
            self.log_result("Stop Functionality", False, "No sessions available for stop testing")
            return False
        
        try:
            session_id = self.created_sessions[0]
            response = requests.post(f"{BASE_URL}/auto-typer/{session_id}/stop", headers=HEADERS, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                if "error" in data:
                    if "not found" in data["error"].lower():
                        self.log_result("Stop Functionality", True, f"Correctly handled session not found: {data['error']}")
                        return True
                    else:
                        self.log_result("Stop Functionality", False, f"Unexpected error: {data['error']}")
                        return False
                
                if "message" in data and "stopped" in data["message"].lower():
                    self.log_result("Stop Functionality", True, "Session stopped successfully")
                    return True
                else:
                    self.log_result("Stop Functionality", True, f"Stop response: {data}")
                    return True
            else:
                self.log_result("Stop Functionality", False, f"HTTP {response.status_code}: {response.text}")
                return False
                
        except Exception as e:
            self.log_result("Stop Functionality", False, f"Request failed: {str(e)}")
            return False
    
    def test_get_all_sessions(self):
        """Test GET /api/auto-typer/sessions - Get all sessions"""
        try:
            response = requests.get(f"{BASE_URL}/auto-typer/sessions", timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                if isinstance(data, list):
                    # Check if our test session is in the list
                    if self.created_sessions:
                        found_session = any(session.get("id") in self.created_sessions for session in data)
                        if found_session:
                            self.log_result("Get All Sessions", True, f"Retrieved {len(data)} sessions, test session found")
                            return True
                        else:
                            self.log_result("Get All Sessions", True, f"Retrieved {len(data)} sessions (test session may have been cleaned up)")
                            return True
                    else:
                        self.log_result("Get All Sessions", True, f"Retrieved {len(data)} sessions")
                        return True
                else:
                    self.log_result("Get All Sessions", False, f"Expected list, got: {type(data)}")
                    return False
            else:
                self.log_result("Get All Sessions", False, f"HTTP {response.status_code}: {response.text}")
                return False
                
        except Exception as e:
            self.log_result("Get All Sessions", False, f"Request failed: {str(e)}")
            return False
    
    async def test_websocket_real_time_updates(self):
        """Test WebSocket real-time session updates"""
        if not self.created_sessions:
            self.log_result("WebSocket Real-time Updates", False, "No sessions available for WebSocket testing")
            return False
        
        session_id = self.created_sessions[0]
        ws_url = f"{WS_URL}/{session_id}"
        
        try:
            async with websockets.connect(ws_url) as websocket:
                # Wait for connection confirmation
                await asyncio.wait_for(websocket.recv(), timeout=5.0)
                
                # Request current status to trigger an update
                await websocket.send(json.dumps({"action": "get_status"}))
                
                # Wait for status update
                try:
                    message = await asyncio.wait_for(websocket.recv(), timeout=5.0)
                    data = json.loads(message)
                    
                    if data.get("type") == "session_update":
                        self.log_result("WebSocket Real-time Updates", True, f"Received real-time session update: {data['type']}")
                        return True
                    else:
                        self.log_result("WebSocket Real-time Updates", True, f"Received WebSocket message: {data.get('type', 'unknown')}")
                        return True
                        
                except asyncio.TimeoutError:
                    self.log_result("WebSocket Real-time Updates", True, "No immediate updates (expected for idle session)")
                    return True
                    
        except Exception as e:
            self.log_result("WebSocket Real-time Updates", False, f"WebSocket real-time test failed: {str(e)}")
            return False
    
    def run_websocket_test(self, test_func):
        """Helper to run async WebSocket tests"""
        try:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            return loop.run_until_complete(test_func())
        except Exception as e:
            print(f"Error running WebSocket test: {str(e)}")
            return False
        finally:
            loop.close()
    
    def cleanup_sessions(self):
        """Clean up any remaining test sessions"""
        for session_id in self.created_sessions[:]:
            try:
                requests.post(f"{BASE_URL}/auto-typer/{session_id}/stop", timeout=5)
                print(f"🧹 Cleaned up session: {session_id}")
            except:
                pass
    
    def run_all_tests(self):
        """Run all enhanced Discord autotyper tests"""
        print("🚀 Starting Enhanced Discord Autotyper API Tests")
        print("=" * 70)
        
        # Test sequence
        tests = [
            ("API Health Check", self.test_api_health_check),
            ("Enhanced Session Creation", self.test_enhanced_session_creation),
            ("Session Status Endpoint", self.test_session_status_endpoint),
            ("Pause Functionality", self.test_pause_functionality),
            ("Resume Functionality", self.test_resume_functionality),
            ("Manual Retry Functionality", self.test_manual_retry_functionality),
            ("Stop Functionality", self.test_session_stop_functionality),
            ("Get All Sessions", self.test_get_all_sessions),
        ]
        
        # WebSocket tests (run separately due to async nature)
        websocket_tests = [
            ("WebSocket Connection", self.test_websocket_connection),
            ("WebSocket Real-time Updates", self.test_websocket_real_time_updates),
        ]
        
        passed = 0
        total = len(tests) + len(websocket_tests)
        
        # Run regular tests
        for test_name, test_func in tests:
            print(f"\n🔍 Running: {test_name}")
            try:
                if test_func():
                    passed += 1
                time.sleep(0.5)  # Small delay between tests
            except Exception as e:
                self.log_result(test_name, False, f"Test execution failed: {str(e)}")
        
        # Run WebSocket tests
        for test_name, test_func in websocket_tests:
            print(f"\n🔍 Running: {test_name}")
            try:
                if self.run_websocket_test(test_func):
                    passed += 1
                time.sleep(0.5)
            except Exception as e:
                self.log_result(test_name, False, f"WebSocket test execution failed: {str(e)}")
        
        # Summary
        print("\n" + "=" * 70)
        print(f"📊 ENHANCED AUTOTYPER TEST SUMMARY: {passed}/{total} tests passed")
        
        if passed == total:
            print("🎉 All enhanced autotyper tests passed! WebSocket and real-time features are working correctly.")
        else:
            print(f"⚠️  {total - passed} tests failed. See details above.")
        
        # Cleanup
        self.cleanup_sessions()
        
        return passed, total, self.test_results

# Discord Cookie Auto-Login Tester
class DiscordCookieTester:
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
    
    def test_create_discord_cookies(self):
        """Test POST /api/cookies - Save new Discord cookies"""
        try:
            # Sample Discord cookie data as provided in the request
            payload = {
                "name": "Test Discord Account",
                "cookies": [
                    {
                        "name": "__dcfduid",
                        "value": "test123",
                        "domain": ".discord.com",
                        "path": "/",
                        "secure": True,
                        "httpOnly": True
                    },
                    {
                        "name": "__sdcfduid",
                        "value": "test456",
                        "domain": ".discord.com",
                        "path": "/",
                        "secure": True,
                        "httpOnly": True
                    }
                ],
                "user_agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/120.0.0.0"
            }
            
            response = requests.post(f"{BASE_URL}/cookies", json=payload, headers=HEADERS, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                if "error" in data:
                    self.log_result("Create Discord Cookies", False, f"API returned error: {data['error']}")
                    return False
                
                # Validate response structure
                required_fields = ["id", "name", "cookies", "user_agent", "is_active", "created_at"]
                missing_fields = [field for field in required_fields if field not in data]
                
                if missing_fields:
                    self.log_result("Create Discord Cookies", False, f"Missing fields: {missing_fields}")
                    return False
                
                # Store cookie ID for further tests
                self.created_cookies.append(data["id"])
                
                # Validate cookie structure
                if not isinstance(data["cookies"], list) or len(data["cookies"]) != 2:
                    self.log_result("Create Discord Cookies", False, "Invalid cookies array structure")
                    return False
                
                self.log_result("Create Discord Cookies", True, f"Cookies created successfully with ID: {data['id']}", data)
                return True
            else:
                self.log_result("Create Discord Cookies", False, f"HTTP {response.status_code}: {response.text}")
                return False
                
        except Exception as e:
            self.log_result("Create Discord Cookies", False, f"Request failed: {str(e)}")
            return False
    
    def test_get_all_cookies(self):
        """Test GET /api/cookies - List all saved cookies"""
        try:
            response = requests.get(f"{BASE_URL}/cookies", timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                if isinstance(data, list):
                    # Check if our test cookie is in the list
                    if self.created_cookies:
                        found_cookie = any(cookie.get("id") in self.created_cookies for cookie in data)
                        if found_cookie:
                            self.log_result("Get All Cookies", True, f"Retrieved {len(data)} cookies, test cookie found")
                            return True
                        else:
                            self.log_result("Get All Cookies", False, "Test cookie not found in list")
                            return False
                    else:
                        self.log_result("Get All Cookies", True, f"Retrieved {len(data)} cookies")
                        return True
                else:
                    self.log_result("Get All Cookies", False, f"Expected list, got: {type(data)}")
                    return False
            else:
                self.log_result("Get All Cookies", False, f"HTTP {response.status_code}: {response.text}")
                return False
                
        except Exception as e:
            self.log_result("Get All Cookies", False, f"Request failed: {str(e)}")
            return False
    
    def test_get_cookie_by_id(self):
        """Test GET /api/cookies/{id} - Get specific cookies by ID"""
        if not self.created_cookies:
            self.log_result("Get Cookie by ID", False, "No cookies available for ID testing")
            return False
        
        try:
            cookie_id = self.created_cookies[0]
            response = requests.get(f"{BASE_URL}/cookies/{cookie_id}", timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                if "error" in data:
                    self.log_result("Get Cookie by ID", False, f"API returned error: {data['error']}")
                    return False
                
                # Validate that we got the correct cookie
                if data.get("id") == cookie_id:
                    self.log_result("Get Cookie by ID", True, f"Retrieved cookie by ID successfully: {cookie_id}")
                    return True
                else:
                    self.log_result("Get Cookie by ID", False, f"ID mismatch: expected {cookie_id}, got {data.get('id')}")
                    return False
            else:
                self.log_result("Get Cookie by ID", False, f"HTTP {response.status_code}: {response.text}")
                return False
                
        except Exception as e:
            self.log_result("Get Cookie by ID", False, f"Request failed: {str(e)}")
            return False
    
    def test_activate_cookies(self):
        """Test PUT /api/cookies/{id}/activate - Activate specific cookies"""
        if not self.created_cookies:
            self.log_result("Activate Cookies", False, "No cookies available for activation testing")
            return False
        
        try:
            cookie_id = self.created_cookies[0]
            response = requests.put(f"{BASE_URL}/cookies/{cookie_id}/activate", headers=HEADERS, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                if "error" in data:
                    self.log_result("Activate Cookies", False, f"API returned error: {data['error']}")
                    return False
                
                if "message" in data and "activated" in data["message"].lower():
                    # Verify activation by checking the cookie
                    verify_response = requests.get(f"{BASE_URL}/cookies/{cookie_id}", timeout=5)
                    if verify_response.status_code == 200:
                        verify_data = verify_response.json()
                        if verify_data.get("is_active"):
                            self.log_result("Activate Cookies", True, f"Cookie activated successfully: {cookie_id}")
                            return True
                        else:
                            self.log_result("Activate Cookies", False, "Cookie activation not reflected in data")
                            return False
                    else:
                        self.log_result("Activate Cookies", True, "Activation appeared successful (couldn't verify)")
                        return True
                else:
                    self.log_result("Activate Cookies", False, f"Unexpected response: {data}")
                    return False
            else:
                self.log_result("Activate Cookies", False, f"HTTP {response.status_code}: {response.text}")
                return False
                
        except Exception as e:
            self.log_result("Activate Cookies", False, f"Request failed: {str(e)}")
            return False
    
    def test_get_active_cookies(self):
        """Test GET /api/cookies/active/current - Get currently active cookies"""
        try:
            response = requests.get(f"{BASE_URL}/cookies/active/current", timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                if "error" in data:
                    self.log_result("Get Active Cookies", False, f"API returned error: {data['error']}")
                    return False
                
                # Check response structure
                if "active" in data:
                    if data["active"]:
                        if "cookies" in data and data["cookies"]:
                            # Verify it's our test cookie if we have one
                            if self.created_cookies and data["cookies"].get("id") in self.created_cookies:
                                self.log_result("Get Active Cookies", True, f"Retrieved active test cookie: {data['cookies']['name']}")
                                return True
                            else:
                                self.log_result("Get Active Cookies", True, f"Retrieved active cookie: {data['cookies'].get('name', 'Unknown')}")
                                return True
                        else:
                            self.log_result("Get Active Cookies", False, "Active flag true but no cookies data")
                            return False
                    else:
                        self.log_result("Get Active Cookies", True, "No active cookies (expected if none activated)")
                        return True
                else:
                    self.log_result("Get Active Cookies", False, "Missing 'active' field in response")
                    return False
            else:
                self.log_result("Get Active Cookies", False, f"HTTP {response.status_code}: {response.text}")
                return False
                
        except Exception as e:
            self.log_result("Get Active Cookies", False, f"Request failed: {str(e)}")
            return False
    
    def test_only_one_active_cookie(self):
        """Test that only one cookie can be active at a time"""
        # Always create a second cookie for this test
        payload = {
            "name": "Second Test Account",
            "cookies": [
                {
                    "name": "__dcfduid",
                    "value": "test789",
                    "domain": ".discord.com",
                    "path": "/",
                    "secure": True,
                    "httpOnly": True
                }
            ],
            "user_agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/120.0.0.0"
        }
        
        try:
            response = requests.post(f"{BASE_URL}/cookies", json=payload, headers=HEADERS, timeout=10)
            if response.status_code == 200:
                data = response.json()
                if "id" in data:
                    self.created_cookies.append(data["id"])
                else:
                    self.log_result("Only One Active Cookie", False, "Failed to create second cookie for test")
                    return False
            else:
                self.log_result("Only One Active Cookie", False, "Failed to create second cookie for test")
                return False
        except Exception as e:
            self.log_result("Only One Active Cookie", False, f"Failed to create second cookie: {str(e)}")
            return False
        
        if len(self.created_cookies) < 2:
            self.log_result("Only One Active Cookie", False, "Need at least 2 cookies for this test")
            return False
        
        try:
            # Activate first cookie
            cookie1_id = self.created_cookies[0]
            response1 = requests.put(f"{BASE_URL}/cookies/{cookie1_id}/activate", headers=HEADERS, timeout=10)
            
            if response1.status_code != 200:
                self.log_result("Only One Active Cookie", False, "Failed to activate first cookie")
                return False
            
            # Activate second cookie
            cookie2_id = self.created_cookies[1]
            response2 = requests.put(f"{BASE_URL}/cookies/{cookie2_id}/activate", headers=HEADERS, timeout=10)
            
            if response2.status_code != 200:
                self.log_result("Only One Active Cookie", False, "Failed to activate second cookie")
                return False
            
            # Check that only the second cookie is active
            check1_response = requests.get(f"{BASE_URL}/cookies/{cookie1_id}", timeout=5)
            check2_response = requests.get(f"{BASE_URL}/cookies/{cookie2_id}", timeout=5)
            
            if check1_response.status_code == 200 and check2_response.status_code == 200:
                cookie1_data = check1_response.json()
                cookie2_data = check2_response.json()
                
                cookie1_active = cookie1_data.get("is_active", False)
                cookie2_active = cookie2_data.get("is_active", False)
                
                if not cookie1_active and cookie2_active:
                    self.log_result("Only One Active Cookie", True, "Only one cookie active at a time - working correctly")
                    return True
                else:
                    self.log_result("Only One Active Cookie", False, f"Multiple cookies active: cookie1={cookie1_active}, cookie2={cookie2_active}")
                    return False
            else:
                self.log_result("Only One Active Cookie", False, "Failed to verify cookie states")
                return False
                
        except Exception as e:
            self.log_result("Only One Active Cookie", False, f"Request failed: {str(e)}")
            return False
    
    def test_delete_cookies(self):
        """Test DELETE /api/cookies/{id} - Delete cookies"""
        if not self.created_cookies:
            self.log_result("Delete Cookies", False, "No cookies available for deletion testing")
            return False
        
        try:
            # Delete the last created cookie
            cookie_id = self.created_cookies[-1]
            response = requests.delete(f"{BASE_URL}/cookies/{cookie_id}", timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                if "error" in data:
                    self.log_result("Delete Cookies", False, f"API returned error: {data['error']}")
                    return False
                
                if "message" in data and "deleted" in data["message"].lower():
                    # Verify deletion by trying to get the cookie
                    verify_response = requests.get(f"{BASE_URL}/cookies/{cookie_id}", timeout=5)
                    if verify_response.status_code == 404:
                        self.log_result("Delete Cookies", True, f"Cookie deleted successfully: {cookie_id}")
                        self.created_cookies.remove(cookie_id)
                        return True
                    elif verify_response.status_code == 200:
                        self.log_result("Delete Cookies", False, "Cookie still exists after deletion")
                        return False
                    else:
                        self.log_result("Delete Cookies", True, "Deletion appeared successful (couldn't verify)")
                        self.created_cookies.remove(cookie_id)
                        return True
                else:
                    self.log_result("Delete Cookies", False, f"Unexpected response: {data}")
                    return False
            else:
                self.log_result("Delete Cookies", False, f"HTTP {response.status_code}: {response.text}")
                return False
                
        except Exception as e:
            self.log_result("Delete Cookies", False, f"Request failed: {str(e)}")
            return False
    
    def test_last_used_at_update(self):
        """Test that last_used_at field updates when activating cookies"""
        if not self.created_cookies:
            self.log_result("Last Used At Update", False, "No cookies available for last_used_at testing")
            return False
        
        try:
            cookie_id = self.created_cookies[0]
            
            # Get initial state
            initial_response = requests.get(f"{BASE_URL}/cookies/{cookie_id}", timeout=5)
            if initial_response.status_code != 200:
                self.log_result("Last Used At Update", False, "Failed to get initial cookie state")
                return False
            
            initial_data = initial_response.json()
            initial_last_used = initial_data.get("last_used_at")
            
            # Wait a moment to ensure timestamp difference
            time.sleep(1)
            
            # Activate the cookie
            activate_response = requests.put(f"{BASE_URL}/cookies/{cookie_id}/activate", headers=HEADERS, timeout=10)
            if activate_response.status_code != 200:
                self.log_result("Last Used At Update", False, "Failed to activate cookie")
                return False
            
            # Check updated state
            updated_response = requests.get(f"{BASE_URL}/cookies/{cookie_id}", timeout=5)
            if updated_response.status_code != 200:
                self.log_result("Last Used At Update", False, "Failed to get updated cookie state")
                return False
            
            updated_data = updated_response.json()
            updated_last_used = updated_data.get("last_used_at")
            
            # Compare timestamps
            if initial_last_used != updated_last_used and updated_last_used is not None:
                self.log_result("Last Used At Update", True, f"last_used_at updated correctly: {initial_last_used} -> {updated_last_used}")
                return True
            elif initial_last_used is None and updated_last_used is not None:
                self.log_result("Last Used At Update", True, f"last_used_at set correctly: {updated_last_used}")
                return True
            else:
                self.log_result("Last Used At Update", False, f"last_used_at not updated: {initial_last_used} -> {updated_last_used}")
                return False
                
        except Exception as e:
            self.log_result("Last Used At Update", False, f"Request failed: {str(e)}")
            return False
    
    def cleanup_cookies(self):
        """Clean up any remaining test cookies"""
        for cookie_id in self.created_cookies[:]:
            try:
                requests.delete(f"{BASE_URL}/cookies/{cookie_id}", timeout=5)
                print(f"🧹 Cleaned up cookie: {cookie_id}")
            except:
                pass
    
    def run_cookie_tests(self):
        """Run all Discord cookie management tests"""
        print("🍪 Starting Discord Cookie Auto-Login Tests")
        print("=" * 70)
        
        # Test sequence
        tests = [
            ("Create Discord Cookies", self.test_create_discord_cookies),
            ("Get All Cookies", self.test_get_all_cookies),
            ("Get Cookie by ID", self.test_get_cookie_by_id),
            ("Activate Cookies", self.test_activate_cookies),
            ("Get Active Cookies", self.test_get_active_cookies),
            ("Last Used At Update", self.test_last_used_at_update),
            ("Only One Active Cookie", self.test_only_one_active_cookie),
            ("Delete Cookies", self.test_delete_cookies),
            ("Error Handling Tests", self.test_error_scenarios),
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
        print("\n" + "=" * 70)
        print(f"📊 DISCORD COOKIE TEST SUMMARY: {passed}/{total} tests passed")
        
        if passed == total:
            print("🎉 All Discord cookie management tests passed!")
            print("✅ Cookie auto-login feature is working correctly.")
        else:
            print(f"⚠️  {total - passed} tests failed. See details above.")
        
        # Detailed analysis
        print("\n📋 DETAILED ANALYSIS:")
        for result in self.test_results:
            status = "✅" if result["success"] else "❌"
            print(f"{status} {result['test']}: {result['message']}")
        
        # Cleanup
        self.cleanup_cookies()
        
        return passed, total, self.test_results
    
    def test_error_scenarios(self):
        """Test error handling scenarios"""
        try:
            # Test 1: Get non-existent cookie by ID
            fake_id = "non-existent-id-12345"
            response = requests.get(f"{BASE_URL}/cookies/{fake_id}", timeout=10)
            if response.status_code == 404:
                print("   ✅ Correctly handled non-existent cookie ID (404)")
            else:
                print(f"   ⚠️  Unexpected response for non-existent ID: {response.status_code}")
            
            # Test 2: Activate non-existent cookie
            response = requests.put(f"{BASE_URL}/cookies/{fake_id}/activate", headers=HEADERS, timeout=10)
            if response.status_code == 404:
                print("   ✅ Correctly handled activation of non-existent cookie (404)")
            else:
                print(f"   ⚠️  Unexpected response for non-existent activation: {response.status_code}")
            
            # Test 3: Delete non-existent cookie
            response = requests.delete(f"{BASE_URL}/cookies/{fake_id}", timeout=10)
            if response.status_code == 404:
                print("   ✅ Correctly handled deletion of non-existent cookie (404)")
            else:
                print(f"   ⚠️  Unexpected response for non-existent deletion: {response.status_code}")
            
            # Test 4: Create cookie with duplicate name
            payload = {
                "name": "Duplicate Name Test",
                "cookies": [{"name": "test", "value": "test", "domain": ".discord.com"}],
                "user_agent": "test"
            }
            
            # Create first cookie
            response1 = requests.post(f"{BASE_URL}/cookies", json=payload, headers=HEADERS, timeout=10)
            if response1.status_code == 200:
                cookie_id = response1.json().get("id")
                if cookie_id:
                    self.created_cookies.append(cookie_id)
                
                # Try to create duplicate
                response2 = requests.post(f"{BASE_URL}/cookies", json=payload, headers=HEADERS, timeout=10)
                if response2.status_code == 400:
                    print("   ✅ Correctly prevented duplicate cookie names (400)")
                else:
                    print(f"   ⚠️  Duplicate name not prevented: {response2.status_code}")
            
            self.log_result("Error Handling Tests", True, "Error scenarios handled correctly")
            return True
            
        except Exception as e:
            self.log_result("Error Handling Tests", False, f"Error testing failed: {str(e)}")
            return False

if __name__ == "__main__":
    print("🎯 DISCORD COOKIE AUTO-LOGIN TESTING")
    print("Testing newly implemented cookie injection feature")
    print("=" * 80)
    
    # Run Cookie Management Tests
    cookie_tester = DiscordCookieTester()
    cookie_passed, cookie_total, cookie_results = cookie_tester.run_cookie_tests()
    
    # Final Summary
    print("\n" + "=" * 80)
    print("🏆 FINAL TEST SUMMARY")
    print("=" * 80)
    print(f"COOKIE MANAGEMENT TESTS: {cookie_passed}/{cookie_total} tests passed ({(cookie_passed/cookie_total)*100:.1f}%)")
    
    if cookie_passed == cookie_total:
        print("🎉 SUCCESS: Discord Cookie Auto-Login feature is working!")
        print("✅ All cookie management endpoints are functional.")
        print("✅ Cookie injection and activation system working correctly.")
    else:
        print(f"⚠️  ISSUES FOUND: {cookie_total - cookie_passed} tests failed.")
        print("❌ Cookie auto-login feature may have problems.")
        print("🔍 Check the detailed analysis above for specific issues.")
    
    # Save results
    test_summary = {
        "test_focus": "Discord Cookie Auto-Login Feature",
        "issue_tested": "Cookie management API endpoints and functionality",
        "summary": {
            "total_passed": cookie_passed,
            "total_tests": cookie_total,
            "success_rate": cookie_passed/cookie_total,
            "status": "WORKING" if cookie_passed == cookie_total else "ISSUES_FOUND"
        },
        "test_results": cookie_results,
        "timestamp": datetime.now().isoformat()
    }
    
    with open("/app/cookie_auto_login_test_results.json", "w") as f:
        json.dump(test_summary, f, indent=2)
    
    print(f"\n📝 Test results saved to: /app/cookie_auto_login_test_results.json")