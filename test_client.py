#!/usr/bin/env python3
"""
Background Remover API Test Client
用于测试背景移除API服务器的客户端
"""
import requests
import argparse
import os
import sys
import json
from pathlib import Path


def test_health(base_url):
    """测试健康检查接口"""
    print("🔍 Testing health check endpoint...")
    try:
        response = requests.get(f"{base_url}/health", timeout=10)
        print(f"Status Code: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Health check passed: {data['message']}")
            return True
        else:
            print(f"❌ Health check failed: {response.text}")
            return False
    except Exception as e:
        print(f"❌ Health check error: {str(e)}")
        return False


def test_info(base_url):
    """测试服务信息接口"""
    print("\n📋 Testing info endpoint...")
    try:
        response = requests.get(f"{base_url}/info", timeout=10)
        print(f"Status Code: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            print("✅ Service info:")
            for key, value in data.items():
                print(f"  {key}: {value}")
            return True
        else:
            print(f"❌ Info request failed: {response.text}")
            return False
    except Exception as e:
        print(f"❌ Info request error: {str(e)}")
        return False


def test_background_removal(base_url, image_path, output_path):
    """测试背景移除接口"""
    print(f"\n🖼️ Testing background removal with: {image_path}")
    
    if not os.path.exists(image_path):
        print(f"❌ Image file not found: {image_path}")
        return False
    
    try:
        with open(image_path, 'rb') as f:
            files = {'image': f}
            print("📤 Uploading image...")
            response = requests.post(
                f"{base_url}/remove-background", 
                files=files, 
                timeout=30
            )
        
        print(f"Status Code: {response.status_code}")
        print(f"Content-Type: {response.headers.get('content-type')}")
        
        if response.status_code == 200:
            # 检查是否返回图片数据
            content_type = response.headers.get('content-type', '')
            if content_type.startswith('image/'):
                with open(output_path, 'wb') as f:
                    f.write(response.content)
                print(f"✅ Background removal successful! Saved to: {output_path}")
                print(f"📏 Output file size: {len(response.content)} bytes")
                return True
            else:
                print(f"❌ Unexpected content type: {content_type}")
                print(f"Response: {response.text[:200]}...")
                return False
        else:
            try:
                error_data = response.json()
                print(f"❌ Background removal failed: {error_data.get('message', 'Unknown error')}")
                print(f"Error type: {error_data.get('error', 'Unknown')}")
            except:
                print(f"❌ Background removal failed: {response.text[:200]}...")
            return False
            
    except Exception as e:
        print(f"❌ Background removal error: {str(e)}")
        return False


def main():
    parser = argparse.ArgumentParser(description="Background Remover API Test Client")
    parser.add_argument(
        '--url', 
        default='http://localhost:5000', 
        help='Base URL of the API server (default: http://localhost:5000)'
    )
    parser.add_argument(
        '--image', 
        help='Path to test image file'
    )
    parser.add_argument(
        '--output', 
        default='test_output.png',
        help='Output path for processed image (default: test_output.png)'
    )
    parser.add_argument(
        '--skip-health', 
        action='store_true',
        help='Skip health check'
    )
    parser.add_argument(
        '--skip-info', 
        action='store_true',
        help='Skip info check'
    )
    parser.add_argument(
        '--skip-removal', 
        action='store_true',
        help='Skip background removal test'
    )
    
    args = parser.parse_args()
    
    print(f"🚀 Testing Background Remover API at: {args.url}")
    print("=" * 50)
    
    success_count = 0
    total_tests = 0
    
    # 测试健康检查
    if not args.skip_health:
        total_tests += 1
        if test_health(args.url):
            success_count += 1
    
    # 测试服务信息
    if not args.skip_info:
        total_tests += 1
        if test_info(args.url):
            success_count += 1
    
    # 测试背景移除
    if not args.skip_removal:
        if not args.image:
            print("\n⚠️ No image specified, skipping background removal test")
            print("Use --image path/to/image.jpg to test background removal")
        else:
            total_tests += 1
            if test_background_removal(args.url, args.image, args.output):
                success_count += 1
    
    # 总结
    print("\n" + "=" * 50)
    print(f"🎯 Test Summary: {success_count}/{total_tests} tests passed")
    
    if success_count == total_tests:
        print("🎉 All tests passed!")
        sys.exit(0)
    else:
        print("❌ Some tests failed!")
        sys.exit(1)


if __name__ == "__main__":
    main()