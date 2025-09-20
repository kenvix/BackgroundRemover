"""
Background Remover HTTP Server
RESTful API for background removal service
"""
import os
import io
import mimetypes
from flask import Flask, request, jsonify, send_file, render_template
from PIL import Image
import logging
from werkzeug.exceptions import BadRequest, InternalServerError
from model import ModelFactory
import traceback

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__)

# Configuration
MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16MB max file size
SUPPORTED_FORMATS = {
    'image/jpeg': 'JPEG',
    'image/jpg': 'JPEG', 
    'image/png': 'PNG',
    'image/gif': 'GIF',
    'image/bmp': 'BMP',
    'image/tiff': 'TIFF',
    'image/webp': 'WEBP'
}

app.config['MAX_CONTENT_LENGTH'] = MAX_CONTENT_LENGTH

# Global model instance
model = None


def init_model():
    """Initialize the background remover model"""
    global model
    try:
        logger.info("Initializing background remover model...")
        model_type = os.getenv('MODEL_TYPE', 'rmbg')
        model_name = os.getenv('MODEL_NAME', 'briaai/RMBG-2.0')
        device = os.getenv('DEVICE', None)
        
        model = ModelFactory.create_model(
            model_type=model_type,
            model_name=model_name,
            device=device
        )
        logger.info("Model initialized successfully")
        return True
    except Exception as e:
        logger.error(f"Failed to initialize model: {str(e)}")
        logger.error(traceback.format_exc())
        return False


def validate_image(file):
    """Validate uploaded image file"""
    if not file:
        raise BadRequest("No file provided")
    
    if file.filename == '':
        raise BadRequest("No file selected")
    
    # Check content type
    content_type = file.content_type
    if content_type not in SUPPORTED_FORMATS:
        raise BadRequest(f"Unsupported image format. Supported formats: {list(SUPPORTED_FORMATS.keys())}")
    
    return True


def process_image(image_file):
    """Process the uploaded image and remove background"""
    try:
        # Open image
        image = Image.open(image_file)
        
        # Remove background
        result_image = model.remove_background(image)
        
        return result_image
    except Exception as e:
        logger.error(f"Error processing image: {str(e)}")
        logger.error(traceback.format_exc())
        raise InternalServerError(f"Failed to process image: {str(e)}")


def determine_output_format(input_content_type, accept_header=None):
    """Determine the output format based on input and accept headers"""
    # Always return PNG for transparent backgrounds
    # PNG is the best format for images with transparency
    return 'PNG', 'image/png'


@app.route('/', methods=['GET'])
def index():
    """Web界面首页"""
    return render_template('index.html')


@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    if model and model.is_ready():
        return jsonify({
            "status": "healthy",
            "message": "Background remover service is running"
        }), 200
    else:
        return jsonify({
            "status": "unhealthy", 
            "message": "Model is not ready"
        }), 503


@app.route('/remove-background', methods=['POST'])
def remove_background():
    """
    Remove background from uploaded image
    
    Request:
        - Method: POST
        - Content-Type: multipart/form-data
        - Field: 'image' (binary image data)
    
    Response:
        - Success (200): Image data with transparent background
        - Error (4xx/5xx): JSON error message
    """
    try:
        # Check if model is ready
        if not model or not model.is_ready():
            return jsonify({
                "error": "Model is not ready",
                "message": "The background remover model is still loading or failed to initialize"
            }), 503
        
        # Check if file is in request
        if 'image' not in request.files:
            return jsonify({
                "error": "No image file provided",
                "message": "Please upload an image file using the 'image' field"
            }), 400
        
        file = request.files['image']
        
        # Validate image
        validate_image(file)
        
        # Process image
        result_image = process_image(file)
        
        # Determine output format
        output_format, content_type = determine_output_format(
            file.content_type, 
            request.headers.get('Accept')
        )
        
        # Convert result to bytes
        img_io = io.BytesIO()
        result_image.save(img_io, format=output_format, optimize=True)
        img_io.seek(0)
        
        # Return image directly
        return send_file(
            img_io,
            mimetype=content_type,
            as_attachment=False,
            download_name=f"background_removed.{output_format.lower()}"
        )
        
    except BadRequest as e:
        return jsonify({
            "error": "Bad Request",
            "message": str(e.description)
        }), 400
    
    except InternalServerError as e:
        return jsonify({
            "error": "Internal Server Error", 
            "message": str(e.description)
        }), 500
        
    except Exception as e:
        logger.error(f"Unexpected error: {str(e)}")
        logger.error(traceback.format_exc())
        return jsonify({
            "error": "Internal Server Error",
            "message": "An unexpected error occurred"
        }), 500


@app.route('/info', methods=['GET'])
def get_info():
    """Get service information"""
    return jsonify({
        "service": "Background Remover API",
        "version": "1.0.0",
        "model_type": os.getenv('MODEL_TYPE', 'rmbg'),
        "model_name": os.getenv('MODEL_NAME', 'briaai/RMBG-2.0'),
        "supported_formats": list(SUPPORTED_FORMATS.keys()),
        "max_file_size": f"{MAX_CONTENT_LENGTH // (1024*1024)}MB",
        "model_ready": model.is_ready() if model else False
    })


@app.errorhandler(413)
def too_large(e):
    """Handle file too large error"""
    return jsonify({
        "error": "File Too Large",
        "message": f"File size exceeds maximum limit of {MAX_CONTENT_LENGTH // (1024*1024)}MB"
    }), 413


@app.errorhandler(404)
def not_found(e):
    """Handle not found error"""
    return jsonify({
        "error": "Not Found",
        "message": "The requested endpoint was not found"
    }), 404


@app.errorhandler(405)
def method_not_allowed(e):
    """Handle method not allowed error"""
    return jsonify({
        "error": "Method Not Allowed", 
        "message": "The requested method is not allowed for this endpoint"
    }), 405


if __name__ == '__main__':
    # Initialize model before starting server
    if not init_model():
        logger.error("Failed to initialize model. Exiting.")
        exit(1)
    
    # Get configuration from environment
    host = os.getenv('HOST', '0.0.0.0')
    port = int(os.getenv('PORT', 5000))
    debug = os.getenv('DEBUG', 'False').lower() == 'true'
    
    logger.info(f"Starting Background Remover API server on {host}:{port}")
    logger.info(f"Debug mode: {debug}")
    
    app.run(host=host, port=port, debug=debug)