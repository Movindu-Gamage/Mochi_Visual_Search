import os
from dotenv import load_dotenv

# Load environment variables from .env file immediately
load_dotenv()

class Config:
    """
    Base configuration.
    Values here are used for local development by default.
    """
    # Security
    SECRET_KEY = os.environ.get('SECRET_KEY', 'mochi-dev-secret-12345')
    
    # Core AI Features (Gemini)
    GEMINI_API_KEY = os.environ.get('VITE_GEMINI_API_KEY')
    
    # Visual Search (Unsplash)
    UNSPLASH_ACCESS_KEY = os.environ.get('VITE_UNSPLASH_ACCESS_KEY')

    
    # Flask settings - Ensure DEBUG is an actual Boolean
    DEBUG = os.environ.get('FLASK_DEBUG', 'True').lower() in ['true', '1', 't']
    PORT = int(os.environ.get('PORT', 5000))

class ProductionConfig(Config):
    """
    Production configuration.
    Used when FLASK_ENV=production is set in your environment.
    """
    DEBUG = False
    
    # In production, we should never use a default secret key
    SECRET_KEY = os.environ.get('SECRET_KEY')

    def validate(self):
        """
        Runs a health check on your environment variables.
        If a key is missing, Mochi will refuse to start rather than 
        crashing later when a user tries to use a feature.
        """
        critical_keys = {
            'GEMINI_API_KEY': 'Missing Gemini AI key. Get one at: https://aistudio.google.com/',
            'UNSPLASH_ACCESS_KEY': 'Missing Unsplash key. Get one at: https://unsplash.com/developers',
            'SECRET_KEY': 'Production requires a custom SECRET_KEY for security.'
        }
        
        errors = []
        for key, message in critical_keys.items():
            if not getattr(self, key):
                errors.append(f"❌ {key}: {message}")
        
        if errors:
            error_report = "\n".join(errors)
            raise ValueError(f"Mochi Production Initialization Failed:\n{error_report}")

def get_config():
    """
    Smart config selector.
    Detects if Mochi is running on your computer or a live server.
    """
    env = os.environ.get('FLASK_ENV', 'development').lower()
    
    if env == 'production':
        config = ProductionConfig()
        config.validate()
        return config
        
    return Config()