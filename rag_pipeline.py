import os
import numpy as np
import faiss
from typing import List, Dict, Any, Optional
# Removed langchain imports to avoid Python 3.14 incompatibility
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

class PDFRAGPipeline:
    def __init__(self):
        self.index = None
        self.chunks: List[Dict[str, Any]] = []
        self.client = None
        
        # Check for API Key
        self.api_key = os.getenv("OPENAI_API_KEY")
        self.base_url = os.getenv("OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1")
        
        if not self.api_key:
            print("CRITICAL WARNING: OPENAI_API_KEY not found. RAG generation will fail.")
        else:
            try:
                self.client = OpenAI(
                    base_url=self.base_url,
                    api_key=self.api_key,
                )
            except Exception as e:
                print(f"Error initializing OpenAI client: {e}")

    def clear(self):
        """Resets the pipeline state to handle a new document."""
        self.index = None
        self.chunks = []

    def _simple_text_splitter(self, text: str, chunk_size: int = 1000, chunk_overlap: int = 200) -> List[str]:
        """A robust, pure-Python recursive-like splitter."""
        if not text:
            return []
        
        chunks = []
        start = 0
        text_len = len(text)
        
        while start < text_len:
            end = start + chunk_size
            
            # If we are not at the end of the text, try to find a natural break point
            if end < text_len:
                # Look for the last newline in the chunk
                last_newline = text.rfind('\n', start, end)
                if last_newline != -1 and last_newline > start + chunk_size * 0.5:
                    end = last_newline + 1 # Include the newline
                else:
                    # Look for the last space
                    last_space = text.rfind(' ', start, end)
                    if last_space != -1 and last_space > start + chunk_size * 0.5:
                        end = last_space + 1
            
            chunk = text[start:end]
            if chunk.strip():
                chunks.append(chunk)
            
            # Move start forward, respecting overlap
            start = end - chunk_overlap
            
            # Prevent infinite loops if overlap >= chunk size or no progress
            if start <= start - chunk_overlap: # Should not happen due to logic above but safe guard
                 start = end
            if start >= end:
                 start = end
            # Ensure we don't get stuck if end didn't move much
            if end <= start:
                start += chunk_size
                 
        return chunks

    def ingest_pdf(self, file_path: str) -> int:
        """
        Loads a PDF, splits it into chunks, and indexes it in FAISS.
        """
        self.clear()
        print(f"Processing file: {file_path}")
        
        try:
            # 1. Load PDF using pypdf directly
            import pypdf
            full_text_pages = []
            
            with open(file_path, 'rb') as f:
                reader = pypdf.PdfReader(f)
                if len(reader.pages) == 0:
                    raise ValueError("The PDF has no pages.")
                
                for idx, page in enumerate(reader.pages):
                    text = page.extract_text()
                    if text:
                        full_text_pages.append({"text": text, "page": idx + 1})
            
            if not full_text_pages:
                raise ValueError("The uploaded PDF contains no extractable text.")
            
            # 2. Split Text
            self.chunks = []
            for page_data in full_text_pages:
                raw_text = page_data["text"]
                text_splits = self._simple_text_splitter(raw_text)
                for split in text_splits:
                    self.chunks.append({
                        "content": split,
                        "metadata": {"page": page_data["page"], "source": os.path.basename(file_path)}
                    })

            if not self.chunks:
                raise ValueError("Could not create content chunks from the document.")

            print(f"Created {len(self.chunks)} chunks.")

            # 3. Create Embeddings
            if not self.client:
                raise ValueError("OpenAI Client not initialized.")
            
            print("Generating Embeddings...")
            # We process in batches to be safe
            batch_size = 50
            all_embeddings = []
            
            texts_to_embed = [c["content"] for c in self.chunks]
            
            for i in range(0, len(texts_to_embed), batch_size):
                batch = texts_to_embed[i:i+batch_size]
                # sanitize newlines for embeddings as recommended
                batch = [t.replace("\n", " ") for t in batch]
                
                response = self.client.embeddings.create(
                    input=batch,
                    model="text-embedding-3-small"
                )
                embeddings = [data.embedding for data in response.data]
                all_embeddings.extend(embeddings)

            # 4. Index in FAISS
            dimension = len(all_embeddings[0])
            self.index = faiss.IndexFlatL2(dimension)
            
            # Convert to float32 numpy array
            vector_data = np.array(all_embeddings).astype('float32')
            self.index.add(vector_data)
            
            print("Indexing complete.")
            return len(self.chunks)

        except Exception as e:
            print(f"Error during ingestion: {str(e)}")
            self.clear()
            raise e

    def ask(self, question: str) -> Dict[str, Any]:
        if not self.index or not self.client:
            return {
                "answer": "No document has been indexed yet. Please upload a PDF first.",
                "sources": []
            }
            
        try:
            # 1. Embed the question
            q_response = self.client.embeddings.create(
                input=[question.replace("\n", " ")],
                model="text-embedding-3-small"
            )
            q_embedding = np.array([q_response.data[0].embedding]).astype('float32')
            
            # 2. Search FAISS
            k = 5
            distances, indices = self.index.search(q_embedding, k)
            
            # 3. Retrieve Context
            retrieved_chunks = []
            context_text_parts = []
            
            # indices is a list of lists [[id1, id2...]]
            for idx in indices[0]:
                if idx < len(self.chunks) and idx >= 0:
                    chunk = self.chunks[idx]
                    retrieved_chunks.append(chunk)
                    context_text_parts.append(chunk["content"])
            
            context_str = "\n\n".join(context_text_parts)
            
            # 4. Generate Answer
            system_prompt = (
                "You are an expert AI assistant tasked with answering questions based on the provided context. "
                "Your goal is to be helpful, accurate, and professional.\n"
                "Follow these rules strictly:\n"
                "1. Base your answer primarily on the provided context.\n"
                "2. If the user asks a specific factual question and the answer is not in the context, state: 'I cannot find the answer in the provided document.'\n"
                "3. If the user asks a 'surrounding' or reasoning question (e.g., 'what is the significance', 'how does this relate'), "
                "YOU MAY use the context to infer an answer or explain concepts, but DO NOT introduce knowledge that conflicts with the document.\n"
                "4. If you use external general knowledge to explain a term, explicitly state that this explanation is general knowledge and not from the document.\n"
                "5. Keep your answer professional, clear, and concise.\n\n"
                f"Context:\n{context_str}"
            )
            
            completion = self.client.chat.completions.create(
                model="openai/gpt-4o-mini",
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": question}
                ],
                temperature=0.3 # Slightly higher for reasoning/connective answers
            )
            
            answer = completion.choices[0].message.content
            
            # 5. Format Sources
            sources = []
            for chunk in retrieved_chunks:
                sources.append({
                    "source": chunk["metadata"]["source"],
                    "page": chunk["metadata"]["page"],
                    "content_preview": chunk["content"].replace("\n", " ")[:150] + "..."
                })

            return {
                "answer": answer,
                "sources": sources
            }
            
        except Exception as e:
            print(f"Error generation answer: {str(e)}")
            return {
                "answer": f"An error occurred while generating the answer: {str(e)}",
                "sources": []
            }
