#!/usr/bin/env python3
"""
Script to execute all tutorial examples and report their running results.
"""
import os
import subprocess
import sys
from pathlib import Path

def run_tutorial_example(script_path):
    """
    Execute a single tutorial example and return the result.
    """
    print(f"Running {script_path}...")
    try:
        # Change to the script's directory to ensure proper imports
        script_dir = os.path.dirname(script_path)
        script_name = os.path.basename(script_path)
        
        # Run the script using subprocess
        result = subprocess.run(
            [sys.executable, script_name],
            cwd=script_dir,
            capture_output=True,
            text=True,
            timeout=30  # 30 second timeout to prevent hanging
        )
        
        # Check if the success message is in the output
        success_indicator = "Example run successfully!" in result.stdout
        
        # Check for error indicators in the output
        # Exclude files that are supposed to demonstrate error handling
        is_debugging_demo = '09_debugging_demo.py' in script_name
        
        # For debugging demo, check for the specific source map issue
        has_source_map_issue = "Could not find a source map entry" in result.stdout
        
        # For debugging demo, we expect to see error-related content as part of the demonstration
        if is_debugging_demo:
            has_error_indicators = any([
                "Exception" in result.stdout or "Exception" in result.stderr,
                "SyntaxError" in result.stdout or "SyntaxError" in result.stderr,
                "ImportError" in result.stdout or "ImportError" in result.stderr,
                "ModuleNotFoundError" in result.stdout or "ModuleNotFoundError" in result.stderr,
                has_source_map_issue,  # This is the specific issue we want to catch
                result.returncode != 0
            ])
        else:
            has_error_indicators = any([
                "Exception" in result.stdout or "Exception" in result.stderr,
                "Traceback" in result.stdout or "Traceback" in result.stderr,
                "ZeroDivisionError" in result.stdout or "ZeroDivisionError" in result.stderr,
                "TypeError" in result.stdout or "TypeError" in result.stderr,
                "NameError" in result.stdout or "NameError" in result.stderr,
                "AttributeError" in result.stdout or "AttributeError" in result.stderr,
                "SyntaxError" in result.stdout or "SyntaxError" in result.stderr,
                "ImportError" in result.stdout or "ImportError" in result.stderr,
                "ModuleNotFoundError" in result.stdout or "ModuleNotFoundError" in result.stderr,
                result.returncode != 0
            ])
        
        # Special case: Check for coroutine objects (expected behavior for async examples)
        has_coroutine_output = "<coroutine object" in result.stdout
        is_capture_demo = "07_capture_code_block_demo.py" in script_name or "08_capture_code_block_demo.py" in script_name
        
        if result.returncode == 0 and success_indicator:
            # Check if there are error indicators (excluding coroutine objects for the capture demo)
            if has_error_indicators:
                print(f"  ✗ {script_name} - ERROR INDICATORS FOUND")
                print(f"    Script had error indicators despite success message")
                if result.stderr:
                    print(f"    stderr: {result.stderr}")
                if result.stdout:
                    print(f"    stdout: {result.stdout}")
                return "ERROR"
            # Special case: coroutine outputs are expected for capture demo
            elif has_coroutine_output and is_capture_demo:
                print(f"  ✓ {script_name} - SUCCESS (Expected async behavior)")
                print(f"    (Note: Async function naturally returns coroutine object)")
                return "SUCCESS"
            elif has_coroutine_output:
                print(f"  ✗ {script_name} - UNEXPECTED COROUTINE OUTPUT")
                print(f"    Script produced coroutine object when not expected")
                if result.stdout:
                    print(f"    stdout: {result.stdout}")
                return "ERROR"
            else:
                print(f"  ✓ {script_name} - SUCCESS")
                return "SUCCESS"
        elif result.returncode == 0:
            print(f"  ✗ {script_name} - NO SUCCESS INDICATOR")
            print(f"    Script ran but did not print 'Example run successfully!'")
            if result.stderr:
                print(f"    stderr: {result.stderr}")
            return "ERROR"
        else:
            print(f"  ✗ {script_name} - ERROR (return code {result.returncode})")
            if result.stderr:
                print(f"    stderr: {result.stderr}")
            if result.stdout:
                print(f"    stdout: {result.stdout}")
            return "ERROR"
    except subprocess.TimeoutExpired:
        print(f"  ✗ {script_name} - TIMEOUT")
        return "TIMEOUT"
    except Exception as e:
        print(f"  ✗ {script_name} - EXCEPTION: {str(e)}")
        return "EXCEPTION"

def main():
    """
    Main function to find and execute all tutorial examples.
    """
    tutorial_dir = Path("tutorial/examples")
    
    if not tutorial_dir.exists():
        print(f"Directory {tutorial_dir} does not exist!")
        return 1
    
    # Find all Python files in the tutorial examples directory
    python_files = sorted(tutorial_dir.glob("*.py"))
    
    if not python_files:
        print(f"No Python files found in {tutorial_dir}")
        return 1
    
    print(f"Found {len(python_files)} tutorial examples:")
    for file in python_files:
        print(f"  - {file.name}")
    
    print("\nExecuting tutorial examples...\n")
    
    results = {}
    
    for file_path in python_files:
        result = run_tutorial_example(str(file_path))
        results[file_path.name] = result
    
    print("\n" + "="*50)
    print("SUMMARY:")
    print("="*50)
    
    success_count = 0
    error_count = 0
    
    for script_name, result in results.items():
        status = "SUCCESS" if result == "SUCCESS" else "ERROR"
        if result == "SUCCESS":
            success_count += 1
        else:
            error_count += 1
        print(f"{script_name:<40} {status}")
    
    print(f"\nTotal: {len(results)} scripts")
    print(f"Successful: {success_count}")
    print(f"Failed: {error_count}")
    
    return 0 if error_count == 0 else 1

if __name__ == "__main__":
    sys.exit(main())
