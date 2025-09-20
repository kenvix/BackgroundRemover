"""
Background Remover Model Abstraction Layer
"""
import os
from abc import ABC, abstractmethod
from PIL import Image
import torch
from torchvision import transforms
from transformers import AutoModelForImageSegmentation
import logging
from typing import Optional

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class BaseBackgroundRemover(ABC):
    """Abstract base class for background remover models"""
    
    @abstractmethod
    def remove_background(self, image: Image.Image) -> Image.Image:
        """
        Remove background from the input image
        
        Args:
            image: PIL Image object
            
        Returns:
            PIL Image with transparent background
        """
        pass
    
    @abstractmethod
    def is_ready(self) -> bool:
        """Check if the model is loaded and ready"""
        pass


class RMBGModel(BaseBackgroundRemover):
    """RMBG-2.0 model implementation"""
    
    def __init__(self, model_name: str = 'briaai/RMBG-2.0', device: Optional[str] = None):
        self.model_name = model_name
        self.device = device or ('cuda' if torch.cuda.is_available() else 'cpu')
        self.model = None
        self.image_size = (1024, 1024)
        self.transform_image = None
        self._is_ready = False
        
        # Initialize model
        self._load_model()
    
    def _load_model(self):
        """Load the RMBG model"""
        try:
            logger.info(f"Loading model {self.model_name} on device {self.device}")
            
            # Support for offline mode
            offline_mode = os.getenv('TRANSFORMERS_OFFLINE', '0') == '1'
            local_files_only = offline_mode
            
            self.model = AutoModelForImageSegmentation.from_pretrained(
                self.model_name,
                trust_remote_code=True,
                local_files_only=local_files_only
            )
            
            # Set precision and move to device
            if self.device == 'cuda':
                torch.set_float32_matmul_precision('high')
            
            self.model.to(self.device)
            self.model.eval()
            
            # Setup image transforms
            self.transform_image = transforms.Compose([
                transforms.Resize(self.image_size),
                transforms.ToTensor(),
                transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225])
            ])
            
            self._is_ready = True
            logger.info("Model loaded successfully")
            
        except Exception as e:
            logger.error(f"Failed to load model: {str(e)}")
            raise e
    
    def remove_background(self, image: Image.Image) -> Image.Image:
        """
        Remove background from the input image using RMBG model
        
        Args:
            image: PIL Image object
            
        Returns:
            PIL Image with transparent background
        """
        if not self.is_ready():
            raise RuntimeError("Model is not ready")
        
        # Convert to RGB if necessary
        if image.mode != 'RGB':
            image = image.convert('RGB')
        
        # Store original size
        original_size = image.size
        
        # Transform image
        input_tensor = self.transform_image(image).unsqueeze(0).to(self.device)
        
        # Prediction
        with torch.no_grad():
            predictions = self.model(input_tensor)[-1].sigmoid().cpu()
        
        # Get mask
        pred = predictions[0].squeeze()
        pred_pil = transforms.ToPILImage()(pred)
        mask = pred_pil.resize(original_size)
        
        # Apply mask to original image
        result_image = image.copy()
        result_image.putalpha(mask)
        
        return result_image
    
    def is_ready(self) -> bool:
        """Check if the model is loaded and ready"""
        return self._is_ready


class ModelFactory:
    """Factory class to create different model instances"""
    
    @staticmethod
    def create_model(model_type: str = 'rmbg', **kwargs) -> BaseBackgroundRemover:
        """
        Create a background remover model instance
        
        Args:
            model_type: Type of model to create ('rmbg')
            **kwargs: Additional arguments for model initialization
            
        Returns:
            Background remover model instance
        """
        if model_type.lower() == 'rmbg':
            return RMBGModel(**kwargs)
        else:
            raise ValueError(f"Unsupported model type: {model_type}")