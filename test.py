import streamlit as st
import hashlib, json, os, time, sqlite3, pyttsx3
from datetime import datetime
from barcode import Code128
from barcode.writer import ImageWriter
from pyzxing import BarCodeReader
from PIL import Image
import tempfile
from pathlib import Path

# ------------------ CONFIG ------------------
st.set_page_config(page_title="Anti-Counterfeit Marketplace", layout="wide")
DB_PATH = "marketplace.db"
BLOCKCHAIN_FILE = "blockchain_data.json"
BARCODE_DIR = "barcodes"
os.makedirs(BARCODE_DIR, exist_ok=True)

# ------------------ INIT DATABASE ------------------
def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("""CREATE TABLE IF NOT EXISTS users(
                 id INTEGER PRIMARY KEY AUTOINCREMENT,
                 name TEXT, email TEXT, password TEXT, role TEXT)""")
    c.execute("""CREATE TABLE IF NOT EXISTS products(
                 id INTEGER PRIMARY KEY AUTOINCREMENT,
                 name TEXT, description TEXT,
                 price REAL, image TEXT, seller TEXT,
                 barcode TEXT, timestamp TEXT, barcode_img TEXT)""")
    conn.commit(); conn.close()

def add_user(name, email, password, role):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("INSERT INTO users(name,email,password,role) VALUES(?,?,?,?)",
              (name, email, password, role))
    conn.commit(); conn.close()

def get_user(email, password):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT * FROM users WHERE email=? AND password=?", (email, password))
    user = c.fetchone(); conn.close(); return user

def save_product(name, desc, price, image, seller, barcode, barcode_img):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    c.execute("""INSERT INTO products(name,description,price,image,seller,barcode,timestamp,barcode_img)
                 VALUES(?,?,?,?,?,?,?,?)""",
              (name, desc, price, image, seller, barcode, ts, barcode_img))
    conn.commit(); conn.close()

def get_all_products():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT * FROM products")
    rows = c.fetchall(); conn.close()
    return rows

def delete_product(product_id):
    """Delete a product by ID (and its barcode image)"""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT barcode_img FROM products WHERE id=?", (product_id,))
    row = c.fetchone()
    if row and row[0] and os.path.exists(row[0]):
        try:
            os.remove(row[0])
        except Exception:
            pass
    c.execute("DELETE FROM products WHERE id=?", (product_id,))
    conn.commit(); conn.close()

# ------------------ BLOCKCHAIN ------------------
def hash_data(data: str) -> str:
    return hashlib.sha256(data.encode()).hexdigest()

def init_blockchain():
    if not os.path.exists(BLOCKCHAIN_FILE):
        json.dump([], open(BLOCKCHAIN_FILE, "w"))
    try:
        chain = json.load(open(BLOCKCHAIN_FILE))
    except:
        chain = []
    if not chain:
        create_block("0")
    return chain

def create_block(previous_hash, product_hash=None, product_data=None):
    chain = json.load(open(BLOCKCHAIN_FILE))
    block = {
        "index": len(chain) + 1,
        "timestamp": str(datetime.now()),
        "product_hash": product_hash,
        "product_data": product_data,
        "previous_hash": previous_hash,
    }
    chain.append(block)
    json.dump(chain, open(BLOCKCHAIN_FILE, "w"), indent=4)
    return block

def get_last_hash():
    chain = json.load(open(BLOCKCHAIN_FILE))
    return chain[-1]["product_hash"] if chain else "0"

def add_product_to_blockchain(product_data):
    product_str = json.dumps(product_data, sort_keys=True)
    product_hash = hash_data(product_str)
    prev_hash = get_last_hash()
    create_block(prev_hash, product_hash, product_data)
    return product_hash

def verify_product_blockchain(product_data):
    product_str = json.dumps(product_data, sort_keys=True)
    product_hash = hash_data(product_str)
    chain = json.load(open(BLOCKCHAIN_FILE))
    for block in chain:
        if block["product_hash"] == product_hash:
            return True, block
    return False, None

# ------------------ HELPERS ------------------
def speak(text):
    """Safe speech output for Windows + Streamlit"""
    try:
        import pyttsx3
        engine = pyttsx3.init(driverName='sapi5')
        engine.setProperty('rate', 180)
        engine.setProperty('volume', 0.9)
        engine.say(text)
        engine.runAndWait()
    except Exception as e:
        print("Speech error:", e)

def clean_barcode_data(data):
    if isinstance(data, bytes):
        data = data.decode("utf-8")
    return str(data).strip().replace("b'", "").replace("'", "")

# ------------------ INIT ------------------
init_db()
init_blockchain()
if "user" not in st.session_state:
    st.session_state.user = None
if "cart" not in st.session_state:
    st.session_state.cart = []
