import streamlit as st
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import folium
from folium.raster_layers import ImageOverlay
from streamlit_folium import st_folium

st.set_page_config(page_title="Biosignature Analysis Pipeline", layout="centered")
st.title("NUNC NUNTIO")
st.write(
    "Use our digital twin to simulate and visualize your data :)")

st.write("Follow the steps below to calculate past concentrations and simulate biogenicity levels.")

def calculate_past_c(current_c, Ea, T, t_past):
     t_past_second = t_past*365.25*24*3600
     ln_k = np.log(1e12) - (Ea / (8.314 * T))
     k = np.exp(ln_k)
     ln_C0 = np.log(current_c) + (k * t_past_second)
     return np.exp(ln_C0)



# --- step 1 ------
st.header("Step 1 : Travel to the past")
st.write("Input your environmental data to estimate the past concentration!")
st.write("*Note: To see significant concentration changes in this simulation, try lowering the Activation Energy ($E_a$) or increasing the Temperature ($T$) to simulate warmer, 'wet Mars' periods.*")
st.write("(Using carbon as a simulation)")

col1, col2 = st.columns(2)
with col1:
     current_c = st.number_input("Current Concentration (ppm)", value=10.0)
     Ea_input = st.number_input("Ea", value=950000.0)
with col2:
     T_input = st.number_input("T (K)", value=210.0)
     t_past_input = st.number_input("time past (Year))", value=3500000000)

c_past = 0.0

if st.button("start calculation"):
    try:
        c_past = calculate_past_c(current_c, Ea_input, T_input, t_past_input)
        st.session_state['c_past_result'] = c_past

        with st.container():
            st.divider()
            st.subheader("Calculate Result")
            st.metric(label="Predicted past Concentration (c_past)", value=f"{c_past:.2e}")
            st.info(f"At Ea={Ea_input}, T={T_input}, the simulated past concentration is  {c_past:.2f}")
            
    except Exception as e:
        st.error(f"Calculation Error: {e}")
        st.write("Tip: Values night be too large (Overflow). Check your Ea or T and try again.")

if'c_past_result' in st.session_state:
    st.success(f"Ready for Step 2 Simulation using C0 = {st.session_state['c_past_result']:.2f}")

#--------------- step2--------------
st.header("Step 2: Biogenicity Simulation")
st.write("Using the calculated Past Concentration to run isotope and EE% simulations.")
st.write("Visualizing data based on the Glavin et al. (2020) framework.")
st.info("""
** Scoring Logic & Framework (Glavin et al., 2020):**
The biogenicity score is calculated using a **Triple-Criteria Framework** to distinguish true biological signatures from abiotic 'noise' found in meteorites:
1. **Light Isotopic Composition (40%):** Terrestrial biology prefers light isotopes ($^{12}C$) due to kinetic isotope effects[cite: 509, 511]. Abiotic meteoritic material is typically 'heavy'.
2. **Chiral Asymmetry (30%):** Significant Enantiomeric Excess (EE%) indicates symmetry breaking. Note: Abiotic processes can also produce EE% up to 60-100% (e.g., Tagish Lake or Murchison sugar acids).
3. **Simple Isomer Distribution (30%):** Biotic systems use a very limited set of specific structural isomers (e.g., 20 amino acids) compared to the thousands found in meteorites.
""")

past_C_input = st.number_input("Simulated Past Concentration (ppm)", value=float(c_past))

col3, col4, col5 = st.columns(3)
with col3:
    obs_d13C = st.number_input("Observed δ13C (‰)", value=-44.0)
    n_runs = st.select_slider("Simulation Runs", options=[100, 500, 1000, 3600, 5000], value=3600)
with col4:
    obs_ee = st.number_input("Observed EE (%)", value=44.0)
with col5:
    is_simple = st.toggle('Simple Isomer Distribution?')

#e04dj94z/ 2ul4xk7


d_bio = np.random.normal(-29.5, 10, n_runs)
e_bio = np.random.normal(90, 5, n_runs)
d_non = np.random.normal(25, 12, n_runs)
e_non = np.random.uniform(0,60,n_runs)

   
ci_d = np.percentile(d_bio, [2.5, 97.5])
ci_e = np.percentile(e_bio, [2.5, 97.5])
    
match_d = ci_d[0] <= obs_d13C <= ci_d[1]
match_e = ci_e[0] <= obs_ee <= ci_e[1]
    

st.subheader("Visualization Results")
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 5))
    
# Isotope Plot
sns.kdeplot(d_bio, ax=ax1, fill=True, color="forestgreen", label="Biotic")
sns.kdeplot(d_non, ax=ax1, fill=True, color="gray", label="Abiotic")
ax1.axvline(obs_d13C, color="red", linestyle="--", label=f"Obs: {obs_d13C}")
ax1.set_xlim(-100, 100)
ax1.set_title("Carbon Isotope Distribution")
ax1.set_xlabel("delta_13C (per mil)")
ax1.legend()

# EE Plot
sns.kdeplot(e_bio, ax=ax2, fill=True, color="royalblue", label="Biotic")
sns.kdeplot(e_non, ax=ax2, fill=True, color="orange", label="Abiotic")
ax2.axvline(obs_ee, color="red", linestyle="--", label=f"Obs: {obs_ee}")
ax2.set_xlim(0, 100)
ax2.set_title("EE% Distribution")
ax2.set_xlabel("EE (%)")
ax2.legend()
    
