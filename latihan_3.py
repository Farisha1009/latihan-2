import streamlit as st
import pandas as pd
import geopandas as gpd
from shapely.geometry import Polygon
import folium
from streamlit_folium import st_folium
import math
import os
from folium.features import DivIcon
from folium.plugins import Fullscreen
from pyproj import Transformer

# --- 1. PENGURUSAN LOGIN & SESSION ---
if 'users' not in st.session_state:
    st.session_state.users = {
        "1": {"nama": "Farisha", "pass": "Admin123"},
        "2": {"nama": "Fadwani", "pass": "Admin123"},
        "3": {"nama": "Fatin", "pass": "Admin123"}
    }

if 'logged_in' not in st.session_state:
    st.session_state.logged_in = False

if 'page' not in st.session_state:
    st.session_state.page = "main"

def login_page():
    st.markdown("<style>.stApp { background-color: #1e2130; }</style>", unsafe_allow_html=True)
    col1, col2, col3 = st.columns([1,2,1])
    with col2:
        st.markdown("<h2 style='text-align: center; color: white;'>🔐 Log Masuk Web GIS</h2>", unsafe_allow_html=True)
        user_id = st.text_input("ID Pengguna")
        password = st.text_input("Kata Laluan", type="password")
        if st.button("Masuk", use_container_width=True):
            if user_id in st.session_state.users and st.session_state.users[user_id]['pass'] == password:
                st.session_state.logged_in = True
                st.session_state.user_id = user_id
                st.session_state.current_user = st.session_state.users[user_id]['nama']
                st.rerun()
            else:
                st.error("ID atau Kata Laluan Salah!")

if not st.session_state.logged_in:
    login_page()
    st.stop()

# --- 2. KONFIGURASI ANTARAMUKA (CSS) ---
st.set_page_config(page_title="PUO GIS - Pro", layout="wide")

st.markdown("""
    <style>
    .profile-card {
        background: linear-gradient(135deg, #00acee, #0072ff);
        padding: 15px;
        border-radius: 12px;
        text-align: center;
        color: white;
        margin-bottom: 20px;
    }
    </style>
""", unsafe_allow_html=True)

# --- 3. MODAL TUKAR KATA LALUAN ---
if st.session_state.page == "change_password":
    st.title("🔑 Tukar Kata Laluan")
    old_p = st.text_input("Kata Laluan Lama", type="password")
    new_p = st.text_input("Kata Laluan Baru", type="password")
    if st.button("Simpan Kata Laluan Baru"):
        if old_p == st.session_state.users[st.session_state.user_id]['pass']:
            st.session_state.users[st.session_state.user_id]['pass'] = new_p
            st.success("Kata laluan berjaya dikemaskini!")
            st.session_state.page = "main"
            st.rerun()
        else:
            st.error("Kata laluan lama salah!")
    if st.button("Kembali"):
        st.session_state.page = "main"
        st.rerun()
    st.stop()

# --- 4. HEADER UTAMA ---
logo_path = "logo.png"
col_logo, col_title = st.columns([1, 4])
with col_logo:
    if os.path.exists(logo_path):
        st.image(logo_path, width=200)
    else:
        st.info("💡 Tip: Letakkan 'logo.png' dalam folder projek.")

with col_title:
    st.markdown("<h2 style='text-align: center;'>Web GIS - Politeknik Ungku Omar</h2>", unsafe_allow_html=True)
    st.markdown("<p style='text-align: center; color: gray;'>Sistem Unjuran: Cassini-Soldner (EPSG:4390)</p>", unsafe_allow_html=True)

# --- 5. SIDEBAR ---
st.sidebar.markdown(f"""
    <div class="profile-card">
        <img src="https://www.w3schools.com/howto/img_avatar.png" width="60" style="border-radius:50%; border:2px solid white;">
        <h3 style="margin:10px 0 0 0;">Hai, {st.session_state.current_user.upper()}!</h3>
    </div>
""", unsafe_allow_html=True)

st.sidebar.header("⚙️ Kawalan Paparan")
stn_marker_size = st.sidebar.slider("Saiz Marker Stesen", 5, 50, 22)
label_font_size = st.sidebar.slider("Saiz Bearing/Jarak", 8, 25, 12)
zoom_level = st.sidebar.slider("Tahap Zoom", 10, 22, 19)
poly_color = st.sidebar.color_picker("Warna Poligon", "#A819BB")

st.sidebar.markdown("---")
st.sidebar.subheader("💾 Eksport Data")
export_placeholder = st.sidebar.empty()

if st.sidebar.button("🔑 Tukar Kata Laluan", use_container_width=True):
    st.session_state.page = "change_password"
    st.rerun()

if st.sidebar.button("🚪 Log Keluar", use_container_width=True):
    st.session_state.logged_in = False
    st.rerun()

# --- 6. FUNGSI GEOMETRI ---
def get_dms_bearing(e1, n1, e2, n2):
    dE, dN = e2 - e1, n2 - n1
    brg = (math.degrees(math.atan2(dE, dN)) + 360) % 360
    d, m = divmod(brg * 60, 60)
    m, s = divmod(m * 60, 60)
    return f"{int(d)}°{int(m):02d}'{int(s):02d}\""

# --- 7. INPUT DATA ---
col_epsg, col_upload = st.columns([1, 2])
with col_epsg:
    epsg_code = st.text_input("🌍 Kod EPSG:", value="4390")