if "active_tab" not in st.session_state:
    st.session_state.active_tab = "market"

# ------------------ AUTH PAGE ------------------
if st.session_state.user is None:
    st.image("https://cdn-icons-png.flaticon.com/512/5234/5234245.png", width=100)
    st.title("🛡️ Anti-Counterfeit Blockchain Marketplace")
    menu = st.radio("Menu", ["Login", "Register"], horizontal=True)

    if menu == "Register":
        st.subheader("🧾 Register New Account")
        name = st.text_input("Full Name")
        email = st.text_input("Email")
        password = st.text_input("Password", type="password")
        role = st.selectbox("Role", ["Seller", "Buyer"])
        if st.button("Register"):
            if all([name, email, password]):
                add_user(name, email, password, role)
                st.success("✅ Registration successful! Please login now.")
            else:
                st.error("Please fill all fields before registering.")

    else:
        st.subheader("🔐 Login")
        email = st.text_input("Email")
        password = st.text_input("Password", type="password")
        if st.button("Login"):
            user = get_user(email, password)
            if user:
                st.session_state.user = {"name": user[1], "email": user[2], "role": user[4]}
                st.success(f"Welcome {user[1]} ({user[4]})!")
                st.rerun()
            else:
                st.error("❌ Invalid credentials.")

# ------------------ SELLER PAGE ------------------
elif st.session_state.user["role"] == "Seller":
    st.title(f"🏪 Seller Dashboard — {st.session_state.user['name']}")
    if st.button("🚪 Logout"):
        st.session_state.user = None
        st.success("Logged out successfully.")
        st.rerun()

    st.header("➕ Add New Product")
    pname = st.text_input("Product Name")
    pdesc = st.text_area("Description")
    pprice = st.number_input("Price ($)", min_value=0.0, step=0.1)
    pimg = st.text_input("Product Image URL")

    if st.button("Add Product"):
        if not all([pname, pdesc, pprice]):
            st.error("Please fill all fields.")
        else:
            barcode_id = f"{st.session_state.user['name'].replace(' ', '').lower()}{int(time.time())}"
            barcode_file = Code128(barcode_id, writer=ImageWriter())
            barcode_path = Path(f"{BARCODE_DIR}/{barcode_id}")
            barcode_file.save(str(barcode_path))
            barcode_img_path = str(barcode_path) + ".png"

            product_data = {
                "seller": st.session_state.user["name"],
                "barcode": barcode_id,
                "name": pname,
                "desc": pdesc,
                "price": pprice,
                "image": pimg
            }
            add_product_to_blockchain(product_data)
            save_product(pname, pdesc, pprice, pimg, st.session_state.user["name"], barcode_id, barcode_img_path)
            st.image(barcode_img_path, caption="Generated Barcode", width=250)
            st.success("✅ Product added and recorded on blockchain!")

    st.divider()
    st.header("📦 Your Products")
    products = get_all_products()
    my_products = [p for p in products if p[5] == st.session_state.user["name"]]
    if not my_products:
        st.info("No products added yet.")
    else:
        for p in my_products:
            with st.container():
                cols = st.columns([2, 1])
                with cols[0]:
                    st.image(p[4] or "https://via.placeholder.com/300x200.png?text=No+Image", width='stretch')
                    if p[8]:
                        st.image(p[8], caption="Barcode", width=200)
                    st.markdown(f"### {p[1]}")
                    st.write(p[2])
                    st.markdown(f"💲 **{p[3]}**")
                    st.caption(f"🧾 Barcode: `{p[6]}`")
                with cols[1]:
                    if st.button("🗑 Delete Product", key=f"del_{p[0]}"):
                        delete_product(p[0])
                        st.success(f"Deleted {p[1]}")
                        st.rerun()
                st.divider()

