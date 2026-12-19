import streamlit as st
from PIL import Image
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
    uploaded_file = st.file_uploader("ارفع صورة لوجه واحد فقط للزبونة (قبل العملية):", type=["jpg", "jpeg", "png"])
    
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

def swap_face_in_video(face_path, video_path, token):
    # قائمة مساحات مجانية بديلة لدمج الوجه في الفيديو
    spaces = [
        ("Mark1234/Roop-Face-Swap", "/predict"),
        ("tonyassi/face-swap", "/swap_video"),
        ("felixrosberg/face-swap", "/predict")
    ]
    last_error = ""
    for space_name, api_endpoint in spaces:
        try:
            client = Client(space_name, token=token)
            res = client.predict(
                handle_file(face_path),
                handle_file(video_path),
                api_name=api_endpoint
            )
            return res["video"] if isinstance(res, dict) else (res[0] if isinstance(res, (list, tuple)) else res)
        except Exception as e:
            last_error = str(e)
            continue
    raise Exception(f"جميع السيرفرات المجانية مشغولة حالياً: {last_error}")

if st.button("✨ ابدأ المحاكاة وصناعة فيديو ملكة الجمال 🎬", type="primary", use_container_width=True):
    if not hf_token or not hf_token.strip().startswith("hf_"):
        st.error("يرجى إدخال مفتاح Hugging Face Token صحيح في القائمة الجانبية أولاً.")
    elif not template_video:
        st.error("يرجى رفع فيديو المسرح الأساسي (MP4) في القائمة الجانبية أولاً.")
    elif not uploaded_file or not selected_procedures:
        st.error("يرجى رفع صورة الزبونة واختيار عملية واحدة على الأقل.")
    else:
        temp_input_path = "temp_input_face.png"
        image.save(temp_input_path)
        
        temp_video_path = "temp_stage.mp4"
        with open(temp_video_path, "wb") as f:
            f.write(template_video.getvalue())

        proc_prompts = [PROCEDURES_MAP[p] for p in selected_procedures]
        full_prompt = f"Make this woman look like a beauty pageant queen after successful cosmetic surgery: {', '.join(proc_prompts)}. {doctor_notes}. Keep her original facial identity, realistic skin texture, glamorous makeup, high resolution."
        
        edited_path = None
        with st.spinner("المرحلة 1/2: جاري تطبيق العمليات التجميلية على السيرفر المجاني..."):
            try:
                edit_client = Client("black-forest-labs/FLUX.1-Kontext-Dev", token=hf_token.strip())
                result_img = edit_client.predict(
                    input_image=handle_file(temp_input_path),
                    prompt=full_prompt,
                    seed=0,
                    randomize_seed=True,
                    guidance_scale=2.5,
                    steps=28,
                    api_name="/infer"
                )
                edited_path = result_img[0] if isinstance(result_img, (list, tuple)) else result_img
            except Exception as e:
                st.warning(f"تم استخدام الصورة مباشرة نظراً لضغط السيرفر: ({e})")
                edited_path = temp_input_path
            
        if edited_path:
            st.success("تم تجهيز ملامح الزبونة بنجاح! ✅")
            
            comp1, comp2 = st.columns(2)
            with comp1:
                st.image(image, caption="قبل العملية", width=250)
            with comp2:
                st.image(edited_path, caption="التصور المتوقع بعد العملية", width=250)
                
            with st.spinner("المرحلة 2/2: جاري البحث عن سيرفر مجاني نشط لدمج وجه الزبونة في الفيديو..."):
                try:
                    video_output = swap_face_in_video(edited_path, temp_video_path, hf_token.strip())
                    
                    st.balloons()
                    st.subheader(f"🎉 فيديو المحاكاة النهائي للزبونة: {client_name}")
                    st.video(video_output)
                    
                    with open(video_output, "rb") as file:
                        st.download_button(
                            label="📥 تحميل الفيديو للزبونة",
                            data=file,
                            file_name=f"{client_name}_beauty_simulation.mp4",
                            mime="video/mp4"
                        )
                except Exception as e:
                    st.warning("السيرفرات المجانية لدمج الفيديو تواجه ضغطاً عالياً حالياً. يمكنك تحميل الصورة المعدلة أعلاه واستخدامها مباشرة.")
                    st.error(f"تفاصيل تقنية: {e}")