with col_upload:
    uploaded_file = st.file_uploader("📂 Muat naik fail CSV (STN, E, N)", type="csv")

# --- 8. PEMPROSESAN PETA ---
if uploaded_file:
    try:
        transformer = Transformer.from_crs(f"EPSG:{epsg_code}", "EPSG:4326", always_xy=True)
        df = pd.read_csv(uploaded_file)
        
        lon_list, lat_list = transformer.transform(df['E'].values, df['N'].values)
        df['Lon'], df['Lat'] = lon_list, lat_list

        poly_geom = Polygon(list(zip(df.E, df.N)))
        luas = poly_geom.area
        perimeter = poly_geom.length
        df_closed = pd.concat([df, df.iloc[[0]]], ignore_index=True)

        # Eksport GeoJSON
        gdf = gpd.GeoDataFrame(df, geometry=gpd.points_from_xy(df.Lon, df.Lat), crs="EPSG:4326")
        export_placeholder.download_button("🚀 Export to QGIS (.geojson)", 
                                         data=gdf.to_json(), 
                                         file_name="survey_data.geojson",
                                         use_container_width=True)

        # Setup Folium
        m = folium.Map(location=[df.Lat.mean(), df.Lon.mean()], zoom_start=zoom_level)
        Fullscreen().add_to(m)
        
        # Tile Layers
        folium.TileLayer('openstreetmap', name='Peta Jalan (OSM)').add_to(m)
        folium.TileLayer(tiles='https://mt1.google.com/vt/lyrs=y&x={x}&y={y}&z={z}', 
                         attr='Google', name='Google Hybrid (Satelit)', max_zoom=22).add_to(m)

        # POPUP POLIGON
        poly_popup_html = f"""
            <div style="font-family: Arial; min-width: 150px;">
                <b style="color: #0072ff; font-size: 14px;">📍 Maklumat Lot</b><br>
                <hr style="margin:5px 0;">
                <b>Surveyor:</b> {st.session_state.current_user}<br>
                <b>Luas:</b> {luas:.3f} m²<br>
                <b>Perimeter:</b> {perimeter:.3f} m<br>
                <hr style="margin:5px 0;">
                <small style="color: gray;">EPSG: {epsg_code}</small>
            </div>
        """

        folium.Polygon(
            locations=list(zip(df_closed.Lat, df_closed.Lon)),
            color=poly_color, 
            weight=3, 
            fill=True, 
            fill_opacity=0.3,
            popup=folium.Popup(poly_popup_html, max_width=300)
        ).add_to(m)

        # Plot Stesen & Label
        for i in range(len(df_closed) - 1):
            p1 = (df_closed.Lat[i], df_closed.Lon[i])
            p2 = (df_closed.Lat[i+1], df_closed.Lon[i+1])
            
            # 1. MARKER STESEN (Tambah koordinat pada popup)
            stn_popup = f"""
                <div style='font-family: Arial; width: 120px;'>
                    <b>Stesen: {df_closed.STN[i]}</b><br>
                    <hr style='margin:3px 0;'>
                    E: {df_closed.E[i]:.3f}<br>
                    N: {df_closed.N[i]:.3f}
                </div>
            """
            folium.Marker(
                p1, 
                popup=folium.Popup(stn_popup, max_width=150),
                icon=DivIcon(icon_size=(stn_marker_size, stn_marker_size),
                html=f'''<div style="font-size: {stn_marker_size/2.5}pt; color: white; background: red; 
                border-radius: 50%; width: {stn_marker_size}px; height: {stn_marker_size}px; 
                display: flex; align-items: center; justify-content: center; font-weight: bold; border: 2px solid white;">
                {df_closed.STN[i]}</div>''')
            ).add_to(m)

            # 2. LABEL BEARING & JARAK
            mid_lat, mid_lon = (p1[0]+p2[0])/2, (p1[1]+p2[1])/2
            dist = math.sqrt((df_closed.E[i+1]-df_closed.E[i])**2 + (df_closed.N[i+1]-df_closed.N[i])**2)
            bearing = get_dms_bearing(df_closed.E[i], df_closed.N[i], df_closed.E[i+1], df_closed.N[i+1])
            
            dy = p2[0] - p1[0]
            dx = p2[1] - p1[1]
            angle = math.degrees(math.atan2(dy, dx))
            
            if angle > 90: angle -= 180
            elif angle < -90: angle += 180

            label_html = f'''
                <div style="
                    font-size: {label_font_size}pt; text-align: center; text-shadow: 2px 2px 3px #000;
                    transform: rotate({-angle}deg); white-space: nowrap; font-weight: bold; line-height: 1.2;
                    ">
                    <span style="color: #FFD700;">{bearing}</span><br>
                    <span style="color: #00ffff;">{dist:.2f}m</span>
                </div>
            '''
            
            folium.Marker(
                [mid_lat, mid_lon], 
                icon=DivIcon(icon_size=(150,36), icon_anchor=(75,18), html=label_html)
            ).add_to(m)

        # TAMBAH KAWALAN LAYER (On/Off Satelit)
        folium.LayerControl().add_to(m)

        st_folium(m, width="100%", height=700)

    except Exception as e:
        st.error(f"Ralat pemprosesan: {e}")
else:
    st.info("Sila masukkan Kod EPSG dan muat naik fail CSV untuk melihat peta.")
