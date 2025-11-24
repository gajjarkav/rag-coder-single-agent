from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from src.agent import CodeWriterAgent
from src.ingest import create_vector_db
from config import settings
import os


app = FastAPI(
    title="Code Writer Agent API",
    description="API for all endpoints",
    version="1.0"
)

class IngestRequest(BaseModel):
    docs_dir: str = "docs"

class IngestResponse(BaseModel):
    message: str
    documents_processed: int

class QueryRequest(BaseModel):
    query: str

class QueryResponse(BaseModel):
    response: str
    files_created: list[str] = []

agent = None

def get_agent():
    global agent
    if agent is None:
        agent = CodeWriterAgent()
    return agent

@app.post('/ingest', response_model=IngestResponse)
async def ingest_endpoint(request: IngestRequest):
    """ingest docs from directory into a vector database"""

    try:
        docs_path = os.path.join(settings.DATA_DIR, request.docs_dir)
        if not os.path.exists(docs_path):
            raise HTTPException(status_code=404, detail=f"Directory {docs_path} not found")

        doc_count = create_vector_db()
        if doc_count is None:
            doc_count = 0

        return IngestResponse(
            message=f"successfully ingested documents from '{docs_path}'",
            documents_processed=doc_count
        )

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"ingestion failed : {str(e)}")

@app.post('/query', response_model=QueryResponse)
async def query_endpoint(request: QueryRequest):
    """generate code based on query nd ingested docs"""

    try:
        agent_instance = get_agent()

        op_dir = "op"
        files_before = set(os.listdir(op_dir)) if os.path.exists(op_dir) else set()

        response = agent_instance.generate_code(request.query)

        files_after = set(os.listdir(op_dir)) if os.path.exists(op_dir) else set()
        new_files = list(files_after - files_before)

        return QueryResponse(
            response=response,
            files_created=new_files
        )
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"query failed : {str(e)}")

@app.get('/health')
async def health_check():
    """health check endpoint"""
    return {
        "status": "healthy",
        "message": "code writer agent is running...."
    }

@app.get('/')
async def root():
    """root endpoint"""
    return {
        "message": "code write agent API",
        "endpoints": {
            "/ingest": "POST - ingest docs into vector database",
            "/query": "POST - generate code from query and ingested docs",
            "/health": "GET - health check"
        }
    }

if __name__ == '__main__':
    import uvicorn
    uvicorn.run(app, host='localhost', port=8000)