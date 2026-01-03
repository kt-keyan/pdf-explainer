import sys
try:
    print("1. Importing langchain_text_splitters...")
    from langchain_text_splitters import RecursiveCharacterTextSplitter
    print("   Success")
except Exception as e:
    print(f"   Failed: {e}")

try:
    print("2. Importing openai...")
    from openai import OpenAI
    print("   Success")
except Exception as e:
    print(f"   Failed: {e}")
