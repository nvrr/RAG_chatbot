
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from app.api.router import api_router
from app.config.database import  engine
from app.config.checkpointer import checkpointer_pool, checkpointer
from app.modules.rag.ingestion.embeddings import warmup_embeddings

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Application startup
    print("Starting E-commerce AI API")
    
    try:
        # Open PostgreSQL connection pool
        checkpointer_pool.open(wait=True)

        # Create LangGraph checkpoint tables (if not already created)
        checkpointer.setup()

        warmup_embeddings()

        yield

    finally:
         # Application shutdown
        # Add cleanup logic here if needed
        
        checkpointer_pool.close()
        engine.dispose()

        print("E-commerce AI API stopped")

    
      


       

def create_application() -> FastAPI:
    application = FastAPI(
        title="E-commerce AI API",
        version="1.0.0",
        lifespan=lifespan
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=[
            "http://localhost:5173",
            "http://localhost:5174",
            "http://localhost:3000"
        ],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    application.include_router(api_router)

    return application


app = create_application()


@app.get("/")
def root():
    return {"message": "E-commerce AI API"}
