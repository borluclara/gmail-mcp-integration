"""
Test Runner for Gmail MCP Integration

This script provides easy access to run all or specific test categories.
"""
import os
import sys
import subprocess
from pathlib import Path

def run_mcp_tools_tests():
    """Run all MCP tools tests."""
    print("=== Running MCP Tools Tests ===")
    test_dir = Path("tests/mcp_tools")
    for test_file in test_dir.glob("test_*.py"):
        print(f"\n>>> Running {test_file.name}...")
        result = subprocess.run([sys.executable, str(test_file)], capture_output=True, text=True)
        if result.returncode == 0:
            print(f"✅ {test_file.name} passed")
        else:
            print(f"❌ {test_file.name} failed")
            print(result.stderr)

def run_integration_tests():
    """Run all integration tests."""
    print("=== Running Integration Tests ===")
    test_dir = Path("tests/integration")
    for test_file in test_dir.glob("test_*.py"):
        print(f"\n>>> Running {test_file.name}...")
        result = subprocess.run([sys.executable, str(test_file)], capture_output=True, text=True)
        if result.returncode == 0:
            print(f"✅ {test_file.name} passed")
        else:
            print(f"❌ {test_file.name} failed")
            print(result.stderr)

def run_all_tests():
    """Run all tests."""
    print("=== Running All Tests ===")
    run_mcp_tools_tests()
    run_integration_tests()

def main():
    """Main test runner function."""
    if len(sys.argv) < 2:
        print("Usage: python run_tests.py [all|tools|integration|specific_test.py]")
        print("")
        print("Options:")
        print("  all          - Run all tests")
        print("  tools        - Run MCP tools tests only")
        print("  integration  - Run integration tests only")
        print("  specific     - Run a specific test file")
        return
    
    test_type = sys.argv[1].lower()
    
    if test_type == "all":
        run_all_tests()
    elif test_type == "tools":
        run_mcp_tools_tests()
    elif test_type == "integration":
        run_integration_tests()
    elif test_type.endswith(".py"):
        # Run specific test
        test_path = Path(test_type)
        if test_path.exists():
            print(f">>> Running {test_path}...")
            subprocess.run([sys.executable, str(test_path)])
        else:
            print(f"Test file {test_path} not found")
    else:
        print(f"Unknown test type: {test_type}")

if __name__ == "__main__":
    main()
