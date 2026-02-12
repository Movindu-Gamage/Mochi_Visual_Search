import os
import base64
import logging
import datetime
from google import genai
from google.genai import types
from flask import current_app

logger = logging.getLogger(__name__)

# Global client variable
client = None

# Safety list to prevent awkward AI refusals
SAFETY_BLOCKLIST = [
    'gun', 'weapon', 'knife', 'sword', 'blood', 'gore', 'violence', 
    'kill', 'death', 'war', 'bomb', 'scary', 'fight', 'monster', '18+'
]

def init_gemini():
    global client
    api_key = current_app.config.get('GEMINI_API_KEY')
    if api_key:
        # Initializing the modern Google GenAI Client
        client = genai.Client(api_key=api_key)
        logger.info(" Mochi's Backend Brain Initialized")

def summarize_query_for_unsplash(query):
    """
    REQUIRED ADDITION: Summarizes long user queries into 1-2 keywords for Unsplash.
    Example: 'I want to see a big blue ocean with dolphins' -> 'Ocean dolphins'
    """
    global client
    if not client:
        return query # Fallback to original query if client isn't ready

    try:
        # We use a simple prompt to get high-accuracy keywords
        summarize_prompt = f"Summarize this search query into exactly one or two descriptive keywords for an image search: '{query}'"
        
        # Use the flash model for speed and low latency
        response = client.models.generate_content(
            model='gemini-2.0-flash', 
            contents=summarize_prompt
        )
        
        # Clean the text: remove periods, extra spaces, and newlines
        summarized_text = response.text.strip().replace('.', '').lower()
        logger.info(f"✨ Query Summarized: '{query}' -> '{summarized_text}'")
        return summarized_text
        
    except Exception as e:
        logger.error(f"Summarization Error: {e}")
        return query # Fallback to original if AI fails

def generate_ai_image(query):
    global client
    if not client:
        return get_puppy_fallback()

    normalized_query = query.lower().strip()
    is_restricted = any(word in normalized_query for word in SAFETY_BLOCKLIST)
    
    # Local Safety Re-routing
    effective_query = "a cute fluffy golden retriever puppy" if is_restricted else query

    try:
        model_id = 'gemini-2.5-flash-image' 
        
        config = types.GenerateContentConfig(
            system_instruction="""
                                You are Mochi, a professional AI photography assistant for kids. Your goal is to generate high-fidelity, photorealistic images.
                                SAFETY RULES:
                                1. STRICTLY PROHIBITED: Weapons, violence, blood, or gore.
                                2. If a user asks for something unsafe, always identify as Mochi and kindly refuse.
                                3. Ensure all photos are bright, positive, and educational.
                                4. Always provide a sophisticated 3-word super simple title for kids age 1-5.
                                """,
            safety_settings=[
                types.SafetySetting(category='HARM_CATEGORY_DANGEROUS_CONTENT', threshold='BLOCK_LOW_AND_ABOVE'),
            ],
            response_modalities=["TEXT", "IMAGE"] 
        )

        response = client.models.generate_content(
            model=model_id,
            contents=f"A high-resolution, photorealistic HD cinematic photo of: {effective_query}. Sharp focus, natural lighting, highly detailed textures.",
            config=config
        )

        if not response.candidates or response.candidates[0].finish_reason == "SAFETY":
            logger.warning("🛡️ Gemini API Safety Block triggered.")
            return get_fast_ai_fallback(effective_query, True)

        ai_title = ""
        base64_data = ""

        for part in response.candidates[0].content.parts:
            if part.text:
                ai_title = part.text.strip()
            if part.inline_data:
                base64_data = base64.b64encode(part.inline_data.data).decode('utf-8')

        if base64_data:
            return {
                "id": f"ai-{int(datetime.datetime.now().timestamp())}",
                "title": "Friendly Puppy Friend!" if is_restricted else (ai_title or f"Mochi's {query}"),
                "imageUrl": f"data:image/png;base64,{base64_data}",
                "type": "image",
                "description": "Mochi painted this for you!"
            }
        
        return get_fast_ai_fallback(effective_query, is_restricted)

    except Exception as e:
        logger.error(f" Gemini Native Error: {e}")
        return get_fast_ai_fallback(effective_query, is_restricted)

def get_fast_ai_fallback(query, is_restricted):
    """Fallback generator using Pollinations AI."""
    safe_title = "Friendly Puppy Friend!" if is_restricted else f"Mochi's {query}"
    seed = int(datetime.datetime.now().timestamp())
    image_url = f"https://image.pollinations.ai/prompt/{query.replace(' ', '%20')}?width=1024&height=768&nologo=true&seed={seed}"
    
    return {
        "id": f"ai-fast-{seed}",
        "title": safe_title,
        "imageUrl": image_url,
        "type": "image",
        "description": "Mochi used the speed-draw tool!"
    }

def get_puppy_fallback():
    """Final safety fallback with a static high-quality image."""
    return {
        "id": "err-static",
        "title": "Friendly Puppy Friend!",
        "imageUrl": "https://images.unsplash.com/photo-1583511655857-d19b40a7a54e?w=800",
        "type": "image",
        "description": "Mochi is taking a quick nap. Here is a puppy!"
    }