import os
import shutil
import traceback
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from rag_pipeline import PDFRAGPipeline

app = FastAPI(title="PDF QA RAG Agent")

# CORS to allow local development if needed
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize RAG Pipeline (Singleton pattern)
rag_pipeline = PDFRAGPipeline()

class ChatRequest(BaseModel):
    question: str

@app.get("/health")
async def health_check():
    """Health check endpoint to verify system status."""
    return {"status": "ok", "message": "System is running"}

@app.post("/api/upload")
async def upload_pdf(file: UploadFile = File(...)):
    """
    Handles PDF upload, saves temporarily, and triggers ingestion.
    """
    if not file.filename.lower().endswith('.pdf'):
        raise HTTPException(status_code=400, detail="Only PDF files are allowed")
    
    temp_filename = f"temp_{file.filename}"
    
    try:
        # Create a temp file to save the upload
        with open(temp_filename, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        
        # Process the PDF
        num_chunks = rag_pipeline.ingest_pdf(temp_filename)
        
        return {
            "status": "success", 
            "filename": file.filename, 
            "chunks_processed": num_chunks,
            "message": "PDF successfully ingested and indexed."
        }
        
    except ValueError as e:
        # User error (empty file, bad pdf, etc)
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        # Server error
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Internal Server Error: {str(e)}")
    finally:
        # Clean up temp file - Critical for server hygiene
        if os.path.exists(temp_filename):
            try:
                os.remove(temp_filename)
            except OSError:
                print(f"Warning: Could not remove temp file {temp_filename}")

@app.delete("/api/document")
async def clear_document():
    """
    Clears the currently indexed document from memory.
    """
    try:
        rag_pipeline.clear()
        return {"status": "success", "message": "Document cleared successfully."}
    except Exception as e:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/chat")
async def chat(request: ChatRequest):
    """
    Handles chat questions. 
    """
    try:
        response = rag_pipeline.ask(request.question)
        return response
    except Exception as e:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))

# Mount static files for the frontend (Last so it doesn't override APIs)
app.mount("/", StaticFiles(directory="static", html=True), name="static")

if __name__ == "__main__":
    import uvicorn
    # Use standard port 8000
    uvicorn.run(app, host="0.0.0.0", port=8000)
