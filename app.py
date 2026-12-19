import streamlit as st
import requests
from PIL import Image
import io
import base64
from gradio_client import Client, handle_file

st.set_page_config(page_title="محاكي التجميل الذكي 3D", page_icon="👑", layout="wide")

st.markdown("""
<style>
    .main { direction: rtl; text-align: right; }
    h1, h2, h3, p, label { text-align: right; }
</style>
""", unsafe_allow_html=True)

st.title("👑 نظام المحاكاة ثلاثي الأبعاد لعمليات التجميل")
st.write("حوّل صور الزبونة إلى فيديو واقعي على مسرح ملكة جمال الكون بناءً على العمليات المطلوبة وتوصيات الطبيب.")

with st.sidebar:
    st.header("⚙️ إعدادات السيرفر والفيديو")
    hf_token = st.text_input("1. أدخل مفتاح Hugging Face Token:", type="password", placeholder="hf_xxxxxxxxxxxx")
    
    st.divider()
    st.subheader("🎥 فيديو المسرح الأساسي")
    template_video = st.file_uploader("2. ارفع فيديو مسرح ملكة الجمال (MP4):", type=["mp4"])
    if template_video:
        st.success("تم تحميل فيديو المسرح بنجاح ✅")
        
    st.divider()
    st.warning("⚠️ تنبيه طبي: يجب إبلاغ الزبونة أن الفيديو محاكاة تخيلية لأغراض العرض فقط.")

PROCEDURES_MAP = {
    "تجميل وتصغير الأنف (Rhinoplasty)": "refined smaller nose, symmetrical straight nose bridge, aesthetic rhinoplasty result",
    "فيلر وتكبير الشفاه (Lip Filler)": "plump symmetrical lips, natural lip filler enhancement, soft defined cupid bow",
    "تحديد الفك والذقن (Jawline & Chin)": "sharp defined jawline, sculpted chin, V-shape face contour",
    "شد الوجه والرقبة (Facelift)": "tight youthful skin, lifted cheeks, smooth wrinkle-free face and neck",
    "رفع الحواجب وشد الجفون (Brow & Eye Lift)": "lifted arched eyebrows, bright open eyes, smooth eyelids",
    "ابتسامة هوليوود (Hollywood Smile)": "bright white straight teeth, radiant confident smile",
    "نحت الخدود (Buccal Fat Removal)": "sculpted cheekbones, contoured slim cheeks"
}

col1, col2 = st.columns([1, 1.2])

with col1:
    st.subheader("1️⃣ بيانات وصورة الزبونة")
    client_name = st.text_input("اسم الزبونة:", placeholder="مثال: سارة أحمد")
    uploaded_file = st.file_uploader("ارفع صورة مفردة واضحة لوجه الزبونة (قبل العملية فقط):", type=["jpg", "jpeg", "png"])
    
    if uploaded_file:
        image = Image.open(uploaded_file)
        st.image(image, caption="صورة الزبونة قبل العملية", use_container_width=True)

with col2:
    st.subheader("2️⃣ العمليات المطلوبة وتوصيات الطبيب")
    selected_procedures = st.multiselect(
        "اختر العمليات التجميلية التي ترغب بها الزبونة:",
        options=list(PROCEDURES_MAP.keys())
    )
    
    doctor_notes = st.text_area(
        "توصيات الطبيب الفنية (تؤثر مباشرة على النتيجة):",
        placeholder="مثال: الحفاظ على الملامح الطبيعية، عدم المبالغة في حجم الشفاه، إضاءة وجه مشرقة..."
    )

st.divider()

def generate_post_op_face(image_bytes, prompt, token):
    API_URL = "https://huggingface.co"
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }
    img_b64 = base64.b64encode(image_bytes).decode("utf-8")
    
    payload = {
        "inputs": img_b64,
        "parameters": {
            "prompt": prompt,
            "image_guidance_scale": 1.6,
            "guidance_scale": 7.5
        }
    }
    response = requests.post(API_URL, headers=headers, json=payload)
    if response.status_code == 200:
        return Image.open(io.BytesIO(response.content))
    else:
        st.error(f"خطأ من السيرفر المجاني ({response.status_code}): {response.text}")
        return None

if st.button("✨ ابدأ المحاكاة وصناعة فيديو ملكة الجمال 🎬", type="primary", use_container_width=True):
    if not hf_token:
        st.error("يرجى إدخال مفتاح Hugging Face Token في القائمة الجانبية أولاً.")
    elif not template_video:
        st.error("يرجى رفع فيديو المسرح الأساسي (MP4) في القائمة الجانبية أولاً.")
    elif not uploaded_file or not selected_procedures:
        st.error("يرجى رفع صورة الزبونة واختيار عملية واحدة على الأقل.")
    else:
        temp_video_path = "temp_stage.mp4"
        with open(temp_video_path, "wb") as f:
            f.write(template_video.getvalue())

        proc_prompts = [PROCEDURES_MAP[p] for p in selected_procedures]
        full_prompt = f"Make this woman look like a beauty pageant queen after successful cosmetic surgery: {', '.join(proc_prompts)}. {doctor_notes}. Keep her original facial identity, realistic skin texture, glamorous makeup, high resolution."
        
        with st.spinner("المرحلة 1/2: جاري تطبيق العمليات التجميلية وتوصيات الطبيب على وجه الزبونة..."):
            img_bytes = uploaded_file.getvalue()
            edited_image = generate_post_op_face(img_bytes, full_prompt, hf_token)
            
        if edited_image:
            edited_path = "temp_edited_face.png"
            edited_image.save(edited_path)
            st.success("تم توليد صورة الزبونة بعد العمليات التجميلية!")
            
            comp1, comp2 = st.columns(2)
            with comp1:
                st.image(image, caption="قبل العملية", width=250)
            with comp2:
                st.image(edited_image, caption="التصور المتوقع بعد العملية", width=250)
                
            with st.spinner("المرحلة 2/2: جاري دمج وجه الزبونة في فيديو مسرح ملكة جمال الكون..."):
                try:
                    client = Client("felixrosberg/face-swap", hf_token=hf_token)
                    result_video = client.predict(
                        target_image=handle_file(temp_video_path),
                        source_image=handle_file(edited_path),
                        api_name="/predict"
                    )
                    
                    st.balloons()
                    st.subheader(f"🎉 فيديو المحاكاة النهائي للزبونة: {client_name}")
                    st.video(result_video)
                    
                    with open(result_video, "rb") as file:
                        st.download_button(
                            label="📥 تحميل الفيديو للزبونة",
                            data=file,
                            file_name=f"{client_name}_beauty_simulation.mp4",
                            mime="video/mp4"
                        )
                except Exception as e:
                    st.warning("السيرفر المجاني لدمج الفيديو مزدحم حالياً أو يحتاج لإعادة المحاولة. تم حفظ الصورة المعدلة بنجاح.")
                    st.error(f"تفاصيل تقنية: {e}")
