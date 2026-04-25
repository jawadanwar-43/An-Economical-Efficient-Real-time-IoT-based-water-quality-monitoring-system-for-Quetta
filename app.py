import streamlit as st
import pandas as pd
import joblib
import requests

# 1. Page Configuration
st.set_page_config(page_title="WQI System - Quetta", layout="wide")

# 2. Load ML Assets
@st.cache_resource
def load_assets():
    model = joblib.load('wqi_model.pkl')
    scaler = joblib.load('scaler.pkl')
    return model, scaler

model, scaler = load_assets()

# 3. Main Header
st.title("An Economical & Efficient Real-time IoT based water quality monitoring system for Quetta")
st.markdown("---")

# 4. Sidebar - IoT Connection Settings
st.sidebar.header("📡 IoT Connection Settings")
# ADDED THESE TWO LINES SO YOU CAN CONNECT LIVE:
ts_channel_id = st.sidebar.text_input("ThingSpeak Channel ID", "")
ts_read_key = st.sidebar.text_input("ThingSpeak Read API Key", "", type="password")

st.sidebar.markdown("---")
st.sidebar.header("🕹️ Control Panel")
data_mode = st.radio("Select Data Source:", ("Manual Entry", "Live IoT Data (ThingSpeak)"))

# 5. Data Handling Logic
if data_mode == "Manual Entry":
    st.sidebar.subheader("📝 Manual Entry")
    temp = st.sidebar.number_input("Temp (°C)", 0.0, 50.0, 25.0)
    ph = st.sidebar.number_input("pH Level", 0.0, 14.0, 7.0)
    tds = st.sidebar.number_input("TDS (mg/L)", 0.0, 5000.0, 300.0)
    do = st.sidebar.number_input("Dissolved Oxygen (mg/L)", 0.0, 20.0, 8.0)
else:
    if st.sidebar.button("Fetch Live Data"):
        if ts_channel_id == "" or ts_read_key == "":
            st.sidebar.warning("Please enter Channel ID and API Key above.")
            temp, ph, tds, do = 25.0, 7.0, 300.0, 8.0
        else:
            try:
                # API Call to ThingSpeak
                url = f"https://api.thingspeak.com/channels/{ts_channel_id}/feeds.json?api_key={ts_read_key}&results=1"
                response = requests.get(url).json()
                latest_feed = response['feeds'][0]
                
                # Fetching values (Ensure Field 1=Temp, 2=pH, 3=TDS, 4=DO in ThingSpeak)
                temp = float(latest_feed['field1'])
                ph = float(latest_feed['field2'])
                tds = float(latest_feed['field3'])
                do = float(latest_feed['field4'])
                st.sidebar.success("✅ IoT Data Received!")
            except Exception as e:
                st.sidebar.error(f"IoT Connection Failed: {e}")
                temp, ph, tds, do = 25.0, 7.0, 300.0, 8.0
    else:
        # Default starting values
        temp, ph, tds, do = 25.0, 7.0, 300.0, 8.0

# 6. Analysis and Safety Logic
if st.button("Analyze"):
    # A. ML Prediction
    input_df = pd.DataFrame([[temp, ph, tds, do]], columns=['temp', 'ph', 'tds', 'do'])
    scaled_input = scaler.transform(input_df)
    wqi_score = model.predict(scaled_input)[0]
    
    # B. WHO Parameter Compliance (Strict Limits)
    st.subheader("🚩 WHO Parameter Compliance")
    col1, col2, col3, col4 = st.columns(4)
    
    with col1: # pH Standard: 6.5 - 8.5
        if 6.5 <= ph <= 8.5:
            st.success(f"pH: {ph} (Safe)")
            ph_pass = True
        else:
            st.error(f"pH: {ph} (Unsafe)")
            ph_pass = False
            
    with col2: # TDS Standard: Acceptable limit is 500mg/L
        if tds <= 500:
            st.success(f"TDS: {tds} (Safe)")
            tds_pass = True
        else:
            st.error(f"TDS: {tds} (Unsafe)")
            tds_pass = False
            
    with col3: # DO Standard: Minimum 5.0
        if do >= 5.0:
            st.success(f"DO: {do} (Safe)")
            do_pass = True
        else:
            st.error(f"DO: {do} (Unsafe)")
            do_pass = False
            
    with col4:
        st.info(f"Temp: {temp}°C")

    # C. Final Safety Verdict
    st.markdown("---")
    is_safe = (ph_pass and tds_pass and do_pass and wqi_score < 100)
    
    v1, v2 = st.columns([1, 2])
    v1.metric("Predicted WQI", f"{wqi_score:.2f}")
    
    if is_safe:
        v2.success("✅ DRINKABLE: Meets safety standards for Quetta residents.")
    else:
        v2.error("❌ NOT DRINKABLE: High risk detected. Treatment required.")

    # D. WHO Treatment Advice
    st.subheader("📋 Recommended Treatment")
    if not tds_pass: st.warning("- **Reverse Osmosis (RO):** Necessary to reduce total dissolved solids.")
    if not ph_pass: st.warning("- **pH Neutralizer:** Acidic/Alkaline levels require chemical balancing.")
    if not do_pass: st.warning("- **Aeration:** Increase oxygen to remove organic contaminants.")

st.sidebar.markdown("---")
st.sidebar.info("Locality: Quetta, Balochistan")