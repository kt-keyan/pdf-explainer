import sys
import os

print(f"Python Version: {sys.version}")

try:
    print("1. Importing numpy...")
    import numpy
    print(f"   numpy version: {numpy.__version__}")
except Exception as e:
    print(f"   numpy failed: {e}")

try:
    print("2. Importing pypdf...")
    import pypdf
    print(f"   pypdf version: {pypdf.__version__}")
except Exception as e:
    print(f"   pypdf failed: {e}")

try:
    print("3. Importing faiss...")
    import faiss
    print(f"   faiss imported successfully")
except Exception as e:
    print(f"   faiss failed: {e}")

try:
    print("4. Importing langchain_community...")
    import langchain_community
    print("   langchain_community imported")
except Exception as e:
    print(f"   langchain_community failed: {e}")

try:
    print("5. Importing langchain_openai...")
    import langchain_openai
    print("   langchain_openai imported")
except Exception as e:
    print(f"   langchain_openai failed: {e}")

print("Diagnostic complete.")
