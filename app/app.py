import streamlit as st
import joblib
import numpy as np

# Load model and scaler
model = joblib.load('app/model.pkl')
scaler = joblib.load('app/scaler.pkl')

st.title("🛒 Customer Conversion Predictor")
st.write("Enter user behavior to predict the probability they'll make a purchase.")

# Input fields
total_views = st.number_input("Total Product Views", min_value=0, value=5)
total_carts = st.number_input("Total Cart Additions", min_value=0, value=1)
avg_price = st.number_input("Average Product Price ($)", min_value=0.0, value=100.0)
unique_products = st.number_input("Unique Products Viewed", min_value=0, value=3)
unique_categories = st.number_input("Unique Categories Browsed", min_value=0, value=2)

if st.button("Predict Conversion Probability"):
    features = np.array([[total_views, total_carts, avg_price, unique_products, unique_categories]])
    features_scaled = scaler.transform(features)
    
    probability = model.predict_proba(features_scaled)[0][1]
    prediction = model.predict(features_scaled)[0]
    
    st.metric("Conversion Probability", f"{probability * 100:.1f}%")
    
    if prediction == 1:
        st.success("✅ This user is likely to convert!")
    else:
        st.warning("⚠️ This user is unlikely to convert.")