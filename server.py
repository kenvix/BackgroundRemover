"""
Background Remover FastAPI Server
High-performance API for background removal service
"""
import os
import io
import asyncio
from contextlib import asynccontextmanager
from typing import Optional
from fastapi import FastAPI, File, UploadFile, HTTPException, status
from fastapi.responses import StreamingResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from PIL import Image
import logging
from model import ModelFactory
import traceback
from pydantic import BaseModel

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Configuration
MAX_UPLOAD_SIZE = 16 * 1024 * 1024  # 16MB max file size
SUPPORTED_FORMATS = {
    'image/jpeg', 'image/jpg', 'image/png', 'image/gif', 
    'image/bmp', 'image/tiff', 'image/webp'
}

# Global model instance
model = None

# Pydantic models for API responses
class HealthResponse(BaseModel):
    status: str
    message: str

class InfoResponse(BaseModel):
    service: str
    version: str
    model_type: str
    model_name: str
    supported_formats: list
    max_file_size: str
    model_ready: bool
    docs_url: str
    openapi_url: str
    
    class Config:
        protected_namespaces = ()

class ErrorResponse(BaseModel):
    error: str
    message: str
    detail: Optional[str] = None

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager - handles startup and shutdown"""
    # Startup
    logger.info("Starting Background Remover FastAPI Server...")
    await init_model()
    yield
    # Shutdown
    logger.info("Shutting down Background Remover FastAPI Server...")

# Create FastAPI app with lifespan management
app = FastAPI(
    title="Background Remover API",
    description="High-performance API for removing backgrounds from images using AI models",
    version="2.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
    lifespan=lifespan
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify your allowed origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

async def init_model():
    """Initialize the background remover model"""
    global model
    try:
        logger.info("Initializing background remover model...")
        model_type = os.getenv('MODEL_TYPE', 'rmbg')
        model_name = os.getenv('MODEL_NAME', 'briaai/RMBG-2.0')
        device = os.getenv('DEVICE', None)
        
        # Run model initialization in a thread pool to avoid blocking
        loop = asyncio.get_event_loop()
        model = await loop.run_in_executor(
            None, 
            lambda: ModelFactory.create_model(
                model_type=model_type,
                model_name=model_name,
                device=device
            )
        )
        logger.info("Model initialized successfully")
        return True
    except Exception as e:
        logger.error(f"Failed to initialize model: {str(e)}")
        logger.error(traceback.format_exc())
        return False

def validate_image_file(file: UploadFile) -> None:
    """Validate uploaded image file"""
    if not file.filename:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No file selected"
        )
    
    # Check content type
    if file.content_type not in SUPPORTED_FORMATS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported image format. Supported formats: {list(SUPPORTED_FORMATS)}"
        )

async def process_image_async(image_data: bytes) -> Image.Image:
    """Process the uploaded image and remove background asynchronously"""
    try:
        # Open image from bytes
        image = Image.open(io.BytesIO(image_data))
        
        # Run background removal in a thread pool to avoid blocking
        loop = asyncio.get_event_loop()
        result_image = await loop.run_in_executor(
            None, 
            model.remove_background, 
            image
        )
        
        return result_image
    except Exception as e:
        logger.error(f"Error processing image: {str(e)}")
        logger.error(traceback.format_exc())
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to process image: {str(e)}"
        )

@app.get("/", response_class=HTMLResponse)
async def root():
    """Serve the web interface"""
    try:
        with open("templates/index.html", "r", encoding="utf-8") as f:
            return HTMLResponse(f.read())
    except FileNotFoundError:
        return HTMLResponse("""
        <html>
        <head><title>Background Remover API</title></head>
        <body>
            <h1>🎨 Background Remover API</h1>
            <p>Welcome to the Background Remover API!</p>
            <ul>
                <li><a href="/docs">📚 API Documentation (Swagger UI)</a></li>
                <li><a href="/redoc">📖 API Documentation (ReDoc)</a></li>
                <li><a href="/health">❤️ Health Check</a></li>
                <li><a href="/info">📋 Service Information</a></li>
            </ul>
        </body>
        </html>
        """)

@app.get("/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint"""
    if model and model.is_ready():
        return HealthResponse(
            status="healthy",
            message="Background remover service is running"
        )
    else:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Model is not ready"
        )

@app.get("/info", response_model=InfoResponse)
async def get_info():
    """Get service information"""
    return InfoResponse(
        service="Background Remover API",
        version="2.0.0",
        model_type=os.getenv('MODEL_TYPE', 'rmbg'),
        model_name=os.getenv('MODEL_NAME', 'briaai/RMBG-2.0'),
        supported_formats=list(SUPPORTED_FORMATS),
        max_file_size=f"{MAX_UPLOAD_SIZE // (1024*1024)}MB",
        model_ready=model.is_ready() if model else False,
        docs_url="/docs",
        openapi_url="/openapi.json"
    )

@app.post("/remove-background")
async def remove_background(
    image: UploadFile = File(..., description="Image file to remove background from")
):
    """
    Remove background from uploaded image
    
    - **image**: Image file (JPEG, PNG, GIF, BMP, TIFF, WEBP)
    
    Returns the processed image with transparent background as PNG
    """
    
    # Check if model is ready
    if not model or not model.is_ready():
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Model is not ready"
        )
    
    # Validate image file
    validate_image_file(image)
    
    # Check file size
    if image.size and image.size > MAX_UPLOAD_SIZE:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File size exceeds maximum limit of {MAX_UPLOAD_SIZE // (1024*1024)}MB"
        )
    
    try:
        # Read image data
        image_data = await image.read()
        
        # Process image
        result_image = await process_image_async(image_data)
        
        # Convert result to bytes
        img_io = io.BytesIO()
        result_image.save(img_io, format='PNG', optimize=True)
        img_io.seek(0)
        
        # Return image as streaming response
        return StreamingResponse(
            io.BytesIO(img_io.read()),
            media_type="image/png",
            headers={
                "Content-Disposition": "inline; filename=background_removed.png"
            }
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Unexpected error: {str(e)}")
        logger.error(traceback.format_exc())
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred"
        )

# Error handlers
@app.exception_handler(413)
async def request_entity_too_large_handler(request, exc):
    """Handle file too large error"""
    return ErrorResponse(
        error="File Too Large",
        message=f"File size exceeds maximum limit of {MAX_UPLOAD_SIZE // (1024*1024)}MB"
    )

@app.exception_handler(404)
async def not_found_handler(request, exc):
    """Handle not found error"""
    return ErrorResponse(
        error="Not Found",
        message="The requested endpoint was not found"
    )

@app.exception_handler(405)
async def method_not_allowed_handler(request, exc):
    """Handle method not allowed error"""
    return ErrorResponse(
        error="Method Not Allowed",
        message="The requested method is not allowed for this endpoint"
    )

if __name__ == "__main__":
    import uvicorn
    
    # Get configuration from environment
    host = os.getenv('HOST', '0.0.0.0')
    port = int(os.getenv('PORT', 30006))
    workers = int(os.getenv('WORKERS', 1))
    log_level = os.getenv('LOG_LEVEL', 'info')
    
    logger.info(f"Starting Background Remover FastAPI server on {host}:{port}")
    logger.info(f"Workers: {workers}")
    logger.info(f"Log level: {log_level}")
    
    uvicorn.run(
        "server:app",
        host=host,
        port=port,
        workers=workers,
        log_level=log_level,
        reload=False,
        access_log=True
    )