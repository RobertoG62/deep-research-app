import streamlit as st
from dotenv import load_dotenv
import researcher
import generator
import slides_builder
import os

# Load env
load_dotenv()

st.set_page_config(page_title="Deep Research App", page_icon="⚡", layout="wide")

# CSS
st.markdown("""
<style>
    .stTextInput > label { direction: RTL; text-align: right; display: block; }
    .stTextInput > div > div > input { direction: RTL; text-align: right; }
</style>
""", unsafe_allow_html=True)

def main():
    with st.sidebar:
        st.header("Debug Info")
        st.write(f"**Text Model:** `Gemini Flash 2.5`")
        st.success("Images: Pollinations.ai (Free ⚡)")
        
        if st.button("🗑️ Clear Cache"):
            st.cache_data.clear()
            st.rerun()
            
    st.markdown("<h1 style='text-align: right;'>⚡ מחקר עומק (Real Research Edition)</h1>", unsafe_allow_html=True)
    
    col1, col2 = st.columns([1, 3])
    with col2:
        topic = st.text_input("הכנס נושא:", placeholder="למשל: עתיד האנרגיה המתחדשת")

    if st.button("Generate Presentation"):
        if not topic:
            st.error("Please enter a topic.")
            return

        status = st.container()
        
        # 1. Research
        with status:
            st.info("🔍 Researching Arxiv (Translating to English)...")
            # Clear cache technically not needed if not using @st.cache, but good practice
            papers = researcher.get_papers(topic)
            
            if not papers or "Error" in papers[0]['title']:
                st.error("Research failed: No papers found on Arxiv.")
                if papers:
                     st.warning(papers[0]['abstract'])
                return
                
            st.success(f"Found {len(papers)} papers.")
            
            # Debug Expander
            with st.expander("🕵️ View Real Search Results"):
                for p in papers:
                    st.markdown(f"**{p['title']}** ({p['year']})")
                    st.caption(f"[Link]({p['url']}) - {p['abstract'][:150]}...")

        # 2. Text Synthesis
        with status:
            st.info("⚡ Synthesizing with Gemini Flash...")
            content = generator.synthesize_research(topic, papers)
            if "error" in content:
                st.error(f"Synthesis failed: {content['error']}")
                return
            st.success("Text generated.")

        # 3. Image Generation
        with status:
            st.info("🎨 Generating Free Images (Pollinations/Picsum)...")
            img_bar = st.progress(0)
            sections = ['Definition', 'History', 'Current Research', 'Applications', 'Future']
            
            for i, section in enumerate(sections):
                if section in content:
                    prompt = content[section].get('image_prompt', f"Abstract concept of {section}")
                    img_path = generator.generate_image(prompt)
                    content[section]['image_path'] = img_path
                img_bar.progress((i + 1) / len(sections))
            st.success("Images generated.")

        # 4. Build Slides
        with status:
            st.info("📊 Assembling PPTX...")
            try:
                pptx_path = slides_builder.create_presentation(topic, content, papers)
                
                with open(pptx_path, "rb") as f:
                    data = f.read()
                    
                st.download_button(
                    label="📥 Download Presentation",
                    data=data,
                    file_name=f"{topic}_real_research.pptx",
                    mime="application/vnd.openxmlformats-officedocument.presentationml.presentation"
                )
            except Exception as e:
                st.error(f"Build failed: {e}")

if __name__ == "__main__":
    main()

# --- privacy note (MILO compliance) ---
with st.expander("🔒 פרטיות ומגבלות"):
    st.markdown("""**נושא המחקר שאתה מקליד נשלח ל-Gemini של Google** לצורך הפקת התוכן, ומשם חלה מדיניות הפרטיות של Google.""")
    st.markdown("""התוצרים נוצרים על ידי מודל שפה. **מודלים ממציאים מקורות, מספרים ותאריכים בביטחון מלא** — בדוק כל הפניה מול המקור לפני שאתה מסתמך עליה.""")
    st.markdown("""אין חשבון ואין שמירת היסטוריה.""")
