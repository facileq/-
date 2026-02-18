"""
Simple API Test Script
Простой скрипт для тестирования API
"""

import requests
import json

API_BASE_URL = "http://localhost:8000"

def test_health():
    """Test health endpoint"""
    print("Testing /health endpoint...")
    try:
        response = requests.get(f"{API_BASE_URL}/health")
        print(f"Status: {response.status_code}")
        print(f"Response: {json.dumps(response.json(), indent=2)}")
        return response.status_code == 200
    except Exception as e:
        print(f"Error: {e}")
        return False

def test_register():
    """Test registration endpoint"""
    print("\nTesting /register endpoint...")
    test_data = {
        "username": "testuser",
        "email": "test@example.com",
        "password": "testpass123"
    }
    try:
        response = requests.post(
            f"{API_BASE_URL}/register",
            json=test_data
        )
        print(f"Status: {response.status_code}")
        print(f"Response: {json.dumps(response.json(), indent=2)}")
        
        if response.status_code == 201:
            token = response.json().get("access_token")
            print(f"\n✓ Registration successful!")
            print(f"Token: {token[:50]}...")
            return token
        else:
            print(f"✗ Registration failed")
            return None
    except Exception as e:
        print(f"Error: {e}")
        return None

def test_login():
    """Test login endpoint"""
    print("\nTesting /login endpoint...")
    login_data = {
        "username_or_email": "testuser",
        "password": "testpass123"
    }
    try:
        response = requests.post(
            f"{API_BASE_URL}/login",
            json=login_data
        )
        print(f"Status: {response.status_code}")
        print(f"Response: {json.dumps(response.json(), indent=2)}")
        
        if response.status_code == 200:
            token = response.json().get("access_token")
            print(f"\n✓ Login successful!")
            print(f"Token: {token[:50]}...")
            return token
        else:
            print(f"✗ Login failed")
            return None
    except Exception as e:
        print(f"Error: {e}")
        return None

def test_me(token):
    """Test /me endpoint with token"""
    print("\nTesting /me endpoint...")
    if not token:
        print("✗ No token available")
        return False
    
    headers = {
        "Authorization": f"Bearer {token}"
    }
    try:
        response = requests.get(
            f"{API_BASE_URL}/me",
            headers=headers
        )
        print(f"Status: {response.status_code}")
        print(f"Response: {json.dumps(response.json(), indent=2)}")
        return response.status_code == 200
    except Exception as e:
        print(f"Error: {e}")
        return False

if __name__ == "__main__":
    print("=" * 50)
    print("SeaNet API Test Script")
    print("=" * 50)
    
    # Test health
    if not test_health():
        print("\n✗ Health check failed. Is the server running?")
        print("  Start server with: uvicorn main:app --reload")
        exit(1)
    
    # Test registration
    token = test_register()
    
    # Test login
    login_token = test_login()
    
    # Test /me endpoint
    if token:
        test_me(token)
    elif login_token:
        test_me(login_token)
    
    print("\n" + "=" * 50)
    print("Tests completed!")
    print("=" * 50)
