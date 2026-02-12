import os
import logging
from flask import Flask, jsonify, request
from flask_cors import CORS
from config import get_config
# services.gemini_service contains our summarize function and image gen
from services.gemini_service import init_gemini, generate_ai_image 
# services.image_search contains the init_image_feature for Unsplash
from services.image_search import init_image_feature

# Setup Logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def create_app():
    app = Flask(__name__)
    config = get_config()
    app.config.from_object(config)
    
    # --- UPDATED CORS CONFIGURATION ---
    # We added http://localhost:8082 to allow your React app to talk to this server
    CORS(app, resources={r"/api/*": {
        "origins": [
            "http://localhost:8080", 
            "http://127.0.0.1:8080", 
            "http://localhost:5173",
            "http://localhost:8082",  # Your current Vite/React port
            "http://127.0.0.1:8082"
        ],
        "methods": ["GET", "POST", "OPTIONS"],
        "allow_headers": ["Content-Type", "Authorization"],
        "supports_credentials": True
    }}) 

    with app.app_context():
        try:
            # 1. Initialize Gemini (Text & Image modalities)
            init_gemini()
            
            # 2. Initialize Unsplash Search Routes
            # Registers the /api/visual-search endpoint
            init_image_feature(app)
            
            # 3. AI Image Generation Route (Mochi's "Painting" tool)
            @app.route('/api/generate-content', methods=['POST'])
            def handle_ai_generation():
                data = request.json
                # Check for 'prompt' (from Mochi) or 'query' (fallback)
                prompt = data.get('prompt') or data.get('query', '')
                
                if not prompt:
                    return jsonify({"error": "No prompt provided"}), 400
                
                logger.info(f"🎨 Mochi is drawing: {prompt}")
                
                try:
                    result = generate_ai_image(prompt)
                    
                    if not result:
                        return jsonify({"error": "AI failed to generate image"}), 500

                    return jsonify(result)
                except Exception as e:
                    logger.error(f"Image Generation Error: {e}")
                    return jsonify({"error": "Internal AI error"}), 500
            
        except Exception as e:
            logger.error(f"❌ Critical Startup Error: {e}")

    @app.route('/')
    def index():
        return jsonify({
            "status": "online", 
            "version": "2.2",
            "capabilities": ["text-summarization", "image-generation", "unsplash-search"],
            "message": "Mochi's Brain is ready!"
        })

    return app

app = create_app()

if __name__ == '__main__':
    # Runs on port 5000 by default. 
    # Ensure this matches your VITE_BACKEND_URL in the frontend!
    port = int(os.environ.get('PORT', 5000))
    logger.info(f"🚀 Mochi Assistant Backend starting on port {port}")
    app.run(host='0.0.0.0', port=port, debug=True)