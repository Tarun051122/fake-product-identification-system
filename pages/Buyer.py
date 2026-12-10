import streamlit as st
import sys, os
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from utils.database_utils import get_all_products
from utils.blockchain_utils import Blockchain
from utils.helpers import clean_barcode_data, speak_text
from pyzxing import BarCodeReader


# --- Page Setup ---
st.set_page_config(page_title="Buyer Dashboard", layout="wide")
st.title("🛍️ Buyer Dashboard")

# --- Session & Role Validation ---
if "user" not in st.session_state or not st.session_state.user:
    st.warning("⚠️ You must log in from the main page first.")
    st.page_link("app.py", label="⬅️ Go to Login Page")
    st.stop()

if st.session_state.user["role"] != "Buyer":
    st.error("🚫 Access denied — only buyers allowed.")
    st.stop()

# --- Logout Button ---
with st.sidebar:
    st.write(f"👋 Hello, {st.session_state.user['name']}")
    if st.button("🚪 Logout"):
        st.session_state.user = None
        st.session_state.page = None
        st.success("Logged out successfully.")
        st.page_link("app.py", label="⬅️ Return to Login Page")
        st.stop()

# --- Load Blockchain & Data ---
blockchain = Blockchain()
products = get_all_products()

# --- Filters ---
st.sidebar.header("🔍 Filter Products")
search = st.sidebar.text_input("Search by Name")
seller_filter = st.sidebar.text_input("Filter by Seller")
min_price, max_price = st.sidebar.slider("Price Range", 0.0, 1000.0, (0.0, 1000.0))

filtered = [
    p for p in products
    if (search.lower() in p[1].lower())
    and (seller_filter.lower() in p[5].lower())
    and (min_price <= p[3] <= max_price)
]

# --- Product Grid ---
st.markdown(f"### Showing {len(filtered)} Products")

if not filtered:
    st.info("No products match your filters.")
else:
    cols = st.columns(3)
    for i, p in enumerate(filtered):
        product = {
            "seller": p[5],
            "barcode": p[6],
            "name": p[1],
            "desc": p[2],
            "price": p[3],
            "image": p[4],
        }
        with cols[i % 3]:
            st.image(p[4], use_container_width=True)
            st.markdown(f"**{p[1]}**  \n💲{p[3]}  \n👨‍💼 Seller: {p[5]}")
            if st.button(f"🔍 Verify {p[1]}", key=p[6]):
                ok, blk = blockchain.verify_product(product)
                if ok:
                    st.success("✅ Verified: Genuine Product")
                    st.caption(f"Blockchain entry: {blk['timestamp']}")
                    speak_text("This product is genuine.")
                else:
                    st.error("❌ Counterfeit Detected")
                    speak_text("This product is counterfeit.")

# --- Barcode Verification ---
st.divider()
st.subheader("📸 Upload or Scan Barcode for Verification")
img_file = st.file_uploader("Upload Barcode Image", type=["jpg", "jpeg", "png"])

if img_file:
    with tempfile.NamedTemporaryFile(delete=False, suffix=".png") as tmp:
        tmp.write(img_file.read())
        tmp_path = tmp.name

    reader = BarCodeReader()
    res = reader.decode(tmp_path)
    if res:
        code = clean_barcode_data(res[0]['parsed'])
        st.success(f"✅ Detected Barcode: {code}")
        prod = next((p for p in products if p[6] == code), None)
        if prod:
            ok, blk = blockchain.verify_product({
                "seller": prod[5],
                "barcode": prod[6],
                "name": prod[1],
                "desc": prod[2],
                "price": prod[3],
                "image": prod[4],
            })
            if ok:
                st.success(f"🎯 Verified Genuine Product: {prod[1]}")
                speak_text("This product is genuine.")
            else:
                st.error("⚠️ Counterfeit product!")
                speak_text("This product is counterfeit.")
        else:
            st.warning("No matching product found for this barcode.")
    else:
        st.error("No barcode detected in the uploaded image.")
