import os
from dotenv import load_dotenv
import google.generativeai as genai

# טעינת המפתח מקובץ הסודות
load_dotenv()
api_key = os.getenv("GOOGLE_API_KEY")

if not api_key:
    print("❌ Error: לא נמצא מפתח ב-.env")
else:
    print(f"✅ Key found: {api_key[:4]}...*****")
    
    # חיבור לגוגל
    try:
        genai.configure(api_key=api_key)
        
        print("\n🔍 Scanning for available models...")
        print("-----------------------------------")
        
        # שליפת רשימת המודלים
        found = False
        for m in genai.list_models():
            # סינון רק למודלים שיודעים לייצר טקסט
            if 'generateContent' in m.supported_generation_methods:
                print(f"🟢 {m.name}")
                found = True
        
        if not found:
            print("⚠️ No text generation models found.")
            
    except Exception as e:
        print(f"\n❌ Connection failed: {e}")