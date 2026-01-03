try:
    print("Importing torch...")
    import torch
    print("Importing langchain_huggingface...")
    from langchain_huggingface import HuggingFaceEmbeddings
    print("Success")
except Exception as e:
    print(e)