# ------------------ BUYER PAGE ------------------
elif st.session_state.user["role"] == "Buyer":
    st.title(f"🛍️ Buyer Dashboard — {st.session_state.user['name']}")
    if st.button("🚪 Logout"):
        st.session_state.user = None
        st.session_state.cart = []
        st.success("Logged out successfully.")
        st.rerun()

    blockchain = init_blockchain()
    products = get_all_products()

    tab_market, tab_verify, tab_cart = st.tabs(["🛒 Marketplace", "✅ Verify Barcode", "🧾 My Cart"])

    # ----------- MARKETPLACE TAB -----------
    with tab_market:
        st.sidebar.header("🔍 Filters")
        search = st.sidebar.text_input("Search by Name")
        seller_filter = st.sidebar.text_input("Filter by Seller")
        min_price, max_price = st.sidebar.slider("Price Range ($)", 0.0, 100000.0, (0.0, 100000.0))

        filtered = [p for p in products if
                    (search.lower() in p[1].lower())
                    and (seller_filter.lower() in p[5].lower())
                    and (min_price <= p[3] <= max_price)]

        st.markdown(f"### Showing {len(filtered)} Products")
        for p in filtered:
            with st.container():
                cols = st.columns([2, 1])
                with cols[0]:
                    st.image(p[4] or "https://via.placeholder.com/300x200.png?text=No+Image", width='stretch')
                    st.markdown(f"### {p[1]}")
                    st.write(p[2])
                    st.markdown(f"💲 **{p[3]}**")
                    st.caption(f"👨‍💼 Seller: {p[5]}")
                with cols[1]:
                    if p[8]:
                        st.image(p[8], caption="Barcode", width=180)

                if st.button(f"🧾 Verify Product", key=p[6]):
                    product = {"seller": p[5], "barcode": p[6], "name": p[1], "desc": p[2],
                               "price": p[3], "image": p[4]}
                    ok, blk = verify_product_blockchain(product)
                    if ok:
                        st.success("✅ Verified Genuine Product")
                        st.caption(f"🕒 Blockchain Timestamp: {blk['timestamp']}")
                        speak("This product is genuine.")
                        if st.button("🛒 Add to Cart", key="cart_" + p[6]):
                            item = {"name": p[1], "price": p[3], "image": p[4], "seller": p[5]}
                            if item not in st.session_state.cart:
                                st.session_state.cart.append(item)
                            st.session_state.active_tab = "cart"
                            st.rerun()
                    else:
                        st.error("❌ Counterfeit detected!")
                        speak("This product is counterfeit.")
                st.divider()

    # ----------- VERIFY BARCODE TAB -----------
    # ----------- VERIFY BARCODE TAB -----------
    # ----------- VERIFY BARCODE TAB -----------
    with tab_verify:
        st.subheader("📸 Verify Barcode Before Purchase")

        imgf = st.file_uploader("Upload barcode image", type=["jpg", "jpeg", "png"])

        if imgf:
            with tempfile.NamedTemporaryFile(delete=False, suffix=".png") as tmp:
                tmp.write(imgf.read())
                tmp_path = tmp.name

            reader = BarCodeReader()
            res = reader.decode(tmp_path)

            if res:
                # Handle multiple possible key names from pyzxing
                barcode_data = res[0].get("parsed") or res[0].get("text") or res[0].get("raw") or ""
                code = clean_barcode_data(barcode_data)

                if not code:
                    st.error("🚫 Could not read barcode content.")
                else:
                    st.success(f"✅ Detected Barcode: {code}")

                    # find product in DB
                    prod = next((p for p in products if p[6] == code), None)

                    if prod:
                        ok, blk = verify_product_blockchain({
                            "seller": prod[5],
                            "barcode": prod[6],
                            "name": prod[1],
                            "desc": prod[2],
                            "price": prod[3],
                            "image": prod[4],
                        })

                        if ok:
                            st.success(f"✅ Verified Genuine Product: {prod[1]}")
                            st.image(prod[4], caption="Product Image", width=300)
                            if prod[8]:
                                st.image(prod[8], caption="Barcode", width=200)
                            speak("This product is genuine.")
                            if st.button("🛒 Add to Cart", key="add_" + code):
                                item = {"name": prod[1], "price": prod[3], "image": prod[4], "seller": prod[5]}
                                if item not in st.session_state.cart:
                                    st.session_state.cart.append(item)
                                st.session_state.active_tab = "cart"
                                st.rerun()
                        else:
                            st.error("⚠️ Blockchain mismatch — Counterfeit detected!")
                            speak("Warning! This product is counterfeit.")
                    else:
                        st.error("❌ Fake product identified! No record found on blockchain or database.")
                        speak("Fake product identified. This barcode does not exist.")
            else:
                st.error("🚫 No barcode found in the uploaded image.")

    # ----------- CART TAB -----------
    with tab_cart:
        st.subheader("🧾 My Cart Summary")
        if not st.session_state.cart:
            st.info("🛒 Your cart is empty.")
        else:
            total = sum(item["price"] for item in st.session_state.cart)
            for i, item in enumerate(st.session_state.cart):
                cols = st.columns([1, 3, 1])
                with cols[0]:
                    st.image(item["image"] or "https://via.placeholder.com/150x100.png", width=120)
                with cols[1]:
                    st.markdown(f"**{item['name']}** — 💲{item['price']}")
                    st.caption(f"Seller: {item['seller']}")
                with cols[2]:
                    if st.button("❌ Remove", key=f"remove_{i}"):
                        st.session_state.cart.pop(i)
                        st.rerun()
                st.divider()
            st.markdown(f"### 🧮 Total: **${total:.2f}**")
            if st.button("✅ Proceed to Checkout"):
                st.success("🎉 Checkout complete! Thank you for your purchase.")
                st.session_state.cart.clear()
