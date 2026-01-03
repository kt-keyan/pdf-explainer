try:
    print("Importing openai...")
    from openai import OpenAI
    print("Success")
except Exception as e:
    print(f"Failed: {e}")
