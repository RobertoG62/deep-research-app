import os
import json
import logging
import re
import requests
import urllib.parse
import random
import io
from typing import List, Dict, Any, Optional
import google.generativeai as genai
from PIL import Image

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# CRITICAL: Use the High-Quota stable model
TEXT_MODEL_NAME = 'models/gemini-2.5-flash-preview-09-2025'

def clean_json_text(text: str) -> str:
    """Cleans JSON text by stripping markdown and whitespace."""
    text = re.sub(r'```json\s*', '', text)
    text = re.sub(r'```\s*', '', text)
    text = text.strip()
    start_idx = text.find('{')
    end_idx = text.rfind('}')
    if start_idx != -1 and end_idx != -1:
        text = text[start_idx : end_idx + 1]
    return text

def synthesize_research(topic: str, papers: List[Dict]) -> Dict[str, Any]:
    """Generates a structured Hebrew research presentation using Gemini."""
    api_key = os.getenv("GOOGLE_API_KEY")
    if not api_key:
        return {"error": "GOOGLE_API_KEY missing"}

    genai.configure(api_key=api_key)
    
    try:
        model = genai.GenerativeModel(TEXT_MODEL_NAME)
        
        papers_text = "\n\n".join([
            f"Title: {p['title']}\nAbstract: {p['abstract']}\nYear: {p['year']}" 
            for p in papers
        ])

        prompt = f"""
        You are a senior researcher.
        Summarize the following papers into a presentation about "{topic}".
        Language: Hebrew (עברית).
        
        Reference Papers:
        {papers_text}
        
        Return ONLY valid JSON. No Markdown.
        Structure (5 keys):
        'Definition', 'History', 'Current Research', 'Applications', 'Future'.
        
        For each, provide:
        - 'title': Hebrew title for the slide.
        - 'bullet_points': List of 3-4 bullet points (Hebrew).
        - 'image_prompt': An English prompt describing a visual for this slide (no text in image).
        """

        response = model.generate_content(prompt)
        text_response = response.text
        cleaned_text = clean_json_text(text_response)
        data = json.loads(cleaned_text)
        
        required_keys = ['Definition', 'History', 'Current Research', 'Applications', 'Future']
        for k in required_keys:
            if k not in data:
                data[k] = {"title": k, "bullet_points": ["No content."], "image_prompt": f"Illustration of {k}"}
                
        return data

    except Exception as e:
        logger.error(f"Text Generation Error: {e}")
        return {"error": str(e)}

def _download_and_validate(url: str, prompt_tag: str) -> Optional[str]:
    """Helper to download, validate, and save an image."""
    try:
        # Browser-like headers to avoid blocking
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        }
        
        response = requests.get(url, headers=headers, timeout=15)
        
        if response.status_code == 200:
            content_type = response.headers.get('content-type', '')
            # Allow generic binary types sometimes served by simple CDNs, but prefer image
            # Pollinations returns image/jpeg usually.
            
            image_data = response.content
            
            # Validation
            try:
                img = Image.open(io.BytesIO(image_data))
                img.verify() 
            except Exception as e:
                logger.warning(f"Validation failed for {url}: {e}")
                return None

            # Save
            temp_dir = "temp_images"
            if not os.path.exists(temp_dir):
                os.makedirs(temp_dir)
            
            # Create absolute path
            safe_tag = "".join([c for c in prompt_tag if c.isalnum() or c in (' ', '_')]).strip()[:20]
            # Use random hex to avoid collisions
            filename = os.path.abspath(f"{temp_dir}/img_{safe_tag}_{os.urandom(4).hex()}.jpg")
            
            with open(filename, 'wb') as f:
                f.write(image_data)
                
            return filename
        else:
            logger.warning(f"Download failed {response.status_code} for {url}")
            return None

    except Exception as e:
        logger.error(f"Network error for {url}: {e}")
        return None

def generate_image(prompt: str) -> Optional[str]:
    """
    Generates an image using Pollinations.ai (Strategy A) 
    with a fallback to Picsum (Strategy B).
    """
    # STRATEGY A: Pollinations.ai
    try:
        encoded_prompt = urllib.parse.quote(prompt)
        seed = random.randint(1, 999999)
        url_a = f"https://pollinations.ai/p/{encoded_prompt}?width=1024&height=1024&seed={seed}&model=flux"
        
        logger.info(f"Attempting Pollinations: {prompt[:30]}...")
        path = _download_and_validate(url_a, prompt)
        if path:
            return path
            
    except Exception as e:
        logger.warning(f"Strategy A failed: {e}")

    # STRATEGY B: Picsum Fallback
    logger.info("⚠️ Pollinations failed. Using Picsum fallback.")
    try:
        # Random high-quality image
        url_b = "https://picsum.photos/1024/1024"
        path = _download_and_validate(url_b, "fallback_picsum")
        if path:
            return path
            
    except Exception as e:
        logger.error(f"Strategy B failed: {e}")

    return None
