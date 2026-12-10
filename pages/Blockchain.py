import streamlit as st
from utils.blockchain_utils import Blockchain

st.set_page_config(page_title="Blockchain Explorer", layout="wide")
st.title("🔗 Blockchain Explorer")

bc = Blockchain()
for block in bc.chain:
    st.json(block)
