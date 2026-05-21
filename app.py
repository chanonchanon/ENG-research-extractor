import streamlit as st
from google import genai
from google.genai import types
import pandas as pd
import json

# 1. ตั้งค่าหน้าเว็บ
st.set_page_config(page_title="AI Research Extractor", layout="wide")
st.title("ระบบสกัดข้อมูลงานตีพิมพ์ทางวิชาการอัตโนมัติ")
st.markdown("อัปโหลดไฟล์ PDF งานวิจัย เพื่อสกัดข้อมูล SDG, Output, Outcome, Impact และรายชื่อนักวิจัย")

# 2. รับค่า API Key
api_key = st.text_input("กรุณาใส่ Gemini API Key ของคุณ", type="password")

# 3. ส่วนอัปโหลดไฟล์
uploaded_files = st.file_uploader("เลือกไฟล์ PDF งานวิจัย (เลือกได้หลายไฟล์)", type="pdf", accept_multiple_files=True)

if st.button("เริ่มสกัดข้อมูล") and uploaded_files and api_key:
    client = genai.Client(api_key=api_key) 
    
    results = []
    progress_bar = st.progress(0)
    status_text = st.empty()

    # Prompt ปรับปรุงใหม่: เพิ่มช่องสรุปภาษาไทย และบังคับให้ออกผลลัพธ์เป็นภาษาไทยในช่องที่กำหนด
    prompt = """
    คุณคือผู้เชี่ยวชาญด้านการประเมินงานวิจัย กรุณาอ่านบทความวิจัยที่แนบมา และสกัดข้อมูลออกมาในรูปแบบ JSON เท่านั้น โครงสร้างตามนี้:
    {
        "paper_title": "ชื่อบทความวิจัย (ภาษาอังกฤษหรือตามต้นฉบับ)",
        "journal_name": "ชื่อวารสารที่ตีพิมพ์",
        "first_author": "ชื่อนักวิจัยหลัก (First Author)",
        "corresponding_author": "ชื่อผู้รับผิดชอบบทความ (Corresponding Author)",
        "co_authors": "รายชื่อนักวิจัยร่วมทั้งหมด (คั่นด้วยลูกน้ำ)",
        "sdgs": "SDG ที่เกี่ยวข้อง (เช่น SDG 7, SDG 9)",
        "paper_summary": "สรุปเนื้อหา สาระสำคัญ และจุดเด่นของงานวิจัยนี้โดยย่อ (ต้องเขียนเป็นภาษาไทยเท่านั้น)",
        "output": "ผลผลิตของงาน เช่น สิ่งประดิษฐ์ ซอฟต์แวร์ อัลกอริทึม หรือองค์ความรู้ที่ได้โดยตรง (ต้องเขียนเป็นภาษาไทยเท่านั้น)",
        "outcome": "ผลลัพธ์ที่เกิดขึ้น เช่น การนำผลผลิตไปใช้ประโยชน์จริงในกลุ่มเป้าหมายหรือชุมชน (ต้องเขียนเป็นภาษาไทยเท่านั้น)",
        "impact": "ผลกระทบเชิงบวกในวงกว้าง เช่น ผลกระทบเชิงเศรษฐกิจ สังคม หรือสิ่งแวดล้อมในระดับนโยบายหรือประเทศ (ต้องเขียนเป็นภาษาไทยเท่านั้น)"
    }
    เน้นย้ำ: ในส่วนของช่อง paper_summary, output, outcome, และ impact ให้คุณแปล สรุป และเรียบเรียงให้ออกมาเป็นภาษาไทยที่กระชับและเข้าใจง่ายเท่านั้น
    หากไม่พบข้อมูลส่วนใด ให้ใส่ข้อความว่า "ไม่ระบุ"
    """

    for i, file in enumerate(uploaded_files):
        status_text.text(f"กำลังประมวลผลไฟล์ที่ {i+1}/{len(uploaded_files)}: {file.name}")
        
        try:
            # อ่านไฟล์เป็น Bytes ส่งให้ AI โดยตรง
            pdf_bytes = file.read()
            
            # ส่งคำสั่งให้ AI ประมวลผล (แนะนำใช้ตระกูล Flash เพื่อโควตาฟรีที่มากกว่า)
            response = client.models.generate_content(
                model='gemini-2.5-flash',
                contents=[
                    types.Part.from_bytes(data=pdf_bytes, mime_type='application/pdf'),
                    prompt
                ],
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    temperature=0.2 # ตั้งค่าให้ AI ดึงข้อมูลตามจริง ไม่คิดคำขึ้นมาเองมั่วๆ
                )
            )
            
            # แปลง JSON String เป็น Python Dictionary
            data = json.loads(response.text)
            data["file_name"] = file.name 
            results.append(data)
            
        except Exception as e:
            st.error(f"เกิดข้อผิดพลาดกับไฟล์ {file.name}: {e}")
            
        # อัปเดต Progress Bar
        progress_bar.progress((i + 1) / len(uploaded_files))

    status_text.text("ประมวลผลเสร็จสิ้น!")

    # 4. แสดงผลเป็นตารางและ Export
    if results:
        df = pd.DataFrame(results)
        
        # จัดลำดับคอลัมน์ภาษาอังกฤษก่อนแปลง
        cols = ["file_name", "paper_title", "journal_name", "first_author", "corresponding_author", "co_authors", "sdgs", "paper_summary", "output", "outcome", "impact"]
        df = df.reindex(columns=cols)
        
        # แปลงชื่อหัวคอลัมน์ให้เป็นภาษาไทย เพื่อความสวยงามใน Excel และหน้าเว็บ
        df_thai = df.rename(columns={
            "file_name": "ชื่อไฟล์ PDF",
            "paper_title": "ชื่อบทความวิจัย",
            "journal_name": "ชื่อวารสารที่ตีพิมพ์",
            "first_author": "นักวิจัยหลัก (First Author)",
            "corresponding_author": "ผู้รับผิดชอบบทความ (Corresponding Author)",
            "co_authors": "นักวิจัยร่วม",
            "sdgs": "SDGs ที่เกี่ยวข้อง",
            "paper_summary": "สรุปผลงานโดยย่อ (ภาษาไทย)",
            "output": "ผลผลิต (Output)",
            "outcome": "ผลลัพธ์ (Outcome)",
            "impact": "ผลกระทบ (Impact)"
        })
        
        st.subheader("📊 ผลลัพธ์การสกัดข้อมูล")
        st.dataframe(df_thai)

        # แปลงเป็น CSV สำหรับดาวน์โหลด
        csv = df_thai.to_csv(index=False).encode('utf-8-sig') 
        st.download_button(
            label="📥 ดาวน์โหลดข้อมูลเป็นไฟล์ Excel/CSV (ภาษาไทย)",
            data=csv,
            file_name="สรุปข้อมูลงานวิจัยคณะวิศวะ_มช.csv",
            mime="text/csv",
        )