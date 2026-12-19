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

st.title("👑 نظام المحاكاة الذكي لعمليات التجميل")
st.write("حوّل صور الزبونة لتصور واقعي بعد عمليات التجميل بناءً على العمليات المطلوبة وتوصيات الطبيب.")

with st.sidebar:
    st.header("⚙️ إعدادات السيرفر المجاني")
    hf_token = st.text_input("1. أدخل مفتاح Hugging Face Token:", type="password", placeholder="hf_xxxxxxxxxxxx")
    st.info("💡 نصيحة: لتجنب انتهاء الحصة اليومية المجانية، استخدم نماذج التعديل السريعة بالأسفل.")
    st.divider()
    st.warning("⚠️ تنبيه طبي: يجب إبلاغ الزبونة أن هذه المحاكاة تخيلية لأغراض العرض فقط.")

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
    uploaded_file = st.file_uploader("ارفع صورة شخصية صافية لوجه الزبونة فقط (بدون نصوص أو إعلانات):", type=["jpg", "jpeg", "png"])
    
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

def edit_face_fast(image_path, prompt, token):
    # قائمة مساحات تعديل صور سريعة وخفيفة لا تستهلك حصة ZeroGPU الكبيرة
    fast_spaces = [
        ("Qwen/Qwen-Image-Edit", "/infer"),
        ("InstantX/FLUX.1-dev-IP-Adapter", "/generate"),
        ("black-forest-labs/FLUX.1-Kontext-Dev", "/infer")
    ]
    last_err = ""
    for space, endpoint in fast_spaces:
        try:
            client = Client(space, token=token)
            if "Kontext" in space:
                res = client.predict(
                    input_image=handle_file(image_path),
                    prompt=prompt,
                    seed=0,
                    randomize_seed=True,
                    guidance_scale=2.5,
                    steps=15, # تقليل الخطوات لتوفير الرصيد المجاني
                    api_name=endpoint
                )
            else:
                res = client.predict(
                    handle_file(image_path),
                    prompt,
                    fn_index=0
                )
            return res[0] if isinstance(res, (list, tuple)) else res
        except Exception as e:
            last_err = str(e)
            continue
    raise Exception(last_err)

if st.button("✨ توليد صورة الزبونة بعد التجميل 📸", type="primary", use_container_width=True):
    if not hf_token or not hf_token.strip().startswith("hf_"):
        st.error("يرجى إدخال مفتاح Hugging Face Token صحيح في القائمة الجانبية أولاً.")
    elif not uploaded_file or not selected_procedures:
        st.error("يرجى رفع صورة صافية لوجه الزبونة واختيار عملية واحدة على الأقل.")
    else:
        temp_input_path = "temp_input_face.png"
        image.save(temp_input_path)

        proc_prompts = [PROCEDURES_MAP[p] for p in selected_procedures]
        full_prompt = f"Cosmetic surgery result portrait: {', '.join(proc_prompts)}. {doctor_notes}. Keep exact same woman identity, realistic skin texture, natural beauty, high resolution."
        
        with st.spinner("جاري تطبيق العمليات التجميلية وتوصيات الطبيب على وجه الزبونة..."):
            try:
                edited_path = edit_face_fast(temp_input_path, full_prompt, hf_token.strip())
                st.balloons()
                st.success("تم توليد صورة الزبونة بعد العمليات التجميلية بنجاح! ✅")
                
                comp1, comp2 = st.columns(2)
                with comp1:
                    st.image(image, caption="قبل العملية", width=280)
                with comp2:
                    st.image(edited_path, caption="التصور المتوقع بعد العملية", width=280)
                    with open(edited_path, "rb") as img_file:
                        st.download_button(
                            label="📥 تحميل الصورة المعدلة لدمجها في الفيديو",
                            data=img_file,
                            file_name=f"{client_name}_after_surgery.png",
                            mime="image/png"
                        )
                
                st.info("🎬 **الخطوة الأخيرة (صناعة فيديو ملكة الجمال):** حمّل الصورة المعدلة من الزر أعلاه، ثم ارفعها مع فيديو المسرح في منصة [Remaker AI Video Face Swap](https://remaker.ai) أو [Viggle AI](https://viggle.ai) للحصول على الفيديو النهائي مجاناً في 15 ثانية.")
            except Exception as e:
                st.error(f"انتهت الحصة المجانية اليومية لحسابك في Hugging Face. يمكنك إنشاء حساب مجاني آخر ببريد جديد للحصول على رصيد يومي إضافي فوراً. ({e})")
