import streamlit as st
import sqlite3, hashlib, secrets, os, json
from datetime import date, datetime
from pathlib import Path
from html import escape

APP_DIR = Path(__file__).parent
DB_PATH = APP_DIR / "pet_station.db"
UPLOAD_DIR = APP_DIR / "uploads"
UPLOAD_DIR.mkdir(exist_ok=True)

st.set_page_config(
    page_title="Pet Station — Care, made beautiful",
    page_icon="🐾",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---------- Design system ----------
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@400;500;600;700;800&display=swap');
:root { --ink:#23352e; --muted:#718078; --sage:#dcebe1; --sage2:#eef5ef; --green:#426d58; --coral:#f3c8b8; --lilac:#e8def4; --butter:#f7edc9; --sky:#dcecf3; }
html, body, [class*="css"] { font-family:'DM Sans',sans-serif; color:var(--ink); }
.stApp { background:linear-gradient(135deg,#f8faf6 0%,#f3f6f0 48%,#f9f3ee 100%); }
[data-testid="stHeader"] { background:rgba(248,250,246,.82); }
.block-container { padding-top:1.8rem; padding-bottom:3rem; max-width:1380px; }
h1,h2,h3 { font-family:'Manrope',sans-serif !important; letter-spacing:-.04em; color:#23352e; }
h1 { font-size:2.55rem !important; font-weight:800 !important; }
h2 { font-size:1.65rem !important; font-weight:800 !important; }
h3 { font-size:1.12rem !important; font-weight:750 !important; }
p, label, .stMarkdown { color:#45584e; }
[data-testid="stSidebar"] { background:linear-gradient(180deg,#e8f0e8 0%,#f4eee8 100%); border-right:1px solid #e2e9e1; }
[data-testid="stSidebar"] .block-container { padding-top:1.8rem; }
.stButton > button, .stFormSubmitButton > button { border:0; border-radius:14px; padding:.62rem 1rem; background:#426d58; color:white; font-weight:700; box-shadow:0 7px 18px rgba(66,109,88,.16); transition:.2s ease; }
.stButton > button:hover, .stFormSubmitButton > button:hover { background:#315843; transform:translateY(-1px); color:white; }
.stTextInput input, .stNumberInput input, .stTextArea textarea, .stSelectbox div[data-baseweb="select"] { border-radius:13px !important; background:#fffefa !important; }
[data-testid="stMetric"] { background:#fffefa; border:1px solid #e9eee7; border-radius:18px; padding:16px 18px; box-shadow:0 8px 24px rgba(35,53,46,.04); }
[data-testid="stMetricLabel"] { color:#718078; }
[data-testid="stMetricValue"] { color:#315843; font-family:'Manrope',sans-serif; font-weight:800; }
hr { border-color:#e4ebe3; }
div[data-testid="stTabs"] button { border-radius:12px 12px 0 0; font-weight:700; }
div[data-testid="stAlert"] { border-radius:14px; }
div[data-testid="stFileUploader"] { background:#fffefa; border:1px dashed #c8d8cb; border-radius:16px; padding:12px; }
.small-caps { text-transform:uppercase; letter-spacing:.14em; color:#779082; font-size:.72rem; font-weight:800; }
.hero { border-radius:28px; padding:30px 32px; background:linear-gradient(110deg,rgba(222,237,225,.97),rgba(249,235,220,.95)); border:1px solid rgba(255,255,255,.9); box-shadow:0 18px 45px rgba(44,72,56,.08); position:relative; overflow:hidden; }
.hero:after { content:'🐾'; position:absolute; right:34px; bottom:-20px; font-size:140px; opacity:.12; transform:rotate(-18deg); }
.hero h1 { margin:5px 0 8px 0; font-size:2.35rem !important; }
.hero p { max-width:650px; color:#5f7267; font-size:1.02rem; }
.panel { background:#fffefa; border:1px solid #e9eee7; border-radius:22px; padding:20px 22px; box-shadow:0 10px 30px rgba(35,53,46,.045); }
.pet-card { background:#fffefa; border:1px solid #e8eee7; border-radius:20px; padding:17px; box-shadow:0 9px 25px rgba(35,53,46,.045); height:100%; }
.pill { display:inline-block; padding:5px 10px; border-radius:99px; background:#eaf2eb; color:#426d58; font-size:11px; font-weight:800; letter-spacing:.04em; }
div[data-testid="stImage"] img { border-radius:17px; }
footer {visibility:hidden;}
</style>
""", unsafe_allow_html=True)

# ---------- Database ----------
def db():
    con = sqlite3.connect(DB_PATH, check_same_thread=False)
    con.row_factory = sqlite3.Row
    return con

def init_db():
    with db() as con:
        con.execute("""CREATE TABLE IF NOT EXISTS users(
            id INTEGER PRIMARY KEY AUTOINCREMENT, email TEXT UNIQUE NOT NULL,
            name TEXT NOT NULL, password_hash TEXT NOT NULL, salt TEXT NOT NULL,
            created_at TEXT NOT NULL)""")
        con.execute("""CREATE TABLE IF NOT EXISTS pets(
            id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL,
            name TEXT NOT NULL, category TEXT NOT NULL, species TEXT NOT NULL,
            breed TEXT, age REAL, age_unit TEXT, gender TEXT, weight REAL,
            weight_unit TEXT, photo TEXT, notes TEXT, created_at TEXT NOT NULL)""")
        con.execute("""CREATE TABLE IF NOT EXISTS weight_logs(
            id INTEGER PRIMARY KEY AUTOINCREMENT, pet_id INTEGER NOT NULL,
            weight REAL NOT NULL, logged_on TEXT NOT NULL)""")

def hash_password(password, salt=None):
    salt = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 240000).hex()
    return digest, salt

def register(name, email, password):
    digest, salt = hash_password(password)
    try:
        with db() as con:
            con.execute("INSERT INTO users(name,email,password_hash,salt,created_at) VALUES(?,?,?,?,?)",
                        (name.strip(), email.strip().lower(), digest, salt, datetime.utcnow().isoformat()))
        return True
    except sqlite3.IntegrityError:
        return False

def login(email, password):
    with db() as con:
        user = con.execute("SELECT * FROM users WHERE email=?", (email.strip().lower(),)).fetchone()
    if not user: return None
    digest, _ = hash_password(password, user["salt"])
    return dict(user) if secrets.compare_digest(digest, user["password_hash"]) else None

def pets_for(user_id):
    with db() as con:
        return con.execute("SELECT * FROM pets WHERE user_id=? ORDER BY id DESC", (user_id,)).fetchall()

def pet_by_id(pet_id, user_id):
    with db() as con:
        return con.execute("SELECT * FROM pets WHERE id=? AND user_id=?", (pet_id,user_id)).fetchone()

def add_pet(user_id, values):
    with db() as con:
        con.execute("""INSERT INTO pets(user_id,name,category,species,breed,age,age_unit,gender,weight,weight_unit,photo,notes,created_at)
        VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)""", (user_id,*values,datetime.utcnow().isoformat()))

def save_weight(pet_id, weight):
    with db() as con:
        con.execute("INSERT INTO weight_logs(pet_id,weight,logged_on) VALUES(?,?,?)",
                    (pet_id, weight, date.today().isoformat()))

def weight_history(pet_id):
    with db() as con:
        return con.execute("SELECT weight,logged_on FROM weight_logs WHERE pet_id=? ORDER BY logged_on", (pet_id,)).fetchall()

init_db()

# ---------- Session ----------
if "user" not in st.session_state: st.session_state.user = None
if "page" not in st.session_state: st.session_state.page = "Overview"

# ---------- Helpers ----------
def section_title(kicker, title, desc=None):
    st.markdown(f'<div class="small-caps">{escape(kicker)}</div>', unsafe_allow_html=True)
    st.title(title)
    if desc: st.caption(desc)

def hero():
    st.markdown("""
    <div class="hero">
      <div class="small-caps">A little more love, every day</div>
      <h1>Care for every kind of companion.</h1>
      <p>One thoughtful place for your pets’ profiles, everyday wellbeing, nutrition notes and trusted care guidance.</p>
      <span class="pill">YOUR PET CARE COMPANION</span>
    </div>""", unsafe_allow_html=True)

def groq_answer(prompt, context=""):
    try:
        from groq import Groq
        key = st.secrets.get("GROQ_API_KEY", "")
        if not key:
            return "Your AI companion is almost ready. Add GROQ_API_KEY in Streamlit → App settings → Secrets to activate it."
        client = Groq(api_key=key)
        completion = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[
                {"role":"system","content":"You are Pet Station's careful, warm educational pet-care assistant. Give general information, ask clarifying questions when species or age matters, never diagnose, never prescribe medication, and recommend a licensed veterinarian for urgent, severe, or persistent symptoms. Do not invent precise feeding amounts or healthy weight ranges without reliable species/breed/age context. Be clear that advice is educational."},
                {"role":"user","content":(context + "\n\nQuestion: " + prompt).strip()}
            ],
            temperature=0.45, max_tokens=850
        )
        return completion.choices[0].message.content
    except Exception as e:
        return f"I couldn't reach the AI service just now. Please check your Groq key and app logs. ({type(e).__name__})"

# ---------- Authentication ----------
if not st.session_state.user:
    left, right = st.columns([1.05, .95], gap="large")
    with left:
        st.markdown("""
        <div class="hero" style="min-height:450px;display:flex;flex-direction:column;justify-content:center">
          <div class="small-caps">WELCOME TO PET STATION</div>
          <h1 style="font-size:2.8rem!important">Big love.<br>Better pet care.</h1>
          <p>A calmer, more beautiful way to keep your companions’ care in one place — from tiny paws to feathered friends.</p>
          <span class="pill">🐾 MADE FOR EVERY COMPANION</span>
        </div>""", unsafe_allow_html=True)
        st.markdown("<br><div class='small-caps'>A thoughtful space for pet parents, everywhere.</div>", unsafe_allow_html=True)
    with right:
        st.markdown("<div class='panel'>", unsafe_allow_html=True)
        st.markdown("### Your Pet Station")
        st.caption("Sign in to continue, or create your free account.")
        mode = st.segmented_control("Choose", ["Sign in","Create account"], default="Sign in", label_visibility="collapsed")
        if mode == "Create account":
            with st.form("register_form"):
                name = st.text_input("Your name")
                email = st.text_input("Email address")
                password = st.text_input("Create password", type="password")
                confirm = st.text_input("Confirm password", type="password")
                submitted = st.form_submit_button("Create my account", use_container_width=True)
            if submitted:
                if not name or not email or len(password)<8:
                    st.error("Please complete all fields. Password must be at least 8 characters.")
                elif password != confirm:
                    st.error("Your passwords do not match.")
                elif register(name,email,password):
                    st.success("Account created. Please sign in.")
                else:
                    st.error("An account with this email already exists.")
        else:
            with st.form("login_form"):
                email = st.text_input("Email address")
                password = st.text_input("Password", type="password")
                submitted = st.form_submit_button("Sign in", use_container_width=True)
            if submitted:
                user = login(email,password)
                if user:
                    st.session_state.user = user
                    st.rerun()
                else:
                    st.error("Email or password is incorrect.")
        st.markdown("</div>", unsafe_allow_html=True)
        st.caption("Your account is private to this app. Use a unique password.")
    st.stop()

user = st.session_state.user
pets = pets_for(user["id"])

# ---------- Sidebar ----------
with st.sidebar:
    st.markdown("<div style='font-family:Manrope;font-size:1.55rem;font-weight:800;color:#315843'>🐾 pet station</div>", unsafe_allow_html=True)
    st.caption("CARE, MADE BEAUTIFUL")
    st.markdown("---")
    pages = ["Overview","My Pets","Add a Pet","Nutrition & Care","Health Journal","AI Companion","Find a Vet"]
    for p in pages:
        if st.button(("✦  " if st.session_state.page==p else "　")+p, key="nav_"+p, use_container_width=True):
            st.session_state.page=p
            st.rerun()
    st.markdown("---")
    st.markdown(f"**Hello, {escape(user['name'])}**")
    st.caption(f"{len(pets)} companion{'s' if len(pets)!=1 else ''} in your care")
    if st.button("Sign out", use_container_width=True):
        st.session_state.user=None
        st.session_state.page="Overview"
        st.rerun()
    st.markdown("<br><div class='small-caps'>A softer way to care.</div>", unsafe_allow_html=True)

page = st.session_state.page

# ---------- Pages ----------
if page == "Overview":
    hero()
    st.write("")
    c1,c2,c3 = st.columns(3)
    c1.metric("My companions", len(pets), help="Pets saved to your account")
    c2.metric("Care space", "All in one", help="Profiles, nutrition and wellbeing")
    c3.metric("AI companion", "Ready" if st.secrets.get("GROQ_API_KEY","") else "Connect key", help="Groq-powered educational assistant")
    st.write("")
    a,b = st.columns([1.3,.7], gap="large")
    with a:
        section_title("YOUR LITTLE FAMILY","Meet your companions")
        if pets:
            cols=st.columns(min(3,len(pets)))
            for i,p in enumerate(pets):
                with cols[i%len(cols)]:
                    st.markdown('<div class="pet-card">',unsafe_allow_html=True)
                    if p["photo"] and os.path.exists(p["photo"]): st.image(p["photo"],use_container_width=True)
                    else: st.markdown("<div style='height:115px;border-radius:15px;background:linear-gradient(135deg,#e5f0e6,#f7e5d8);display:grid;place-items:center;font-size:48px'>🐾</div>",unsafe_allow_html=True)
                    st.markdown(f"**{escape(p['name'])}**")
                    st.caption(f"{escape(p['species'])} · {escape(p['category'])}")
                    if p["age"] is not None: st.caption(f"Age: {p['age']} {p['age_unit']}")
                    st.markdown('</div>',unsafe_allow_html=True)
        else:
            st.markdown('<div class="panel"><h3>Your pet story starts here.</h3><p>Add your first companion to create a personal care space.</p></div>',unsafe_allow_html=True)
            if st.button("＋ Add your first pet"):
                st.session_state.page="Add a Pet"; st.rerun()
    with b:
        st.markdown('<div class="panel"><div class="small-caps">A gentle reminder</div><h3>Small moments matter.</h3><p>Fresh water, daily movement, enrichment and regular veterinary care can make a meaningful difference to your companion’s wellbeing.</p><span class="pill">CARE TIP OF THE DAY</span></div>',unsafe_allow_html=True)
        st.write("")
        st.markdown('<div class="panel"><div class="small-caps">EXPLORE</div><h3>Need a little guidance?</h3><p>Ask the AI companion for general care information, or browse nutrition and care notes.</p></div>',unsafe_allow_html=True)

elif page == "My Pets":
    section_title("YOUR COMPANIONS","My Pets","Every companion has their own story. Keep their details close.")
    if not pets: st.info("You haven't added a pet yet. Choose “Add a Pet” in the sidebar to get started.")
    else:
        cols=st.columns(3)
        for i,p in enumerate(pets):
            with cols[i%3]:
                st.markdown('<div class="pet-card">',unsafe_allow_html=True)
                if p["photo"] and os.path.exists(p["photo"]): st.image(p["photo"],use_container_width=True)
                else: st.markdown("<div style='height:140px;border-radius:15px;background:#e7f0e8;display:grid;place-items:center;font-size:55px'>🐾</div>",unsafe_allow_html=True)
                st.markdown(f"### {escape(p['name'])}")
                st.caption(f"{escape(p['category'])} · {escape(p['species'])}")
                st.write(f"**Breed:** {escape(p['breed'] or 'Not added')}")
                st.write(f"**Age:** {p['age'] if p['age'] is not None else '—'} {p['age_unit'] or ''}")
                st.write(f"**Weight:** {p['weight'] if p['weight'] is not None else '—'} {p['weight_unit'] or ''}")
                if p["notes"]: st.caption(p["notes"])
                st.markdown('</div>',unsafe_allow_html=True)

elif page == "Add a Pet":
    section_title("A NEW FRIEND","Add a companion","A few details help you keep their care organised.")
    with st.form("add_pet_form",clear_on_submit=True):
        c1,c2=st.columns(2)
        with c1:
            name=st.text_input("Pet's name *",placeholder="e.g. Coco")
            category=st.selectbox("Category",["Animal","Bird","Other"])
            species=st.text_input("Species *",placeholder="e.g. Dog, Cat, Cockatiel")
            breed=st.text_input("Breed",placeholder="If known")
            age=st.number_input("Age",min_value=0.0,max_value=100.0,value=1.0,step=0.5)
            age_unit=st.selectbox("Age unit",["years","months"])
        with c2:
            gender=st.selectbox("Gender",["Not specified","Female","Male"])
            weight=st.number_input("Current weight",min_value=0.0,max_value=10000.0,value=0.0,step=0.1)
            weight_unit=st.selectbox("Weight unit",["kg","g","lb"])
            photo=st.file_uploader("Pet photograph",type=["png","jpg","jpeg","webp"])
            notes=st.text_area("Notes",placeholder="Personality, care needs, allergies to discuss with your vet…")
        submit=st.form_submit_button("Save pet profile",use_container_width=True)
    if submit:
        if not name.strip() or not species.strip(): st.error("Please add your pet's name and species.")
        else:
            photo_path=None
            if photo:
                safe_name=f"user{user['id']}_{secrets.token_hex(5)}_{Path(photo.name).name}"
                photo_path=str(UPLOAD_DIR/safe_name)
                with open(photo_path,"wb") as f: f.write(photo.getbuffer())
            add_pet(user["id"],(name.strip(),category,species.strip(),breed.strip(),age,age_unit,gender,weight if weight>0 else None,weight_unit,photo_path,notes.strip()))
            st.success(f"{name} has been added to your family.")
            st.rerun()

elif page == "Nutrition & Care":
    section_title("EVERYDAY WELLBEING","Nutrition & Care","Practical starting points — always adapt care to the species and your veterinarian’s advice.")
    t1,t2,t3=st.tabs(["Nutrition","Hydration","Care essentials"])
    with t1:
        st.markdown('<div class="panel"><h3>Food should fit the species.</h3><p>Choose a complete, species-appropriate diet. Life stage, size, activity, health and reproductive status can all affect nutritional needs.</p><span class="pill">NUTRITION NOTE</span></div>',unsafe_allow_html=True)
        st.warning("Avoid using a generic feeding amount for every animal. Check the food label and confirm an individual plan with a veterinarian, especially for birds, young pets or pets with medical conditions.")
        st.markdown("**Foods to keep away from pets**")
        st.write("Chocolate, xylitol-sweetened products, alcohol, grapes/raisins for dogs, onions and garlic can be dangerous to some pets. Toxicity varies by species; check with a veterinarian or animal poison service.")
    with t2:
        st.markdown('<div class="panel"><h3>Make fresh water easy to reach.</h3><p>Provide clean, fresh water appropriate to your pet’s species. Birds and small animals may need their water containers checked and cleaned frequently.</p></div>',unsafe_allow_html=True)
    with t3:
        for title,desc in [("Routine veterinary care","Keep preventive visits, dental care and parasite prevention appropriate to your pet."),("Enrichment & movement","Offer safe exercise, play, foraging, social contact and mental stimulation suited to the species."),("Safe environment","Remove hazards, secure windows and doors, and use species-appropriate housing and temperature.")]:
            st.markdown(f'<div class="panel"><h3>{title}</h3><p>{desc}</p></div><br>',unsafe_allow_html=True)

elif page == "Health Journal":
    section_title("WELLBEING NOTES","Health Journal","Record weight observations and keep an eye on changes over time.")
    if not pets: st.info("Add a pet first to start a health journal.")
    else:
        chosen=st.selectbox("Choose a companion",pets,format_func=lambda p:p["name"])
        st.markdown('<div class="panel"><div class="small-caps">CURRENT PROFILE</div><h3>'+escape(chosen["name"])+'</h3><p>Recorded weight: '+(str(chosen["weight"])+" "+str(chosen["weight_unit"]) if chosen["weight"] else "Not recorded")+'</p></div>',unsafe_allow_html=True)
        with st.form("weight_form"):
            new_weight=st.number_input(f"New weight ({chosen['weight_unit'] or 'kg'})",min_value=0.01,max_value=10000.0,value=float(chosen["weight"] or 1),step=0.1)
            save=st.form_submit_button("Add weight entry")
        if save:
            save_weight(chosen["id"],new_weight)
            st.success("Weight entry saved.")
            st.rerun()
        history=weight_history(chosen["id"])
        if history:
            import pandas as pd
            df=pd.DataFrame([dict(r) for r in history])
            df["logged_on"]=pd.to_datetime(df["logged_on"])
            st.line_chart(df.set_index("logged_on")["weight"])
            st.dataframe(df,use_container_width=True,hide_index=True)
        else: st.caption("Your weight history will appear here after your first entry.")
        st.caption("Weight trends are observations, not a diagnosis. Ask your veterinarian what range is healthy for your pet.")

elif page == "AI Companion":
    section_title("A FRIENDLY GUIDE","Ask the AI companion","General educational guidance for pet parents. Not a substitute for veterinary care.")
    if "chat" not in st.session_state: st.session_state.chat=[]
    if pets:
        selected=st.selectbox("Ask about a pet (optional)",["General question"]+pets,format_func=lambda x:x if isinstance(x,str) else x["name"])
        context=""
        if not isinstance(selected,str):
            context=f"Pet profile: name={selected['name']}; category={selected['category']}; species={selected['species']}; breed={selected['breed']}; age={selected['age']} {selected['age_unit']}; weight={selected['weight']} {selected['weight_unit']}."
    else:
        context=""
        st.info("You can add a pet profile to give the assistant more context.")
    if not st.secrets.get("GROQ_API_KEY",""):
        st.warning("AI is not connected yet. Add GROQ_API_KEY in Streamlit → App settings → Secrets to activate this feature.")
    for msg in st.session_state.chat:
        with st.chat_message(msg["role"]): st.markdown(msg["content"])
    prompt=st.chat_input("Ask about nutrition, behaviour or everyday care…")
    if prompt:
        st.session_state.chat.append({"role":"user","content":prompt})
        with st.chat_message("user"): st.markdown(prompt)
        with st.chat_message("assistant"):
            with st.spinner("Thinking with care…"):
                answer=groq_answer(prompt,context)
                st.markdown(answer)
        st.session_state.chat.append({"role":"assistant","content":answer})

elif page == "Find a Vet":
    section_title("LOCAL SUPPORT","Find a Vet or Pet Shop","Search for nearby services. Please verify opening hours, credentials and suitability directly.")
    place=st.text_input("City, area or postcode",placeholder="e.g. Karachi, Pakistan")
    kind=st.radio("I'm looking for",["Veterinary clinics","Pet shops"],horizontal=True)
    if place.strip():
        from urllib.parse import quote_plus
        term="veterinary clinic" if kind=="Veterinary clinics" else "pet shop"
        url=f"https://www.google.com/maps/search/{quote_plus(term+' near '+place)}"
        st.link_button("Open nearby results in Google Maps",url,use_container_width=True)
    else: st.caption("Enter your location to open a local map search.")
    st.info("For emergencies, contact a local emergency veterinary service directly rather than relying on online search results.")

st.markdown("<br><hr><div style='text-align:center;color:#87958b;font-size:.8rem'>PET STATION · CARE, MADE BEAUTIFUL · Built for every kind of companion 🐾</div>",unsafe_allow_html=True)