st.pyplot(fig)



# 4. Confidence Score Display
score = 5 # Base score 

# A. Isotope Weight (40%) threshold for 'light' carbon
if obs_d13C < 10: # Light isotopic composition 
    score += 40
    iso_status = "Biotic-like (Light) "
else:
    iso_status = "Abiotic-like (Heavy)"

# B. Chiral Asymmetry (30%) 
# >20% ee exists abiotically 
if obs_ee > 20:
    score += 20
    if obs_ee > 80: score += 10 # Extremely high asymmetry 

# C. Distribution Complexity (25%)
if is_simple:
    score +=30

st.write(f"### Final Confidence Score: **{score}%**")
if score >= 85:
    st.success("Level 4: Strong Evidence of Biosignature")
elif score >= 60:
    st.info("Level 3: Moderate Evidence")
elif score>= 35:
    st.warning("Level 2: Low Evidence")
else:
    st.error("Level 1: Likely Abiotic")

if obs_d13C > 20 and obs_ee > 50:
    st.warning(" **Abiotic Enrichment Detected**: High EE with heavy isotopes suggests a non-biological origin similar to carbonaceous meteorites.")
elif score >= 85:
    st.success(" **Level 4: High Confidence**. Sample meets all three biotic criteria.")
elif score >= 60:
    st.info("Level 3: Moderate Confidence. Potential biosignature with significant degradation.")
else:
    st.error("Level 1-2: Likely Abiotic background.")

# 5. Heatmap (Probability Density)

st.subheader("Probability Heatmap")
with st.spinner("Generating Heatmap..."):
    sim_d, sim_e = np.random.normal(-29.5, 5, n_runs), np.random.normal(99, 5, n_runs)
    fig2, ax_h = plt.subplots()
    sns.histplot(x=sim_d, y=sim_e, bins=30, cmap="viridis", cbar=True, ax=ax_h)
    ax_h.scatter(obs_d13C, obs_ee, color='red', marker='*', s=200, label="Your Sample")
    ax_h.set_xlim(-100, 100)
    ax_h.set_ylim(0, 110)
    ax_h.set_title("Biogenic Probability Heatmap")
    ax_h.set_xlabel("delta_13C (‰)")
    ax_h.set_ylabel("EE (%)")
    ax_h.legend()

    st.pyplot(fig2)

#--------step3----------------
st.header("Step3: Biosignature Distribution Map")
st.write("Visualizing confidence levels across the Jezero Crater terrain (Perseverance is exploring Jezero Crater).")

lons = [77.4, 77.5, 77.6, 77.45, 77.7]
lats = [18.4, 18.5, 18.3, 18.45, 18.35]
probs = [0.05, 0.65, 0.95, 0.65, 0.35]

col_m1, col_m2 = st.columns(2)
with col_m1:
    curr_lat = st.number_input("Current Latitude (Mars,planetocentric)", value=18.27)
with col_m2:
    curr_lon = st.number_input("Current Longitude (Mars)", value=77.45)
    st.info("Assumptions: Coordinate Reference System (CRS)-- All data is processed using the Mars 2000 Sphere (or Spheroid) with Planetocentric Latitudes and East Longitudes (0°~360°).")

jezero_lat = 18.466
jezero_lon = 77.43

m = folium.Map(
    location=[jezero_lat, jezero_lon],   
    zoom_start=10,                       
    tiles=None,                          
    attr="NASA Mars Trek",
    min_zoom=0,
    max_zoom=15,                         
    zoom_control=True
)


img_url = 'https://d9-wret.s3.us-west-2.amazonaws.com/assets/palladium/production/s3fs-public/styles/full_width/public/media/images/M20_JezeroCrater_CTXDEM_mosaic_20m.jpg'
ImageOverlay(
    image=img_url,
    bounds=[[17.58, 76.99], [19.29, 78.58]],
    opacity=0.7,
    name='Jezero MOLA/CTX',
    min_zoom=10,             
    max_zoom=18,
).add_to(m)

folium.LayerControl().add_to(m)

for lon, lat, prob in zip(lons, lats, probs):
    # >=60% Orange, 35~59% Green, <35% Grey
    color = 'orange' if prob >= 0.60 else 'green' if prob >= 0.35 else 'grey'
    
    folium.CircleMarker(
        location=[lat, lon],
        radius=prob * 25,
        color=color,
        fill=True,
        fill_opacity=0.7,
        popup=(f"<b>Confidence:</b> {prob*100:.1f}%<br>"
               f"Status: {'Biotic' if prob > 0.65 else 'Ambiguous'}")
    ).add_to(m)


folium.Marker([curr_lat, curr_lon], popup="Your Current Position", icon=folium.Icon(color='red', icon='info-sign')).add_to(m)

folium.LayerControl().add_to(m)


st.info("""
**Map Legend:**
* 🟠 Orange Circle: High Confidence (level 3~4)
* 🟢 Green Circle: Moderate Confidence (level 2 )
* ⚪ Grey Circle: Low Confidence (level 1)
* 📍 Red Marker: Your current location
Confidence scores are hypothetical and adjustable.
""")

st_folium(m, width=1000, height=600)
