import streamlit as st
import time, os
from utils.database_utils import get_all_products, save_product
from utils.blockchain_utils import Blockchain
from barcode import Code128
from barcode.writer import ImageWriter

st.set_page_config(page_title="Seller Dashboard", layout="wide")
st.title("🏪 Seller Dashboard")

# --- Session Check ---
if "user" not in st.session_state or not st.session_state.user:
    st.warning("⚠️ You must log in first.")
    st.page_link("app.py", label="⬅️ Go to Login Page")
    st.stop()

if st.session_state.user["role"] != "Seller":
    st.error("🚫 Access denied — only sellers allowed.")
    st.stop()

# --- Sidebar Info ---
with st.sidebar:
    st.write(f"👋 Hello, {st.session_state.user['name']}")
    if st.button("🚪 Logout"):
        st.session_state.user = None
        st.session_state.page = None
        st.success("Logged out successfully.")
        st.page_link("app.py", label="⬅️ Back to Login Page")
        st.stop()

# --- Blockchain ---
blockchain = Blockchain()

# --- Add Product Section ---
st.header("➕ Add New Product")

pname = st.text_input("Product Name")
pdesc = st.text_area("Description")
pprice = st.number_input("Price ($)", min_value=0.0, step=0.1)
pimg = st.text_input("Product Image URL")

if st.button("Add Product"):
    if not all([pname, pdesc, pprice]):
        st.error("Please fill all required fields.")
    else:
        barcode_id = f"{st.session_state.user['name'].replace(' ','').lower()}{int(time.time())}"
        os.makedirs("barcodes", exist_ok=True)
        barcode_path = f"barcodes/{barcode_id}.png"
        Code128(barcode_id, writer=ImageWriter()).save(barcode_path)

        product_data = {
            "seller": st.session_state.user["name"],
            "barcode": barcode_id,
            "name": pname,
            "desc": pdesc,
            "price": pprice,
            "image": pimg
        }
        blockchain.add_product(product_data)
        save_product(pname, pdesc, pprice, pimg, st.session_state.user["name"], barcode_id)

        st.image(barcode_path, caption="Generated Barcode", width=250)
        st.success("✅ Product successfully added to blockchain and marketplace.")

# --- Display Seller’s Products ---
st.header("📦 Your Uploaded Products")

all_products = get_all_products()
seller_products = [p for p in all_products if p[5] == st.session_state.user["name"]]

if not seller_products:
    st.info("No products uploaded yet.")
else:
    cols = st.columns(3)
    for i, p in enumerate(seller_products):
        with cols[i % 3]:
            st.image(p[4], use_container_width=True)
            st.markdown(f"**{p[1]}**  \n💲{p[3]}  \n🧾 `{p[6]}`")
