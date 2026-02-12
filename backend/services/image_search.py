import requests
import logging
from flask import current_app, request, jsonify
# UPDATED: Import the Gemini summarizer from your service
from .gemini_service import summarize_query_for_unsplash

# Setup logging for Mochi's visual brain
logger = logging.getLogger(__name__)

def init_image_feature(app):
    """
    Registers the visual routes for Unsplash API.
    Call this from app.py to activate image searching.
    """
    @app.route('/api/visual-search', methods=['POST', 'OPTIONS'])
    def handle_visual_request():
        # 1. Handle browser preflight (CORS security check)
        if request.method == 'OPTIONS':
            return jsonify({"status": "ok"}), 200

        # 2. Extract and clean the search query
        data = request.json or {}
        raw_query = data.get('query', '').strip()

        if not raw_query:
            logger.warning("Empty search query received.")
            return jsonify({"error": "Mochi needs a word to search for!"}), 400

        # UPDATED: Use Gemini to distill the query into 1-2 powerful keywords
        # This makes the Unsplash search MUCH more accurate for long sentences
        smart_query = summarize_query_for_unsplash(raw_query)
        logger.info(f"🔍 Transforming: '{raw_query}' -> '{smart_query}'")

        # 3. Fetch results from Unsplash using the SMART query
        results = get_unsplash_results(smart_query)
        
        return jsonify({
            "source": "unsplash",
            "original_query": raw_query,
            "smart_query": smart_query,
            "count": len(results),
            "results": results
        })

def get_unsplash_results(query):
    """
    Fetches real image results from Unsplash with safety filters.
    """
    # Pull the API key from Mochi's configuration
    api_key = current_app.config.get('UNSPLASH_ACCESS_KEY')
    
    if not api_key:
        logger.error("❌ Mochi Error: UNSPLASH_ACCESS_KEY not found in config or .env!")
        return []

    # Unsplash Search Endpoint
    url = "https://api.unsplash.com/search/photos"
    
    # Guidelines: content_filter='high' ensures the images are kid-safe
    params = {
        'query': query,
        'client_id': api_key,
        'per_page': 6,
        'orientation': 'landscape',
        'content_filter': 'high'  
    }

    try:
        # Technical Guideline: Unsplash asks for specific headers
        headers = {'Accept-Version': 'v1'}
        
        response = requests.get(url, params=params, headers=headers, timeout=5)
        
        # Check for specific API errors
        if response.status_code == 401:
            logger.error("❌ Unsplash Error: Invalid API Key. Check your .env file.")
            return []
        elif response.status_code == 403:
            logger.error("❌ Unsplash Error: Rate limit reached (50 requests/hour for Demo).")
            return []
            
        response.raise_for_status()
        data = response.json()

        results = []
        for item in data.get('results', []):
            # We map Unsplash data to Mochi's standard VisualResult format
            results.append({
                "id": item.get('id'),
                "title": item.get('alt_description') or f"Cool picture of {query}",
                "imageUrl": item['urls']['regular'], 
                "type": "image",
                "description": item.get('description') or "",
                "metadata": {
                    "photographer": item['user']['name'],
                    "profile_url": item['user']['links']['html'],
                    "download_location": item['links'].get('download_location')
                }
            })
            
        logger.info(f"✅ Mochi found {len(results)} images for smart keyword: '{query}'")
        return results

    except requests.exceptions.RequestException as e:
        logger.error(f"❌ Network Error connecting to Unsplash: {e}")
        return []
    except Exception as e:
        logger.error(f"❌ Unexpected Error in Mochi's Search Brain: {e}")
        return []