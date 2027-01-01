import os
import io
import re
import math
import calendar
from datetime import date, datetime, timedelta
import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from etl_estrella import cargar_esquema_estrella, CARPETA_DATOS
import gspread

import streamlit.components.v1 as components

st.set_page_config(page_title="Gestor Reportes - ENTEL La Paz", layout="wide", page_icon="📊")

st.markdown("""
<meta name="google" content="notranslate">
<style>
    .stApp { background-color: #F3F6F9; color: #1E293B; }
    section[data-testid="stSidebar"] { background: linear-gradient(180deg, #3B1C78 0%, #240E52 100%); }
    section[data-testid="stSidebar"] * { color: #FFFFFF !important; }
    section[data-testid="stSidebar"] input { color: #1E293B !important; background-color: #FFFFFF !important; }
    section[data-testid="stSidebar"] [data-testid="stAlert"] * { color: #1E293B !important; }
    section[data-testid="stSidebar"] [data-testid="stFileUploader"] section {
        background-color: #FFFFFF !important;
        border-radius: 8px !important;
    }
    section[data-testid="stSidebar"] [data-testid="stFileUploader"] section * {
        color: #1E293B !important;
    }
    section[data-testid="stSidebar"] [data-testid="stFileUploader"] button {
        background-color: #3B1C78 !important;
        color: #FFFFFF !important;
        border: none !important;
    }
    section[data-testid="stSidebar"] .stButton>button {
        background-color: rgba(255, 255, 255, 0.1) !important;
        color: #FFFFFF !important; border: 1px solid rgba(255,255,255,0.2) !important;
        border-radius: 8px; text-align: left !important; justify-content: flex-start !important; font-weight: 500;
        padding-left: 14px !important;
    }
    section[data-testid="stSidebar"] .stButton>button div,
    section[data-testid="stSidebar"] .stButton>button p {
        text-align: left !important;
        justify-content: flex-start !important;
        width: 100% !important;
    }
    section[data-testid="stSidebar"] .stButton>button:hover { background-color: rgba(255, 255, 255, 0.25) !important; }
    .entel-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 16px; gap: 16px; }
    .entel-banner {
        background: linear-gradient(90deg, #3B1C78 0%, #5B21B6 100%);
        border-radius: 12px 28px 28px 12px; padding: 16px 28px; flex-grow: 1;
        box-shadow: 0 4px 10px rgba(59, 28, 120, 0.18);
    }
    .entel-banner-title { color: #FFFFFF !important; font-size: 25px; font-weight: 900; margin: 0; font-family: 'Segoe UI', sans-serif; }
    .entel-banner-sub { color: #E9D5FF !important; font-size: 12px; margin-top: 3px; font-weight: 500; }
    .entel-logo { color: #3B1C78; font-size: 46px; font-weight: 900; letter-spacing: -2px; font-family: 'Trebuchet MS', sans-serif; padding-right: 15px; line-height: 1; }
        div[data-testid="stAppViewContainer"] button[data-baseweb="tab"] p { color: #3B1C78 !important; font-weight: 700 !important; }
    div[data-testid="stAppViewContainer"] label p { color: #1E293B !important; font-weight: 600 !important; }
    div[data-testid="stAppViewContainer"] div[data-baseweb="select"] div { color: #1E293B !important; }
    div.stDownloadButton > button { background-color: #16A34A !important; color: #FFFFFF !important; border: none !important; border-radius: 6px !important; font-weight: 600 !important; padding: 8px 16px !important; }
    div.stDownloadButton > button:hover { background-color: #15803D !important; }
    .corp-table-card { background-color: #FFFFFF; border-radius: 12px; padding: 16px; box-shadow: 0 2px 8px rgba(0,0,0,0.05); border: 1px solid #E2E8F0; overflow-x: auto; width: 100%; margin-top: 10px; }
    table.corp-table { width: 100%; border-collapse: collapse; font-family: 'Segoe UI', sans-serif; font-size: 13px; }
    table.corp-table th { background-color: #F4F5F8; color: #64748B; font-weight: 700; font-size: 11px; text-transform: uppercase; letter-spacing: 0.5px; text-align: center; padding: 14px 12px; border-bottom: 1px solid #E2E8F0; }
    table.corp-table td { padding: 13px 12px; border-bottom: 1px solid #F1F5F9; color: #334155; text-align: center; font-weight: 500; }
    table.corp-table tr:hover { background-color: #F8FAFC; }
    .td-bold { font-weight: 700 !important; color: #0F172A !important; }
    .pill-green { background-color: #DCFCE7; color: #15803D; padding: 4px 10px; border-radius: 6px; font-weight: 700; font-size: 12px; }
    .pill-yellow { background-color: #FEF3C7; color: #B45309; padding: 4px 10px; border-radius: 6px; font-weight: 700; font-size: 12px; }
    .pill-red { background-color: #FEE2E2; color: #B91C1C; padding: 4px 10px; border-radius: 6px; font-weight: 700; font-size: 12px; cursor: help; }
    .pill-red { position: relative; outline: none; }
    .pill-red[data-monto]:hover::after, .pill-red[data-monto]:focus::after, .pill-red[data-monto]:active::after {
        content: attr(data-monto); position: absolute; bottom: 130%; left: 50%; transform: translateX(-50%);
        background-color: #1E293B; color: #FFFFFF; padding: 5px 10px; border-radius: 6px;
        font-size: 11px; white-space: nowrap; z-index: 99; box-shadow: 0 4px 8px rgba(0,0,0,0.2);
    }

    .pill-blue { background-color: #E0E7FF; color: #3730A3; padding: 4px 10px; border-radius: 6px; font-weight: 700; font-size: 12px; }
    .brand-box { background-color: rgba(255, 255, 255, 0.12); padding: 12px; border-radius: 12px; text-align: center; margin-bottom: 12px; border: 1px solid rgba(255,255,255,0.2); }
    .brand-title { font-size: 19px; font-weight: 800; color: #FFFFFF !important; margin: 0; }
    .brand-sub { font-size: 10px; color: #E9D5FF !important; margin-top: 3px; }
    div[data-testid="stExpander"] { background-color: rgba(255, 255, 255, 0.07) !important; border-radius: 10px !important; border: 1px solid rgba(255,255,255,0.15) !important; }
    div[data-testid="stExpander"] summary { background-color: transparent !important; color: #FFFFFF !important; }
    .perfil-footer { background-color: rgba(0, 0, 0, 0.3); padding: 12px; border-radius: 10px; margin-top: 15px; }
    .avatar-ro { background-color: #7C3AED; color: white; width: 38px; height: 38px; border-radius: 50%; display: inline-flex; align-items: center; justify-content: center; font-weight: bold; margin-right: 10px; }
    .kpi-card { background-color: #FFFFFF; padding: 14px; border-radius: 12px; box-shadow: 0 2px 6px rgba(0,0,0,0.05); border-top: 4px solid #4A148C; height: 100%; }
    .kpi-title { font-size: 10px; font-weight: 700; color: #64748B; text-transform: uppercase; letter-spacing: 0.5px; }
    .kpi-value { font-size: 24px; font-weight: 800; color: #0F172A; margin: 5px 0; }
    .kpi-sub { font-size: 11px; color: #475569; border-top: 1px solid #F1F5F9; padding-top: 6px; margin-top: 4px; }
    .kpi-green { color: #16A34A; font-weight: 700; }
    .kpi-red { color: #DC2626; font-weight: 700; }
</style>
""", unsafe_allow_html=True)

@st.cache_data
def obtener_datos():
    return cargar_esquema_estrella()

dim_gestores, fact_ventas, fact_pendientes, fact_mora, huerfanos = obtener_datos()

import json

ARCHIVO_CLAVES = os.path.join(CARPETA_DATOS, "claves_usuarios.json")
ARCHIVO_HISTORICO = os.path.join(CARPETA_DATOS, "historico_ventas.csv")

@st.cache_resource
def obtener_libro_gs():
    try:
        creds = json.loads(st.secrets["gcp_json"])
        gc = gspread.service_account_from_dict(creds)
        return gc.open_by_key(st.secrets["sheet_id"])
    except Exception as e:
        st.sidebar.error(f"Error conexión Google Sheets: {e}")
        return None


def gs_leer_df(nombre_hoja):
    sh = obtener_libro_gs()
    if not sh:
        return None
    try:
        ws = sh.worksheet(nombre_hoja)
        datos = ws.get_all_values()
        if len(datos) > 1:
            return pd.DataFrame(datos[1:], columns=datos[0])
    except Exception:
        pass
    return None

def gs_escribir_df(nombre_hoja, df):
    sh = obtener_libro_gs()
    if not sh or df is None or (isinstance(df, pd.DataFrame) and df.empty) or len(df) == 0:
        return
    try:
        ws = sh.worksheet(nombre_hoja)
        df_clean = df.fillna("").astype(str)
        ws.clear()
        ws.update([df_clean.columns.tolist()] + df_clean.values.tolist())
    except Exception:
        pass

def cargar_claves():
    df_u = gs_leer_df("Usuarios")
    if df_u is not None and "USUARIO" in df_u.columns and "CLAVE" in df_u.columns:
        return dict(zip(df_u["USUARIO"].str.strip().str.upper(), df_u["CLAVE"].str.strip()))
    if os.path.exists(ARCHIVO_CLAVES):
        try:
            with open(ARCHIVO_CLAVES, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {}
    return {}

def guardar_clave(usuario, nueva_clave):
    os.makedirs(CARPETA_DATOS, exist_ok=True)
    claves = cargar_claves()
    claves[usuario.strip().upper()] = nueva_clave.strip()
    with open(ARCHIVO_CLAVES, "w", encoding="utf-8") as f:
        json.dump(claves, f, indent=2)
    df_u = pd.DataFrame(list(claves.items()), columns=["USUARIO", "CLAVE"])
    gs_escribir_df("Usuarios", df_u)




import time
import hashlib

ARCHIVO_SESIONES = os.path.join(CARPETA_DATOS, "sesiones_activas.json")
DURACION_SESION_SEG = 10 * 60  # 10 minutos activo

def crear_token_sesion(usuario, rol, iniciales):
    os.makedirs(CARPETA_DATOS, exist_ok=True)
    sesiones = {}
    if os.path.exists(ARCHIVO_SESIONES):
        try:
            with open(ARCHIVO_SESIONES, "r", encoding="utf-8") as f:
                sesiones = json.load(f)
        except Exception:
            sesiones = {}
    ahora = time.time()
    sesiones = {k: v for k, v in sesiones.items() if ahora - v.get("ts", 0) < DURACION_SESION_SEG}
    token = hashlib.sha256(f"{usuario}_{ahora}".encode()).hexdigest()[:24]
    sesiones[token] = {"usuario": usuario, "rol": rol, "iniciales": iniciales, "ts": ahora}
    with open(ARCHIVO_SESIONES, "w", encoding="utf-8") as f:
        json.dump(sesiones, f)
    st.query_params["sid"] = token

def validar_token_sesion():
    token = st.query_params.get("sid", None)
    if not token or not os.path.exists(ARCHIVO_SESIONES):
        return False
    try:
        with open(ARCHIVO_SESIONES, "r", encoding="utf-8") as f:
            sesiones = json.load(f)
        datos = sesiones.get(token)
        if datos and (time.time() - datos.get("ts", 0) < DURACION_SESION_SEG):
            st.session_state.autenticado = True
            st.session_state.usuario = datos["usuario"]
            st.session_state.rol = datos["rol"]
            st.session_state.iniciales = datos["iniciales"]
            sesiones[token]["ts"] = time.time()
            with open(ARCHIVO_SESIONES, "w", encoding="utf-8") as f:
                json.dump(sesiones, f)
            return True
    except Exception:
        pass
    return False



def sincronizar_historico(fact_ventas, dim_gestores):
    os.makedirs(CARPETA_DATOS, exist_ok=True)
    cols = ["CUENTA_STR", "FECHA_DT", "FECHA_TXT", "CUENTA", "CLIENTE", "PLAN", "LOCALIDAD", "EDV_LIMPIO", "PROFESIONAL"]
    if os.path.exists(ARCHIVO_HISTORICO):
        try:
            df_h = pd.read_csv(ARCHIVO_HISTORICO, dtype=str)
        except Exception:
            df_h = pd.DataFrame(columns=cols)
    else:
        df_h = pd.DataFrame(columns=cols)

    if fact_ventas is not None and not fact_ventas.empty and "CUENTA_STR" in fact_ventas.columns:
        mapa_prof = dict(zip(dim_gestores["EDV_LIMPIO"], dim_gestores["PROFESIONAL"])) if not dim_gestores.empty else {}
        nuevo = pd.DataFrame()
        nuevo["CUENTA_STR"] = fact_ventas["CUENTA_STR"].astype(str)
        col_fec = next((c for c in fact_ventas.columns if "FECHA" in c), None)
        if col_fec:
            f_dt = pd.to_datetime(fact_ventas[col_fec], dayfirst=True, errors="coerce")
            nuevo["FECHA_DT"] = f_dt.dt.strftime("%Y-%m-%d").fillna("")
            nuevo["FECHA_TXT"] = fact_ventas[col_fec].astype(str)
        else:
            nuevo["FECHA_DT"] = ""
            nuevo["FECHA_TXT"] = ""
        nuevo["CUENTA"] = fact_ventas["CUENTA"].astype(str) if "CUENTA" in fact_ventas.columns else nuevo["CUENTA_STR"]
        col_cli = "NOMBRE CLIENTE" if "NOMBRE CLIENTE" in fact_ventas.columns else next((c for c in fact_ventas.columns if "NOMBRE" in c and "EDV" not in c), None)
        nuevo["CLIENTE"] = fact_ventas[col_cli].astype(str) if col_cli else "-"
        col_pl = "PAQUETE/PLAN" if "PAQUETE/PLAN" in fact_ventas.columns else next((c for c in ["PAQUETE", "PLAN", "SERVICIO"] if c in fact_ventas.columns), None)
        nuevo["PLAN"] = fact_ventas[col_pl].astype(str) if col_pl else "-"
        col_loc = next((c for c in ["LOCALIDAD", "CIUDAD", "DEPARTAMENTO", "ZONA"] if c in fact_ventas.columns), None)
        nuevo["LOCALIDAD"] = fact_ventas[col_loc].astype(str) if col_loc else "-"
        nuevo["EDV_LIMPIO"] = fact_ventas["EDV_LIMPIO"].astype(str)
        nuevo["PROFESIONAL"] = nuevo["EDV_LIMPIO"].map(mapa_prof).fillna("SIN ASIGNAR")

        df_h = pd.concat([df_h, nuevo], ignore_index=True)
        df_h = df_h[df_h["CUENTA_STR"].str.strip() != ""].drop_duplicates(subset=["CUENTA_STR"], keep="last")
        df_h.to_csv(ARCHIVO_HISTORICO, index=False, encoding="utf-8-sig")
    return df_h

fact_historico = sincronizar_historico(fact_ventas, dim_gestores)
ARCHIVO_INGRESOS = os.path.join(CARPETA_DATOS, "historico_ingresos.csv")

def sincronizar_ingresos(fact_pendientes, dim_gestores):
    os.makedirs(CARPETA_DATOS, exist_ok=True)
    cols = ["ID_UNICO", "FECHA_ING_DT", "SOLICITUD", "CLIENTE", "ESTADO", "EDV_LIMPIO", "PROFESIONAL"]
    if os.path.exists(ARCHIVO_INGRESOS):
        try:
            df_i = pd.read_csv(ARCHIVO_INGRESOS, dtype=str)
        except Exception:
            df_i = pd.DataFrame(columns=cols)
    else:
        df_gs_i = gs_leer_df("Ingresos_Diarios")
        df_i = df_gs_i if (df_gs_i is not None and not df_gs_i.empty) else pd.DataFrame(columns=cols)


    if fact_pendientes is not None and not fact_pendientes.empty:
        col_fec = next((c for c in fact_pendientes.columns if any(k in c for k in ["FECHA_INGRESO", "FECHA INGRESO", "FEC_ING", "FECHA_SOL", "FECHA CREA", "FECHA"])), None)
        if col_fec:
            mapa_prof = dict(zip(dim_gestores["EDV_LIMPIO"], dim_gestores["PROFESIONAL"])) if not dim_gestores.empty else {}
            nuevo = pd.DataFrame()
            f_dt = pd.to_datetime(fact_pendientes[col_fec], dayfirst=True, errors="coerce")
            nuevo["FECHA_ING_DT"] = f_dt.dt.strftime("%Y-%m-%d").fillna("")

            col_sol = "SOLICITUD" if "SOLICITUD" in fact_pendientes.columns else None
            nuevo["SOLICITUD"] = fact_pendientes[col_sol].astype(str).str.strip() if col_sol else ""

            col_cli = next((c for c in fact_pendientes.columns if "CLIENTE" in c or ("NOMBRE" in c and "EDV" not in c)), None)
            nuevo["CLIENTE"] = fact_pendientes[col_cli].astype(str).str.strip() if col_cli else "-"

            col_est = next((c for c in fact_pendientes.columns if "ESTADO" in c or "TAREA" in c), None)
            nuevo["ESTADO"] = fact_pendientes[col_est].astype(str).str.strip() if col_est else "-"

            nuevo["EDV_LIMPIO"] = fact_pendientes["EDV_LIMPIO"].astype(str).str.strip()
            nuevo["PROFESIONAL"] = nuevo["EDV_LIMPIO"].map(mapa_prof).fillna("SIN ASIGNAR")

            nuevo["ID_UNICO"] = nuevo.apply(
                lambda r: r["SOLICITUD"] if r["SOLICITUD"] not in ["", "nan", "None"] else f"{r['FECHA_ING_DT']}_{r['EDV_LIMPIO']}_{r['CLIENTE']}",
                axis=1
            )
            nuevo = nuevo[nuevo["FECHA_ING_DT"] != ""].copy()

            df_i = pd.concat([df_i, nuevo], ignore_index=True)
            df_i = df_i.drop_duplicates(subset=["ID_UNICO"], keep="last")
            df_i.to_csv(ARCHIVO_INGRESOS, index=False, encoding="utf-8-sig")
            gs_escribir_df("Ingresos_Diarios", df_i)
    return df_i

# Este espacio es para Respaldar y recuperar las 5 bases e Ingresos Diarios automáticamente

if dim_gestores is None or dim_gestores.empty:
    df_gs = gs_leer_df("Objetivos")
    if df_gs is not None and not df_gs.empty:
        dim_gestores = df_gs
        if "OBJETIVO" in dim_gestores.columns:
            dim_gestores["OBJETIVO"] = pd.to_numeric(dim_gestores["OBJETIVO"], errors="coerce").fillna(0)
if fact_ventas is None or fact_ventas.empty:
    df_gs = gs_leer_df("Conectadas")
    if df_gs is not None and not df_gs.empty:
        fact_ventas = df_gs
if fact_pendientes is None or fact_pendientes.empty:
    df_gs = gs_leer_df("Pendientes")
    if df_gs is not None and not df_gs.empty:
        fact_pendientes = df_gs
if fact_mora is None or fact_mora.empty:
    df_gs = gs_leer_df("Mora")
    if df_gs is not None and not df_gs.empty:
        fact_mora = df_gs
if fact_historico is None or fact_historico.empty:
    df_gs = gs_leer_df("Historico")
    if df_gs is not None and not df_gs.empty:
        fact_historico = df_gs



fact_ingresos_hist = sincronizar_ingresos(fact_pendientes, dim_gestores)

if "autenticado" not in st.session_state:
    st.session_state.autenticado = False
    st.session_state.rol = None
    st.session_state.usuario = None
    st.session_state.iniciales = "RO"
if not st.session_state.autenticado:
    validar_token_sesion()

if "cerrar_menu_movil" not in st.session_state:
    st.session_state.cerrar_menu_movil = False


if "modulo_activo" not in st.session_state:
    st.session_state.modulo_activo = "Semáforo de Posiciones"
if not st.session_state.autenticado:
    col1, col2, col3 = st.columns([1, 1.3, 1])
    with col2:
        st.title("🔐 Gestor Reportes")
        st.caption("Elaborado por Ing. Ruben Omar Callisaya Marquez")
        user_input = st.text_input("Usuario (ruben, danilo, arturo, ross o nombre de gestor)").strip().upper()
        pass_input = st.text_input("Contraseña", type="password").strip()
        if st.button("Ingresar al Sistema", use_container_width=True):
            profesionales = dim_gestores["PROFESIONAL"].unique().tolist()
            gestores_set = set(dim_gestores["EDV_LIMPIO"])
            claves_guardadas = cargar_claves()

            if user_input in ["ADMIN", "RUBEN", "RUBEN OMAR CALLISAYA"] and pass_input == "admin2026":
                st.session_state.autenticado, st.session_state.rol = True, "ADMIN"
                st.session_state.usuario, st.session_state.iniciales = "Ruben Omar Callisaya", "RO"
                crear_token_sesion(st.session_state.usuario, st.session_state.rol, st.session_state.iniciales)
                st.rerun()
            elif (user_input == "DANILO" or user_input.startswith("DANILO ")) and pass_input == "admin2026":
                st.session_state.autenticado, st.session_state.rol = True, "ADMIN"
                st.session_state.usuario, st.session_state.iniciales = "Danilo (Jefatura)", "DN"
                crear_token_sesion(st.session_state.usuario, st.session_state.rol, st.session_state.iniciales)
                st.rerun()
            elif user_input in profesionales and pass_input == claves_guardadas.get(user_input, "1234"):
                st.session_state.autenticado, st.session_state.rol = True, "PROFESIONAL"
                st.session_state.usuario, st.session_state.iniciales = user_input, user_input[:2]
                crear_token_sesion(st.session_state.usuario, st.session_state.rol, st.session_state.iniciales)
                st.rerun()
            elif user_input in gestores_set and pass_input == claves_guardadas.get(user_input, "1234"):
                st.session_state.autenticado, st.session_state.rol = True, "GESTOR"
                st.session_state.usuario, st.session_state.iniciales = user_input, user_input[:2]
                crear_token_sesion(st.session_state.usuario, st.session_state.rol, st.session_state.iniciales)
                st.rerun()
            else:
                st.error("Usuario o contraseña incorrectos.")
    st.stop()

with st.sidebar:
    st.markdown("""
    <div style="display:flex; justify-content:center; margin-bottom:10px;">
        <svg width="130" height="140" viewBox="0 0 200 220" xmlns="http://w3.org">
            <polygon points="100,8 188,58 188,162 100,212 12,162 12,58" fill="#2A0835" stroke="#E9D5FF" stroke-width="5"/>
            <polygon points="100,18 179,63 179,157 100,202 21,157 21,63" fill="none" stroke="#FFFFFF" stroke-width="2" opacity="0.5"/>
            <rect x="65" y="102" width="8" height="12" fill="#FFFFFF" rx="1"/>
            <rect x="78" y="94" width="8" height="20" fill="#FFFFFF" rx="1"/>
            <rect x="91" y="84" width="8" height="30" fill="#FFFFFF" rx="1"/>
            <rect x="104" y="72" width="8" height="42" fill="#FFFFFF" rx="1"/>
            <rect x="117" y="58" width="8" height="56" fill="#FFFFFF" rx="1"/>
            <path d="M58,112 L112,48 L96,48 L124,34 L126,64 L118,54 L66,114 Z" fill="#FFFFFF"/>
            <path d="M45,76 Q75,66 105,82 T155,74" fill="none" stroke="#E9D5FF" stroke-width="3"/>
            <path d="M42,84 Q75,74 105,90 T158,82" fill="none" stroke="#FFFFFF" stroke-width="2.5"/>
            <text x="100" y="148" fill="#FFFFFF" font-family="Arial Black, sans-serif" font-size="34" font-weight="900" text-anchor="middle" letter-spacing="2">ENTEL</text>
            <text x="100" y="170" fill="#E9D5FF" font-family="Segoe UI, sans-serif" font-size="14" font-weight="700" text-anchor="middle" letter-spacing="4">GESTORES</text>
        </svg>
    </div>
    <div class="brand-box">
        <div class="brand-title">📊 Gestor Reportes</div>
        <div class="brand-sub">Elaborado por Ing. Ruben Omar Callisaya Marquez</div>
    </div>
    """, unsafe_allow_html=True)

    busq_menu = st.text_input("🔍 Buscar dashboard...", placeholder="Filtrar menú...")
    with st.expander("📊 DASHBOARDS | Hogar", expanded=True):
        for etiq, clv in [
            ("🚦 Semáforo de Posiciones", "Semáforo de Posiciones"),
            ("📈 Ventas Conectadas", "Ventas Conectadas"),
            ("⏳ Pendientes de Instalación", "Pendientes y Seguimiento"),
            ("📝 Ingresos Diarios", "Ingresos Diarios"),
            ("💳 Mora Preventiva", "Cartera y Mora"),
            ("📅 Ventas Meses Anteriores", "Historico MTD"),
            ("💰 Simulador de Comisiones", "Comisiones")
        ]:
            if not busq_menu or busq_menu.lower() in etiq.lower():
                if st.button(etiq, key=f"btn_{clv}", use_container_width=True):
                    st.session_state.modulo_activo = clv
                    st.session_state.cerrar_menu_movil = True 


    hoy = (datetime.utcnow() - timedelta(hours=4)).date()
    ultimo_dia = calendar.monthrange(hoy.year, hoy.month)[1]
    fin_mes = date(hoy.year, hoy.month, ultimo_dia)

    # Feriados nacionales Bolivia + 16 de julio (La Paz) + móviles 2026
    feriados_bo = {
        (1, 1), (1, 22), (5, 1), (6, 21), (7, 16), (8, 6), (11, 2), (12, 25),
        (2, 16), (2, 17), (4, 3), (6, 4)
    }

    dias_restantes = 0
    dia_actual = hoy
    while dia_actual <= fin_mes:
        if dia_actual.weekday() != 6 and (dia_actual.month, dia_actual.day) not in feriados_bo:
            dias_restantes += 1
        dia_actual += timedelta(days=1)

    dias_restantes = max(1, dias_restantes)
    st.info(f"📅 Días hábiles restantes: **{dias_restantes}**")

    if st.session_state.rol == "ADMIN":
        with st.expander("🔄 Actualizar Bases Excel"):
            archivos_subidos = st.file_uploader("Subir Excel del día", type=["xlsx", "xls"], accept_multiple_files=True)
            if archivos_subidos and st.button("Guardar y Refrescar", use_container_width=True):
                os.makedirs(CARPETA_DATOS, exist_ok=True)
                for arch in archivos_subidos:
                    with open(os.path.join(CARPETA_DATOS, arch.name), "wb") as f:
                        f.write(arch.getbuffer())
                st.cache_data.clear()
                d_g, f_v, f_p, f_m, f_h = cargar_esquema_estrella()
                gs_escribir_df("Objetivos", d_g)
                gs_escribir_df("Conectadas", f_v)
                gs_escribir_df("Pendientes", f_p)
                gs_escribir_df("Mora", f_m)
            if isinstance(f_h, pd.DataFrame):
                gs_escribir_df("Historico", f_h)
            elif f_h:
                gs_escribir_df("Historico", pd.DataFrame(f_h))


                st.rerun()
        with st.expander("🔑 Restablecer clave de usuario"):
            claves_act = cargar_claves()
            col_g = dim_gestores.columns[1]
            usuarios_set = set(dim_gestores[col_g].dropna().astype(str).str.strip().str.upper())
            col_prof = next((c for c in dim_gestores.columns if "PROF" in str(c).upper() or "SUP" in str(c).upper()), None)
            if col_prof:
                usuarios_set.update(dim_gestores[col_prof].dropna().astype(str).str.strip().str.upper())
            usuarios_set.update(["ROOS", "ARTUR"])
            usuarios_set.discard("")
            usuarios_set.discard("NAN")
            lista_usuarios = sorted(usuarios_set)

            if lista_usuarios:
                gestor_sel = st.selectbox("Selecciona el usuario:", lista_usuarios, key="sel_reset_clave")
                tiene_personalizada = gestor_sel in claves_act
                st.caption("Estado: Clave personalizada" if tiene_personalizada else "Estado: Usando clave por defecto (1234)")
                if st.button("Restablecer a 1234", key="btn_reset_clave", use_container_width=True):
                    if gestor_sel in claves_act:
                        del claves_act[gestor_sel]
                        with open(ARCHIVO_CLAVES, "w", encoding="utf-8") as f:
                            json.dump(claves_act, f, indent=2)
                            gs_escribir_df("Usuarios", pd.DataFrame(list(claves_act.items()), columns=["USUARIO", "CLAVE"]))
                    st.success(f"Clave de {gestor_sel} restablecida a 1234.")
            else:
                st.info("No hay usuarios cargados.")


    
    with st.expander("🔑 Cambiar Contraseña"):
        clave_actual = st.text_input("Contraseña actual", type="password", key="c_act").strip()
        clave_nueva = st.text_input("Nueva contraseña", type="password", key="c_nva").strip()
        clave_conf = st.text_input("Confirmar nueva contraseña", type="password", key="c_cnf").strip()
        if st.button("Guardar nueva contraseña", use_container_width=True, key="btn_cclave"):
            usr_key = st.session_state.usuario.strip().upper()
            claves_act = cargar_claves()
            clave_real = "admin2026" if st.session_state.rol == "ADMIN" else claves_act.get(usr_key, "1234")
            if st.session_state.rol == "ADMIN":
                st.warning("La clave de administrador se gestiona desde el código.")
            elif clave_actual != clave_real:
                st.error("La contraseña actual es incorrecta.")
            elif len(clave_nueva) < 4:
                st.warning("La nueva contraseña debe tener al menos 4 caracteres.")
            elif clave_nueva != clave_conf:
                st.error("Las contraseñas nuevas no coinciden.")
            else:
                guardar_clave(usr_key, clave_nueva)
                st.success("✅ Contraseña actualizada correctamente.")


    
    perfil_sub = "ADMINISTRADOR GENERAL" if st.session_state.rol == "ADMIN" else f"PERFIL: {st.session_state.rol}"
    st.markdown(f'<div class="perfil-footer"><div style="display:flex; align-items:center;"><div class="avatar-ro">{st.session_state.iniciales}</div><div><div style="font-weight:bold; font-size:13px;">{st.session_state.usuario}</div><div style="font-size:10px; color:#C4B5FD;">{perfil_sub}</div></div></div></div>', unsafe_allow_html=True)
    if st.button("🚪 Cerrar Sesión", use_container_width=True):
        st.session_state.autenticado = False
        st.query_params.clear()
        st.rerun()

st.markdown("""
<div class="entel-header notranslate" translate="no">
    <div class="entel-banner">
        <div class="entel-banner-title">DASHBOARD COMERCIAL - GESTORES LA PAZ</div>
        <div class="entel-banner-sub">Control de Ventas, Instalaciones y Mora</div>
    </div>
    <div class="entel-logo">entel</div>
</div>
""", unsafe_allow_html=True)
with st.container(border=True):
    f1, f2, f3, f4 = st.columns(4)
    with f1:
        if st.session_state.rol == "ADMIN":
            prof_sel = st.selectbox("Profesional Asignado", ["TODOS"] + sorted(dim_gestores["PROFESIONAL"].unique().tolist()))
        elif st.session_state.rol == "PROFESIONAL":
            prof_sel = st.selectbox("Profesional Asignado", [st.session_state.usuario])
        else:
            prof_sel = None

    dim_filtrada = dim_gestores.copy()
    if st.session_state.rol == "GESTOR":
        dim_filtrada = dim_filtrada[dim_filtrada["EDV_LIMPIO"] == st.session_state.usuario]
    elif prof_sel and prof_sel != "TODOS":
        dim_filtrada = dim_filtrada[dim_filtrada["PROFESIONAL"] == prof_sel]

    with f2:
        if st.session_state.rol != "GESTOR":
            gestor_sel = st.selectbox("Nombre Gestor", ["TODOS"] + sorted(dim_filtrada["EDV_LIMPIO"].unique().tolist()))
            if gestor_sel != "TODOS":
                dim_filtrada = dim_filtrada[dim_filtrada["EDV_LIMPIO"] == gestor_sel]
        else:
            st.text_input("Nombre Gestor", value=st.session_state.usuario, disabled=True)

    with f3:
        busq_cuenta = st.text_input("Cuenta / Solicitud", placeholder="Ej. 8349287...")
    with f4:
        busq_texto = st.text_input("Localidad / Cliente / NAP", placeholder="Ej. EL ALTO, LA PAZ...")

gestores_activos = set(dim_filtrada["EDV_LIMPIO"])
mapa_edv_prof = dict(zip(dim_gestores["EDV_LIMPIO"], dim_gestores["PROFESIONAL"]))
v_filt = fact_ventas[fact_ventas["EDV_LIMPIO"].isin(gestores_activos)].copy() if "EDV_LIMPIO" in fact_ventas.columns else pd.DataFrame(columns=["EDV_LIMPIO"])
p_filt = fact_pendientes[fact_pendientes["EDV_LIMPIO"].isin(gestores_activos)].copy() if not fact_pendientes.empty else pd.DataFrame()
m_filt = fact_mora[fact_mora["EDV_LIMPIO"].isin(gestores_activos)].copy() if not fact_mora.empty else pd.DataFrame()

def limpiar_telefono(val):
    s = str(val).strip()
    if "@" in s or not any(ch.isdigit() for ch in s) or s.lower() in ["nan", "none", ""]:
        return "0"
    digitos = re.sub(r"\D", "", s)
    return digitos if len(digitos) >= 6 else "0"

def clasificar_tarea_pendiente(tarea):
    t = str(tarea).strip().upper()
    if "ANALYZE REJECTION" in t or "ANALIZAR" in t:
        return "Rechazado", "Analizar el rechazo", 1
    elif "APPOINTMENT" in t or "NOMBRAMIENTO" in t or "CITA" in t:
        return "Pendiente Instalacion", "Nombramiento", 1
    elif t == "INSTALL" or "INSTALAR" in t or "EN INSTALACION" in t:
        return "Pendiente Instalacion", "Instalar", 2
    elif "NOTIFY SN" in t or "NOTIFICAR A SN" in t:
        return "Pendiente Instalacion", "Notificar a SN", 3
    elif "RESOURCE ASSIGNMENT" in t or "ASIGNACION DE RECURSOS" in t:
        return "Pendiente Instalacion", "Asignación de recursos", 4
    elif "EDIT INSTALL REPORT" in t or "EDITAR" in t:
        return "Instalado - Pendiente cierre", "Editar informe de instalación", 0
    elif "INSTALL REPORT CHECK" in t or "COMPROBACION" in t or "REVISION" in t:
        return "Instalado - Pendiente cierre", "Comprobación de informes de instalación", 0
    elif "NOTIFY BILLING" in t or "FACTURACION" in t:
        return "Instalado - Pendiente cierre", "Notificar facturación", 0
    elif "ORDER COMPLETE" in t or "PEDIDO COMPLETO" in t:
        return "Instalado - Pendiente cierre", "Pedido completo", 0
    elif "SN SURE" in t or "SN CLARO" in t:
        return "Instalado - Pendiente cierre", "SN Claro", 0
    return "Pendiente Instalacion", str(tarea).strip(), 1

def traducir_tarea(tarea):
    return clasificar_tarea_pendiente(tarea)[1]


def render_tabla_corporativa(df, nombre_excel, reglas_pildora=None, cols_negrita=None, tooltips_df=None):
    buffer = io.BytesIO()
    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
        df.to_excel(writer, index=False)
    st.download_button(label=f"📗 Descargar Excel ({len(df)} registros)", data=buffer.getvalue(), file_name=nombre_excel, mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")

    if df.empty:
        st.info("No hay registros disponibles para los filtros seleccionados.")
        return

    reglas_pildora = reglas_pildora or {}
    cols_negrita = set(cols_negrita or [])
    filas_html = ['<div class="corp-table-card notranslate" translate="no"><table class="corp-table"><thead><tr>']
    for col in df.columns:
        filas_html.append(f"<th>{col}</th>")
    filas_html.append("</tr></thead><tbody>")

    for idx, row in df.iterrows():
        filas_html.append("<tr>")
        for col in df.columns:
            val = str(row[col]) if pd.notna(row[col]) else "-"
            tip = ""
            if tooltips_df is not None and col in tooltips_df.columns:
                t_val = tooltips_df.loc[idx, col]
                if t_val:
                    tip = f' tabindex="0" data-monto="{t_val}" title="{t_val}"'
            if col in reglas_pildora:
                clase = reglas_pildora[col](val)
                filas_html.append(f'<td><span class="{clase}"{tip}>{val}</span></td>')
            elif col in cols_negrita:
                filas_html.append(f'<td class="td-bold"{tip}>{val}</td>')
            else:
                filas_html.append(f"<td{tip}>{val}</td>")
        filas_html.append("</tr>")
    filas_html.append("</tbody></table></div>")
    st.markdown("".join(filas_html), unsafe_allow_html=True)
mod = st.session_state.modulo_activo
col_f_mes = next((c for c in v_filt.columns if "INSTALACI" in str(c).upper()), next((c for c in v_filt.columns if "FECHA" in str(c).upper()), None))
if col_f_mes and not v_filt.empty:
    _dt_mes = pd.to_datetime(v_filt[col_f_mes], format="mixed", dayfirst=True, errors="coerce")
    v_filt = v_filt[_dt_mes.dt.to_period("M") == (pd.Timestamp.utcnow() - pd.Timedelta(hours=4)).to_period("M")].copy()


#para desplegar automaticamente el menu a la izquierda
if st.session_state.get("cerrar_menu_movil", False):
    st.session_state.cerrar_menu_movil = False
    uid_movil = datetime.now().timestamp()
    components.html(f"""
    <script>
    // uid: {uid_movil}
    (function() {{
        const win = window.parent;
        const doc = win.document;
        function cerrarMenuCelular() {{
            if (win.innerWidth <= 900) {{
                const sidebar = doc.querySelector('section[data-testid="stSidebar"]');
                if (sidebar && sidebar.getAttribute('aria-expanded') === 'true') {{
                    // 1. Buscar botón de cierre en cualquier parte de la cabecera o sidebar
                    const btn = doc.querySelector('[data-testid="stSidebarCollapseButton"] button, [data-testid="stSidebarHeader"] button, button[aria-label="Close sidebar"], button[aria-label="Cerrar barra lateral"]');
                    if (btn) {{
                        btn.click();
                        return;
                    }}
                    // 2. Simular toque en el lado derecho de la pantalla (donde cierras manualmente)
                    const x = win.innerWidth - 15;
                    const y = Math.floor(win.innerHeight / 2);
                    const elDerecha = doc.elementFromPoint(x, y);
                    if (elDerecha && !sidebar.contains(elDerecha)) {{
                        elDerecha.dispatchEvent(new MouseEvent('mousedown', {{ bubbles: true, clientX: x, clientY: y }}));
                        elDerecha.dispatchEvent(new MouseEvent('mouseup', {{ bubbles: true, clientX: x, clientY: y }}));
                        elDerecha.click();
                    }}
                }}
            }}
        }}
        setTimeout(cerrarMenuCelular, 120);
        setTimeout(cerrarMenuCelular, 350);
    }})();
    </script>
    """, height=0)



if mod == "Semáforo de Posiciones":


    # --- BANNER TEMPORAL AÑO NUEVO 2027 (Quitar en enero) ---
    components.html("""
    <div id="ny-card" onclick="lanzarFuegos()" style="cursor:pointer; font-family: 'Segoe UI', sans-serif; border-radius: 14px; overflow: hidden; box-shadow: 0 8px 20px rgba(36,14,82,0.18); background: #FFFFFF; border: 1px solid #E2E8F0; position: relative;">
      <canvas id="fw-canvas" style="position:absolute; top:0; left:0; width:100%; height:100%; pointer-events:none; z-index:10;"></canvas>
      <div style="background: linear-gradient(90deg, #1E1B4B 0%, #3B1C78 50%, #0284C7 100%); padding: 14px 14px; text-align: center; color: #FFFFFF;">
        <span style="background: rgba(255,255,255,0.18); padding: 3px 10px; border-radius: 20px; font-size: 11px; font-weight: 600;">✨ Cierre 2026 • Rumbo al 2027</span>
        <h2 style="margin: 6px 0 4px 0; font-size: 20px; font-weight: 800;">🎉 ¡Feliz Año Nuevo 2027, Equipo! 🎉</h2>
        <p style="margin: 0 auto; max-width: 720px; font-size: 12.5px; line-height: 1.4; color: #E0F2FE;">
          Gracias estimado Gestor por su enorme compromiso y la gran labor realizada en cada ruta y cierre este 2026. ¡Sigamos conquistando nuevas metas juntos este 2027!
        </p>
      </div>
      <div style="padding: 12px 10px; display: flex; flex-wrap: wrap; align-items: center; justify-content: center; gap: 10px; background: #F8FAFC;">
        <div style="background: linear-gradient(135deg, #1E1B4B, #312E81); color: #FACC15; padding: 8px 14px; border-radius: 10px; text-align: center; border: 1px solid #4338CA;">
          <div style="font-size: 18px; font-weight: 900; letter-spacing: 2px; border: 2px solid #FACC15; border-radius: 6px; padding: 2px 10px;">2027</div>
          <div style="font-size: 10px; color: #CBD5E1; margin-top: 4px;">👆 Toca para fuegos artificiales</div>
        </div>
        <div style="display: flex; gap: 8px; text-align: center;">
          <div style="background:#FFF; border:1px solid #E2E8F0; border-radius:8px; padding:6px 12px; min-width:54px;">
            <div id="cd-h" style="font-size:20px; font-weight:800; color:#3B1C78;">00</div>
            <div style="font-size:10px; color:#64748B;">Horas</div>
          </div>
          <div style="background:#FFF; border:1px solid #E2E8F0; border-radius:8px; padding:6px 12px; min-width:54px;">
            <div id="cd-m" style="font-size:20px; font-weight:800; color:#3B1C78;">00</div>
            <div style="font-size:10px; color:#64748B;">Min</div>
          </div>
          <div style="background:#FFF; border:1px solid #E2E8F0; border-radius:8px; padding:6px 12px; min-width:54px;">
            <div id="cd-s" style="font-size:20px; font-weight:800; color:#0284C7;">00</div>
            <div style="font-size:10px; color:#64748B;">Seg</div>
          </div>
        </div>
      </div>
    </div>
    <script>
      function actualizarReloj() {
        const meta = new Date("2027-01-01T00:00:00-04:00").getTime();
        const ahora = new Date().getTime();
        const diff = Math.max(0, meta - ahora);
        const h = Math.floor(diff / (1000 * 60 * 60));
        const m = Math.floor((diff % (1000 * 60 * 60)) / (1000 * 60));
        const s = Math.floor((diff % (1000 * 60)) / 1000);
        document.getElementById("cd-h").innerText = String(h).padStart(2, "0");
        document.getElementById("cd-m").innerText = String(m).padStart(2, "0");
        document.getElementById("cd-s").innerText = String(s).padStart(2, "0");
      }
      setInterval(actualizarReloj, 1000);
      actualizarReloj();

      const canvas = document.getElementById("fw-canvas");
      const ctx = canvas.getContext("2d");
      let particles = [];
      function lanzarFuegos() {
        canvas.width = canvas.offsetWidth;
        canvas.height = canvas.offsetHeight;
        const colors = ["#FACC15", "#38BDF8", "#F472B6", "#A78BFA", "#34D399"];
        for (let b = 0; b < 3; b++) {
          const cx = Math.random() * canvas.width;
          const cy = Math.random() * (canvas.height * 0.6);
          for (let i = 0; i < 35; i++) {
            const ang = (Math.PI * 2 * i) / 35;
            const spd = 1.5 + Math.random() * 3;
            particles.push({x: cx, y: cy, vx: Math.cos(ang)*spd, vy: Math.sin(ang)*spd, alpha: 1, color: colors[Math.floor(Math.random()*colors.length)]});
          }
        }
      }
      function animar() {
        ctx.clearRect(0, 0, canvas.width, canvas.height);
        particles.forEach((p, idx) => {
          p.x += p.vx; p.y += p.vy; p.vy += 0.04; p.alpha -= 0.018;
          ctx.globalAlpha = Math.max(0, p.alpha);
          ctx.fillStyle = p.color;
          ctx.beginPath(); ctx.arc(p.x, p.y, 3, 0, Math.PI * 2); ctx.fill();
          if (p.alpha <= 0) particles.splice(idx, 1);
        });
        requestAnimationFrame(animar);
      }
      animar();
      setTimeout(lanzarFuegos, 600);
    </script>
    """, height=340)


    
# hasta aqui el banner de año nuevo luego debemos quitarlo
    

    p_solo_inst = p_filt.copy()
    if not p_solo_inst.empty:
        col_t_sem = "ULTIMA_TAREA" if "ULTIMA_TAREA" in p_solo_inst.columns else next((c for c in p_solo_inst.columns if "TAREA" in c), None)
        if col_t_sem:
            p_solo_inst = p_solo_inst[p_solo_inst[col_t_sem].apply(lambda x: clasificar_tarea_pendiente(x)[0] == "Pendiente Instalacion")].copy()

    meta_total = int(dim_filtrada["OBJETIVO"].sum())
    conectadas_total = len(v_filt)
    pendientes_total = len(p_solo_inst)
    cumplimiento = (conectadas_total / meta_total * 100) if meta_total > 0 else 0
    faltante = max(0, meta_total - conectadas_total)
    nec_diaria = math.ceil(faltante / dias_restantes) if faltante > 0 else 0
    gestores_activos_venta = v_filt["EDV_LIMPIO"].nunique()
    tendencia_total = conectadas_total + pendientes_total
    pct_tendencia = (tendencia_total / meta_total * 100) if meta_total > 0 else 0

    c1, c2, c3, c4, c5, c6, c7 = st.columns(7)
    c1.markdown(f'<div class="kpi-card"><div class="kpi-title">🎯 OBJETIVO MES</div><div class="kpi-value">{meta_total:,}</div><div class="kpi-sub">Faltante: {faltante:,}</div></div>', unsafe_allow_html=True)
    c2.markdown(f'<div class="kpi-card"><div class="kpi-title">✅ VENTAS CONECTADAS</div><div class="kpi-value">{conectadas_total:,}</div><div class="kpi-sub">Cuentas únicas FTTH</div></div>', unsafe_allow_html=True)
    c3.markdown(f'<div class="kpi-card"><div class="kpi-title">📈 % CUMPLIMIENTO</div><div class="kpi-value">{cumplimiento:.1f}%</div><div class="kpi-sub">Estado: {"EN META" if cumplimiento >= 100 else "EN SEGUIMIENTO"}</div></div>', unsafe_allow_html=True)
    c4.markdown(f'<div class="kpi-card"><div class="kpi-title">⏳ PENDIENTES</div><div class="kpi-value">{pendientes_total:,}</div><div class="kpi-sub">En ruta técnica</div></div>', unsafe_allow_html=True)
    c5.markdown(f'<div class="kpi-card"><div class="kpi-title">🚀 TENDENCIA</div><div class="kpi-value">{tendencia_total:,}</div><div class="kpi-sub">Proy: {pct_tendencia:.1f}%</div></div>', unsafe_allow_html=True)
    c6.markdown(f'<div class="kpi-card"><div class="kpi-title">⚡ NECESIDAD DIARIA</div><div class="kpi-value">{nec_diaria}</div><div class="kpi-sub">Restan {dias_restantes} días</div></div>', unsafe_allow_html=True)
    c7.markdown(f'<div class="kpi-card"><div class="kpi-title">👥 GESTORES ACTIVOS</div><div class="kpi-value">{gestores_activos_venta}/{len(dim_filtrada)}</div><div class="kpi-sub">Prom: {(conectadas_total/max(1, len(dim_filtrada))):.1f} vtas</div></div>', unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)
    archivos_hist = [f for f in os.listdir(CARPETA_DATOS) if "HISTORICO" in f.upper() and "NOVIEMBRE" not in f.upper() and f.endswith((".xlsx", ".xls"))] if os.path.exists(CARPETA_DATOS) else []
    if archivos_hist:
        with st.container(border=True):
            st.markdown("**📈 Evolución Histórica Mensual de Ventas Conectadas**")
            xl_h = pd.ExcelFile(os.path.join(CARPETA_DATOS, archivos_hist[0]))
            hoja_h = next((s for s in xl_h.sheet_names if "HIST" in s.upper()), xl_h.sheet_names[0])
            df_h_mes = xl_h.parse(hoja_h)
            if not any("GESTOR" in str(c).upper() or "NOMBRE" in str(c).upper() for c in df_h_mes.columns):
                df_h_mes = xl_h.parse(hoja_h, header=1)
            df_h_mes.columns = [str(c).strip() for c in df_h_mes.columns]
            col_nom_h = next((c for c in df_h_mes.columns if "GESTOR" in c.upper() or "NOMBRE" in c.upper()), df_h_mes.columns[1])
            df_h_mes[col_nom_h] = df_h_mes[col_nom_h].astype(str).str.strip().str.upper()
            gestores_visibles = set(dim_filtrada["EDV_LIMPIO"].astype(str).str.strip().str.upper())
            df_h_filt = df_h_mes[df_h_mes[col_nom_h].isin(gestores_visibles)].copy()
            cols_meses = [c for c in df_h_filt.columns if any(m in c.upper() for m in ["ENE", "FEB", "MAR", "ABR", "MAY", "JUN", "JUL", "AGO", "SEP", "OCT", "NOV", "DIC"])]
            datos_evol = []
            for cm in cols_meses:
                df_h_filt[cm] = pd.to_numeric(df_h_filt[cm], errors="coerce").fillna(0)
                datos_evol.append({"MES": cm, "VENTAS": int(df_h_filt[cm].sum())})

            if not fact_historico.empty:
                df_base_nd = fact_historico[fact_historico["EDV_LIMPIO"].astype(str).str.strip().str.upper().isin(gestores_visibles)].copy()
                df_base_nd["DT_ND"] = pd.to_datetime(df_base_nd["FECHA_DT"], errors="coerce")
                for m_num, m_lbl in [(11, "Nov-2026"), (12, "Dic-2026")]:
                    if not any(m_lbl.upper()[:3] in d["MES"].upper() for d in datos_evol):
                        cnt_m = int(((df_base_nd["DT_ND"].dt.year == 2026) & (df_base_nd["DT_ND"].dt.month == m_num)).sum())
                        if cnt_m > 0:
                            datos_evol.append({"MES": m_lbl, "VENTAS": cnt_m})

            if datos_evol:
                totales_mes = pd.DataFrame(datos_evol)
                max_v = max(totales_mes["VENTAS"].max(), 1)
                fig_evol = px.bar(totales_mes, x="MES", y="VENTAS", text="VENTAS", color="MES", color_discrete_sequence=["#93C5FD", "#A5B4FC", "#C4B5FD", "#7DD3FC", "#DDD6FE", "#BAE6FD"])
                fig_evol.update_traces(textposition="outside", textfont=dict(size=13, color="#334155"), marker_line_color="#818CF8", marker_line_width=1, hovertemplate="<b>%{x}</b><br>Ventas Conectadas: %{y}<extra></extra>")
                fig_evol.update_layout(height=250, showlegend=False, margin=dict(l=10, r=10, t=28, b=10), plot_bgcolor="white", xaxis_title="", yaxis_title="", xaxis_type="category", xaxis=dict(fixedrange=True), yaxis=dict(fixedrange=True, range=[0, max_v * 1.30]), dragmode=False)
                st.plotly_chart(fig_evol, use_container_width=True, config={"displayModeBar": False})

    g1, g2 = st.columns([1.4, 1])
    with g1:
        with st.container(border=True):
            st.markdown("**📊 Ventas Conectadas por Fecha (Mes Actual)**")
            col_f_diaria = next((c for c in v_filt.columns if "INSTALACI" in str(c).upper()), next((c for c in v_filt.columns if "FECHA" in str(c).upper()), None))
            if col_f_diaria and not v_filt.empty:
                df_d = v_filt.copy()
                df_d["DT_DIA"] = pd.to_datetime(df_d[col_f_diaria], format="mixed", dayfirst=True, errors="coerce")
                df_d = df_d.dropna(subset=["DT_DIA"]).copy()
                df_d["FECHA_ORD"] = df_d["DT_DIA"].dt.date
                res_dia = df_d.groupby("FECHA_ORD").size().reset_index(name="VENTAS").sort_values("FECHA_ORD")
                res_dia["FECHA_LBL"] = pd.to_datetime(res_dia["FECHA_ORD"]).dt.strftime("%d/%m")
                max_vd = max(res_dia["VENTAS"].max(), 1)

                paleta_lila = ["#C499CA", "#B794F4", "#D8B4FE", "#A78BFA", "#E9D5FF"]
                fig_bar_dia = px.bar(
                    res_dia, x="FECHA_LBL", y="VENTAS", text="VENTAS",
                    color="FECHA_LBL", color_discrete_sequence=paleta_lila
                )
                fig_bar_dia.update_traces(
                    textposition="outside",
                    textfont=dict(size=12, color="#3B1C78", weight="bold"),
                    marker_line_color="#9333EA",
                    marker_line_width=0.8,
                    hovertemplate="<b>Fecha: %{x}</b><br>Conectadas: %{y}<extra></extra>"
                )
                fig_bar_dia.update_layout(
                    height=280, showlegend=False,
                    margin=dict(l=8, r=8, t=28, b=15), plot_bgcolor="white",
                    xaxis_title="", yaxis_title="", xaxis_type="category",
                    xaxis=dict(fixedrange=True, tickangle=-45, tickfont=dict(size=10, color="#334155")),
                    yaxis=dict(fixedrange=True, gridcolor="#F3F0FF", range=[0, max_vd * 1.28], title=""),
                    dragmode=False
                )
                st.plotly_chart(fig_bar_dia, use_container_width=True, config={"displayModeBar": False})
            else:
                st.info("Sin ventas conectadas registradas en el mes actual.")


    with g2:
        with st.container(border=True):
            st.markdown("**🍩 Participación por Plan / Paquete**")
            col_plan = next((c for c in v_filt.columns if "PAQUETE" in c or "PLAN" in c), "SERVICIO")
            if col_plan in v_filt.columns and not v_filt.empty:
                res_plan = v_filt[col_plan].fillna("SIN ESPECIFICAR").astype(str).value_counts().head(6).reset_index()
                res_plan.columns = ["PLAN", "CANTIDAD"]
                fig_donut = px.pie(res_plan, names="PLAN", values="CANTIDAD", hole=0.55, color_discrete_sequence=["#4A148C", "#10B981", "#2563EB", "#F59E0B", "#EC4899", "#06B6D4"])
                fig_donut.update_layout(height=280, margin=dict(l=10, r=10, t=10, b=10), showlegend=True)
                st.plotly_chart(fig_donut, width="stretch")

    ventas_g = v_filt.groupby("EDV_LIMPIO").size().reset_index(name="CONECTADAS")
    pend_g = p_solo_inst.groupby("EDV_LIMPIO").size().reset_index(name="PENDIENTES") if not p_solo_inst.empty else pd.DataFrame(columns=["EDV_LIMPIO", "PENDIENTES"])
    ranking = dim_filtrada[["PROFESIONAL", "EDV_LIMPIO", "OBJETIVO"]].merge(ventas_g, on="EDV_LIMPIO", how="left").merge(pend_g, on="EDV_LIMPIO", how="left")
    ranking = ranking.rename(columns={"EDV_LIMPIO": "GESTOR"})
    ranking["CONECTADAS"] = ranking["CONECTADAS"].fillna(0).astype(int)
    ranking["PENDIENTES"] = ranking["PENDIENTES"].fillna(0).astype(int)
    ranking["OBJETIVO"] = ranking["OBJETIVO"].astype(int)
    ranking["DIFERENCIA"] = (ranking["OBJETIVO"] - ranking["CONECTADAS"]).clip(lower=0)
    ranking["% CUMP."] = ranking.apply(lambda r: f"{round((r['CONECTADAS'] / r['OBJETIVO'] * 100), 1)}%" if r["OBJETIVO"] > 0 else "0.0%", axis=1)
    ranking["NEC. DIARIA"] = (ranking["DIFERENCIA"] / dias_restantes).apply(math.ceil)
    ranking["TENDENCIA"] = ranking["CONECTADAS"] + ranking["PENDIENTES"]
    ranking = ranking.sort_values(by=["CONECTADAS", "OBJETIVO"], ascending=False).reset_index(drop=True)
    ranking.insert(0, "POSICIÓN", ranking.index + 1)
    subtab1, subtab2 = st.tabs(["👤 Por Gestor (Semáforo)", "🏢 Por Profesional"])

    with subtab1:
        reglas_s = {
            "% CUMP.": lambda v: "pill-green" if float(v.replace("%","")) >= 80 else ("pill-yellow" if float(v.replace("%","")) >= 45 else "pill-red"),
            "TENDENCIA": lambda v: "pill-blue"
        }
        render_tabla_corporativa(ranking, "Semaforo_Posiciones.xlsx", reglas_pildora=reglas_s, cols_negrita=["POSICIÓN", "GESTOR", "CONECTADAS"])
    with subtab2:
        res_prof = ranking.groupby("PROFESIONAL")[["OBJETIVO", "CONECTADAS", "DIFERENCIA", "PENDIENTES", "TENDENCIA"]].sum().reset_index()
        res_prof["% CUMP."] = (res_prof["CONECTADAS"] / res_prof["OBJETIVO"] * 100).round(1).astype(str) + "%"
        render_tabla_corporativa(res_prof, "Resumen_Profesional.xlsx", reglas_pildora={"% CUMP.": lambda v: "pill-green" if float(v.replace("%","")) >= 80 else "pill-yellow"}, cols_negrita=["PROFESIONAL", "CONECTADAS"])

elif mod == "Ventas Conectadas":
    st.subheader("📈 Detalle de Ventas Conectadas FTTH")
    df_v = v_filt.copy()
    if busq_cuenta:
        df_v = df_v[df_v.astype(str).apply(lambda x: x.str.contains(busq_cuenta, case=False, na=False)).any(axis=1)]
    if busq_texto:
        df_v = df_v[df_v.astype(str).apply(lambda x: x.str.contains(busq_texto, case=False, na=False)).any(axis=1)]

    df_show_v = pd.DataFrame()
    if not df_v.empty:
        df_v = df_v.reset_index(drop=True)
        df_show_v["N°"] = df_v.index + 1
        if "FECHA INSTALACIÓN" in df_v.columns: df_show_v["FECHA INSTALACIÓN"] = df_v["FECHA INSTALACIÓN"]
        if "CUENTA" in df_v.columns: df_show_v["CUENTA"] = df_v["CUENTA"]
        col_cli_v = "NOMBRE CLIENTE" if "NOMBRE CLIENTE" in df_v.columns else next((c for c in df_v.columns if "NOMBRE" in c and "EDV" not in c), None)
        if col_cli_v: df_show_v["NOMBRE CLIENTE"] = df_v[col_cli_v]
        col_pl = "PAQUETE/PLAN" if "PAQUETE/PLAN" in df_v.columns else next((c for c in ["PAQUETE", "PLAN", "SERVICIO"] if c in df_v.columns), None)
        if col_pl: df_show_v["PLAN"] = df_v[col_pl]

        col_loc = next((c for c in ["LOCALIDAD", "CIUDAD", "DEPARTAMENTO", "ZONA"] if c in df_v.columns), None)
        if col_loc: df_show_v["LOCALIDAD"] = df_v[col_loc]
        df_show_v["GESTOR"] = df_v["EDV_LIMPIO"]

    render_tabla_corporativa(df_show_v, "Ventas_Conectadas.xlsx", reglas_pildora={"PLAN": lambda v: "pill-blue"}, cols_negrita=["N°", "CUENTA", "GESTOR"])

elif mod == "Pendientes y Seguimiento":
    st.subheader("⏳ Pendientes y Seguimiento FTTH")
    df_p = p_filt.copy()
    if busq_cuenta and not df_p.empty:
        df_p = df_p[df_p.astype(str).apply(lambda x: x.str.contains(busq_cuenta, case=False, na=False)).any(axis=1)]
    if busq_texto and not df_p.empty:
        df_p = df_p[df_p.astype(str).apply(lambda x: x.str.contains(busq_texto, case=False, na=False)).any(axis=1)]

    if not df_p.empty:
        col_t = "ULTIMA_TAREA" if "ULTIMA_TAREA" in df_p.columns else next((c for c in df_p.columns if "TAREA" in c), None)
        clasif = df_p[col_t].apply(clasificar_tarea_pendiente) if col_t else pd.Series([("Pendiente Instalacion", "-", 1)] * len(df_p), index=df_p.index)
        df_p["DETALLE_CONS"] = [c[0] for c in clasif]
        df_p["TAREA_ESP"] = [c[1] for c in clasif]
        df_p["ETAPA_NUM"] = [c[2] for c in clasif]
        def limpiar_cta_cmp(serie):
            return serie.astype(str).str.strip().str.replace(r"\.0$", "", regex=True).str.lstrip("0")

        ctas_conectadas = set()
        for df_v_ref in [fact_ventas, fact_historico]:
            if df_v_ref is not None and not df_v_ref.empty:
                for c_v in [c for c in df_v_ref.columns if "CUENTA" in str(c).upper()]:
                    ctas_conectadas.update(limpiar_cta_cmp(df_v_ref[c_v]).dropna().tolist())
        ctas_conectadas.discard("")
        ctas_conectadas.discard("nan")
        ctas_conectadas.discard("None")

        cols_cta_p = [c for c in df_p.columns if "CUENTA" in str(c).upper()]
        if cols_cta_p and ctas_conectadas:
            en_conectadas = pd.Series(False, index=df_p.index)
            for c_p in cols_cta_p:
                en_conectadas = en_conectadas | limpiar_cta_cmp(df_p[c_p]).isin(ctas_conectadas)
            ya_conectado = (df_p["DETALLE_CONS"] == "Instalado - Pendiente cierre") & en_conectadas
            df_p = df_p[~ya_conectado].copy()



        
        col_pl = "PLAN_ORIGEN" if "PLAN_ORIGEN" in df_p.columns else next((c for c in df_p.columns if "PLAN" in c or "PAQUETE" in c), None)
        def get_tds(sub_df):
            if sub_df.empty or not col_pl:
                return 0, 0, 0
            s = sub_df[col_pl].astype(str).str.strip().str.upper()
            t = int(s.str.contains("TRIPLE|3P", regex=True).sum())
            d = int(s.str.contains("DOBLE|DUO|2P", regex=True).sum())
            simp = len(sub_df) - t - d
            return t, d, simp

        df_pi = df_p[df_p["DETALLE_CONS"] == "Pendiente Instalacion"]
        df_ic = df_p[df_p["DETALLE_CONS"] == "Instalado - Pendiente cierre"]
        df_rc = df_p[df_p["DETALLE_CONS"] == "Rechazado"]

        n_pend_inst, n_inst_cierre, n_rechazado, tot_p = len(df_pi), len(df_ic), len(df_rc), len(df_p)
        t1, d1, s1 = get_tds(df_pi)
        t2, d2, s2 = get_tds(df_ic)
        t3, d3, s3 = get_tds(df_rc)
        t4, d4, s4 = get_tds(df_p)

        def badge_tds(t, d, s):
            return f'<div style="font-size:0.75rem; line-height:1.25; color:#475569; font-weight:600; text-align:right;">🟣 Triples: {t}<br>🟠 Dobles: {d}<br>🔵 Simples: {s}</div>'

        p1, p2, p3, p4 = st.columns(4)
        p1.markdown(f'<div class="kpi-card"><div class="kpi-title">🛠️ PENDIENTES DE INSTALACIÓN</div><div style="display:flex; justify-content:space-between; align-items:center;"><div class="kpi-value">{n_pend_inst:,}</div>{badge_tds(t1, d1, s1)}</div><div class="kpi-sub">Etapas 1 a 4 (En ruta técnica)</div></div>', unsafe_allow_html=True)
        p2.markdown(f'<div class="kpi-card"><div class="kpi-title">✅ INSTALADOS (PEND. CIERRE)</div><div style="display:flex; justify-content:space-between; align-items:center;"><div class="kpi-value">{n_inst_cierre:,}</div>{badge_tds(t2, d2, s2)}</div><div class="kpi-sub">Etapa 0 (Cierre administrativo)</div></div>', unsafe_allow_html=True)
        p3.markdown(f'<div class="kpi-card"><div class="kpi-title">⚠️ RECHAZADOS</div><div style="display:flex; justify-content:space-between; align-items:center;"><div class="kpi-value">{n_rechazado:,}</div>{badge_tds(t3, d3, s3)}</div><div class="kpi-sub">Analizar el rechazo</div></div>', unsafe_allow_html=True)
        p4.markdown(f'<div class="kpi-card"><div class="kpi-title">📋 TOTAL EN BANDEJA</div><div style="display:flex; justify-content:space-between; align-items:center;"><div class="kpi-value">{tot_p:,}</div>{badge_tds(t4, d4, s4)}</div><div class="kpi-sub">Todos los registros cargados</div></div>', unsafe_allow_html=True)
        st.markdown("<br>", unsafe_allow_html=True)


        filtro_tarea = st.radio(
            "Filtrar vista rápida:",
            ["PENDIENTES DE INSTALACIÓN", "INSTALADOS (PEND. CIERRE)", "RECHAZADOS", "TODOS"],
            horizontal=True
        )
        if filtro_tarea == "PENDIENTES DE INSTALACIÓN":
            df_p = df_p[df_p["DETALLE_CONS"] == "Pendiente Instalacion"].copy()
        elif filtro_tarea == "INSTALADOS (PEND. CIERRE)":
            df_p = df_p[df_p["DETALLE_CONS"] == "Instalado - Pendiente cierre"].copy()
        elif filtro_tarea == "RECHAZADOS":
            df_p = df_p[df_p["DETALLE_CONS"] == "Rechazado"].copy()

    df_show_p = pd.DataFrame()
    if not df_p.empty:
        df_p = df_p.reset_index(drop=True)
        df_show_p["N°"] = df_p.index + 1
        if "SOLICITUD" in df_p.columns: df_show_p["SOLICITUD"] = df_p["SOLICITUD"]
        col_cta = next((c for c in df_p.columns if "CUENTA" in c), None)
        if col_cta: df_show_p["CUENTA"] = df_p[col_cta]
        col_cli_p = next((c for c in df_p.columns if any(k in c for k in ["NOMBRE", "CLIENTE", "RAZON", "TITULAR"])), None)
        if col_cli_p: df_show_p["NOMBRE CLIENTE"] = df_p[col_cli_p]
        col_loc_p = next((c for c in ["LOCALIDAD", "CIUDAD", "DEPARTAMENTO", "ZONA"] if c in df_p.columns), None)
        if col_loc_p: df_show_p["LOCALIDAD"] = df_p[col_loc_p]
        col_plan_p = "PLAN_ORIGEN" if "PLAN_ORIGEN" in df_p.columns else next((c for c in df_p.columns if "PLAN" in c or "PAQUETE" in c), None)
        if col_plan_p: df_show_p["PLAN"] = df_p[col_plan_p]

        df_show_p["DETALLE A CONSIDERAR"] = df_p["DETALLE_CONS"]
        df_show_p["ÚLTIMA TAREA"] = df_p[col_t].astype(str).str.strip() if col_t else "-"
        df_show_p["GESTOR"] = df_p["EDV_LIMPIO"]

        col_fec_p = next((c for c in df_p.columns if "FECHA" in c), None)
        if col_fec_p:
            fec_ing = pd.to_datetime(df_p[col_fec_p], dayfirst=True, errors="coerce")
            hoy_p = pd.Timestamp.now().normalize()
            dias_trans = (hoy_p - fec_ing.dt.normalize()).dt.days
            df_show_p["DÍAS INGRESO"] = dias_trans.apply(lambda d: f"{int(d)} días" if pd.notna(d) and d >= 0 else "-")
        else:
            df_show_p["DÍAS INGRESO"] = "-"

        if "COMENTARIO" in df_p.columns: df_show_p["COMENTARIO"] = df_p["COMENTARIO"]

    def color_dias(v):
        if v == "-": return "pill-blue"
        num = int(v.split()[0])
        return "pill-red" if num > 7 else ("pill-yellow" if num > 3 else "pill-green")

    def color_detalle(v):
        if "Instalado" in v: return "pill-green"
        if "Rechazado" in v: return "pill-red"
        return "pill-yellow"

    render_tabla_corporativa(
        df_show_p,
        "Pendientes_Seguimiento.xlsx",
        reglas_pildora={
            "DETALLE A CONSIDERAR": color_detalle,
            "DÍAS INGRESO": color_dias
        },
        cols_negrita=["N°", "SOLICITUD", "GESTOR"]
    )


elif mod == "Cartera y Mora":
    st.subheader("💳 Control de Pago de Facturas (Mora Preventiva)")
    df_m = m_filt.copy()
    if busq_cuenta and not df_m.empty:
        df_m = df_m[df_m.astype(str).apply(lambda x: x.str.contains(busq_cuenta, case=False, na=False)).any(axis=1)]
    if busq_texto and not df_m.empty:
        df_m = df_m[df_m.astype(str).apply(lambda x: x.str.contains(busq_texto, case=False, na=False)).any(axis=1)]

    if df_m.empty:
        st.warning("No hay registros de cartera/mora cruzados para los filtros actuales.")
    else:
        meses_es = {
            "01": "Enero", "02": "Febrero", "03": "Marzo", "04": "Abril",
            "05": "Mayo", "06": "Junio", "07": "Julio", "08": "Agosto",
            "09": "Septiembre", "10": "Octubre", "11": "Noviembre", "12": "Diciembre"
        }
        def formatear_periodo(val):
            s = re.sub(r"\D", "", str(val).strip())
            if len(s) >= 6 and s[:4].startswith("20") and s[4:6] in meses_es:
                return f"{meses_es[s[4:6]]} {s[:4]}"
            return str(val).strip()

        col_periodo = next((c for c in df_m.columns if any(k in c for k in ["PERIODO", "MES", "GESTION", "CICLO", "FECHA"]) and not c.startswith("FACT_") and not c.startswith("PAG_")), None)
        if not col_periodo:
            for c in df_m.columns:
                if df_m[c].astype(str).str.match(r"^202\d(0[1-9]|1[0-2])").any():
                    col_periodo = c
                    break

        if col_periodo:
            df_m["MES_GESTION"] = df_m[col_periodo].apply(formatear_periodo)
            df_m["_ORD_PER"] = df_m[col_periodo].astype(str).str.replace(r"\D", "", regex=True).str[:6]
            meses_ord = df_m[["MES_GESTION", "_ORD_PER"]].drop_duplicates().sort_values("_ORD_PER")["MES_GESTION"].tolist()
            opciones_mes = ["TODOS LOS MESES"] + meses_ord
            mes_sel = st.radio("🗓️ Seleccionar Mes de Gestión (Cohorte de Instalación):", opciones_mes, horizontal=True)
            if mes_sel != "TODOS LOS MESES":
                df_m = df_m[df_m["MES_GESTION"] == mes_sel].copy()


        df_m["PROFESIONAL"] = df_m["EDV_LIMPIO"].map(mapa_edv_prof).fillna("SIN ASIGNAR")
        df_m["GESTOR"] = df_m["EDV_LIMPIO"]

        resumen_meses = []
        nombres_meses = ["MES INICIAL", "MES 1", "MES 2", "MES 3", "MES 4", "MES 5"]
        tiene_mora = pd.Series(False, index=df_m.index)

        for i, etiq in enumerate(nombres_meses):
            c_pag, c_fact = f"PAG_{i}", f"FACT_{i}"
            if c_fact in df_m.columns:
                f_s = pd.to_numeric(df_m[c_fact], errors="coerce").fillna(0)
                p_s = pd.to_numeric(df_m[c_pag], errors="coerce").fillna(0) if c_pag in df_m.columns else pd.Series(0, index=df_m.index)
                tiene_mora = tiene_mora | ((f_s > 0) & (p_s <= 0))
                resumen_meses.append({"MES": etiq, "FACTURADAS": int((f_s > 0).sum()), "PAGADAS": int((p_s > 0).sum())})

        total_evaluados = len(df_m)
        clientes_pendientes = int(tiene_mora.sum())
        clientes_pagados = max(0, total_evaluados - clientes_pendientes)
        pct_pagados = (clientes_pagados / total_evaluados * 100) if total_evaluados > 0 else 0.0

        df_m["ESTADO_CLIENTE"] = ["PENDIENTE" if m else "PAGADO" for m in tiene_mora]

        m1, m2, m3, m4 = st.columns(4)
        m1.markdown(f'<div class="kpi-card"><div class="kpi-title">📋 CLIENTES EVALUADOS</div><div class="kpi-value">{total_evaluados:,}</div><div class="kpi-sub">Total cuentas en cartera</div></div>', unsafe_allow_html=True)
        m2.markdown(f'<div class="kpi-card"><div class="kpi-title">✅ CLIENTES PAGADOS</div><div class="kpi-value">{clientes_pagados:,}</div><div class="kpi-sub">Al día sin facturas pendientes</div></div>', unsafe_allow_html=True)
        m3.markdown(f'<div class="kpi-card"><div class="kpi-title">🚨 CLIENTES PENDIENTES DE PAGO</div><div class="kpi-value">{clientes_pendientes:,}</div><div class="kpi-sub">Con al menos 1 factura en mora</div></div>', unsafe_allow_html=True)
        m4.markdown(f'<div class="kpi-card"><div class="kpi-title">📈 % CLIENTES AL DÍA</div><div class="kpi-value">{pct_pagados:.1f}%</div><div class="kpi-sub">Efectividad de cobranza</div></div>', unsafe_allow_html=True)

        st.markdown("<br>", unsafe_allow_html=True)

        if resumen_meses:
            with st.container(border=True):
                st.markdown("**📊 Avance de Pagos por Mes (Cuentas Facturadas vs. Pagadas)**")
                df_res_m = pd.DataFrame(resumen_meses)
                fig_mora = go.Figure(data=[
                    go.Bar(name="Cuentas Facturadas", x=df_res_m["MES"], y=df_res_m["FACTURADAS"], text=df_res_m["FACTURADAS"], textposition="outside", marker_color="#1E3A8A"),
                    go.Bar(name="Cuentas Pagadas", x=df_res_m["MES"], y=df_res_m["PAGADAS"], text=df_res_m["PAGADAS"], textposition="outside", marker_color="#38BDF8")
                ])
                fig_mora.update_layout(barmode="group", height=290, margin=dict(l=10, r=10, t=25, b=10), plot_bgcolor="white")
                st.plotly_chart(fig_mora, width="stretch")

        tabla_mora = pd.DataFrame(index=df_m.index)
        tooltips_mora = pd.DataFrame("", index=df_m.index, columns=[])

        if "MES_GESTION" in df_m.columns: tabla_mora["MES GESTIÓN"] = df_m["MES_GESTION"]
        if "CTA_CUENTA_DES" in df_m.columns: tabla_mora["CUENTA"] = df_m["CTA_CUENTA_DES"]
        tabla_mora["GESTOR"] = df_m["GESTOR"]
        col_cli = next((c for c in df_m.columns if "NOMBRE" in c or "CLIENTE" in c), None)
        if col_cli: tabla_mora["NOMBRE CLIENTE"] = df_m[col_cli]

        cols_tel = [c for c in df_m.columns if "TEL" in c or "CEL" in c or "FONO" in c or "LINEA" in c]
        for idx_t, ct in enumerate(cols_tel[:2], 1):
            tabla_mora[f"TELÉFONO {idx_t}"] = (
                df_m[ct]
                .fillna("")
                .astype(str)
                .str.strip()
                .str.replace(r"\.0$", "", regex=True)
                .replace({"": "-", "0": "-", "nan": "-", "None": "-"})
            )


        col_pl_m = next((c for c in df_m.columns if "PLAN" in c or "PAQUETE" in c), None)
        if col_pl_m: tabla_mora["PLAN"] = df_m[col_pl_m]

        reglas_m = {}
        for i, etiq in enumerate(nombres_meses):
            c_pag, c_fact = f"PAG_{i}", f"FACT_{i}"
            if c_pag in df_m.columns:
                pag_num = pd.to_numeric(df_m[c_pag], errors="coerce").fillna(0)
                fact_num = pd.to_numeric(df_m[c_fact], errors="coerce").fillna(0) if c_fact in df_m.columns else pd.Series(0, index=df_m.index)
                deuda_mes = (fact_num - pag_num).clip(lower=0)

                tabla_mora[etiq] = ["SI" if p > 0 else ("NO" if f > 0 else "-") for p, f in zip(pag_num, fact_num)]
                tooltips_mora[etiq] = [f"Monto a pagar: Bs. {d:,.2f}" if (p <= 0 and f > 0) else "" for p, f, d in zip(pag_num, fact_num, deuda_mes)]
                reglas_m[etiq] = lambda v: "pill-green" if v == "SI" else ("pill-red" if v == "NO" else "pill-blue")

        mtab3, mtab1, mtab2 = st.tabs(["📋 Detalle por Cliente", "👤 Resumen por Gestor", "🏢 Resumen por Profesional"])
        with mtab1:
            res_mg = df_m.groupby(["PROFESIONAL", "GESTOR"]).agg(
                EVALUADOS=("GESTOR", "count"),
                PAGADOS=("ESTADO_CLIENTE", lambda s: int((s == "PAGADO").sum())),
                PENDIENTES=("ESTADO_CLIENTE", lambda s: int((s == "PENDIENTE").sum()))
            ).reset_index().sort_values("PENDIENTES", ascending=False)
            res_mg["% AL DÍA"] = (res_mg["PAGADOS"] / res_mg["EVALUADOS"] * 100).round(1).astype(str) + "%"
            render_tabla_corporativa(res_mg, "Mora_Por_Gestor.xlsx", reglas_pildora={"PENDIENTES": lambda v: "pill-red" if int(v) > 0 else "pill-green", "PAGADOS": lambda v: "pill-green"}, cols_negrita=["GESTOR"])
        with mtab2:
            res_mp = df_m.groupby("PROFESIONAL").agg(
                EVALUADOS=("GESTOR", "count"),
                PAGADOS=("ESTADO_CLIENTE", lambda s: int((s == "PAGADO").sum())),
                PENDIENTES=("ESTADO_CLIENTE", lambda s: int((s == "PENDIENTE").sum()))
            ).reset_index().sort_values("PENDIENTES", ascending=False)
            res_mp["% AL DÍA"] = (res_mp["PAGADOS"] / res_mp["EVALUADOS"] * 100).round(1).astype(str) + "%"
            render_tabla_corporativa(res_mp, "Mora_Por_Profesional.xlsx", reglas_pildora={"PENDIENTES": lambda v: "pill-red" if int(v) > 0 else "pill-green", "PAGADOS": lambda v: "pill-green"}, cols_negrita=["PROFESIONAL"])
        with mtab3:
            render_tabla_corporativa(tabla_mora, "Cartera_Mora_Clientes.xlsx", reglas_pildora=reglas_m, cols_negrita=["CUENTA", "GESTOR"], tooltips_df=tooltips_mora)

elif mod == "Historico MTD":
    st.subheader("📅 Histórico de Ventas Conectadas: MTD vs LMTD")
    if fact_historico.empty:
        st.info("Aún no hay registros históricos acumulados. Sube tu base de ventas conectadas para iniciar el historial.")
    else:
        hist_f = fact_historico[fact_historico["EDV_LIMPIO"].isin(gestores_activos)].copy()
        if busq_cuenta:
            hist_f = hist_f[hist_f["CUENTA"].astype(str).str.contains(busq_cuenta, case=False, na=False)]
        if busq_texto:
            hist_f = hist_f[
                hist_f["CLIENTE"].astype(str).str.contains(busq_texto, case=False, na=False) |
                hist_f["LOCALIDAD"].astype(str).str.contains(busq_texto, case=False, na=False)
            ]

        hist_f["DT"] = pd.to_datetime(hist_f["FECHA_DT"], errors="coerce")
        validos = hist_f.dropna(subset=["DT"]).copy()

        if validos.empty:
            st.warning("No se encontraron fechas válidas en el historial acumulado.")
        else:
            hoy_corte = validos["DT"].max()
            dia_corte = hoy_corte.day
            mes_act = hoy_corte.to_period("M")
            mes_ant = mes_act - 1

            mtd_df = validos[(validos["DT"].dt.to_period("M") == mes_act) & (validos["DT"].dt.day <= dia_corte)]
            lmtd_df = validos[(validos["DT"].dt.to_period("M") == mes_ant) & (validos["DT"].dt.day <= dia_corte)]

            tot_mtd = len(mtd_df)
            tot_lmtd = len(lmtd_df)
            dif_mtd = tot_mtd - tot_lmtd
            var_pct = ((tot_mtd - tot_lmtd) / tot_lmtd * 100) if tot_lmtd > 0 else (100.0 if tot_mtd > 0 else 0.0)
            color_var = "kpi-green" if dif_mtd >= 0 else "kpi-red"
            signo = "+" if dif_mtd >= 0 else ""

            hm1, hm2, hm3, hm4 = st.columns(4)
            with hm1:
                st.markdown(f'<div class="kpi-card"><div class="kpi-title">MTD ({mes_act} al día {dia_corte})</div><div class="kpi-value">{tot_mtd}</div><div class="kpi-sub">Mes actual acumulado</div></div>', unsafe_allow_html=True)
            with hm2:
                st.markdown(f'<div class="kpi-card"><div class="kpi-title">LMTD ({mes_ant} al día {dia_corte})</div><div class="kpi-value">{tot_lmtd}</div><div class="kpi-sub">Mismo periodo mes anterior</div></div>', unsafe_allow_html=True)
            with hm3:
                st.markdown(f'<div class="kpi-card"><div class="kpi-title">DIFERENCIA NETA</div><div class="kpi-value">{signo}{dif_mtd}</div><div class="kpi-sub"><span class="{color_var}">{signo}{var_pct:.1f}% vs mes anterior</span></div></div>', unsafe_allow_html=True)
            with hm4:
                st.markdown(f'<div class="kpi-card"><div class="kpi-title">HISTÓRICO TOTAL</div><div class="kpi-value">{len(validos)}</div><div class="kpi-sub">Ventas acumuladas guardadas</div></div>', unsafe_allow_html=True)

            st.write("")
            htab1, htab2 = st.tabs(["📊 Comparativo MTD vs LMTD por Gestor", "📅 Archivo Histórico Mensual"])
            with htab1:
                base_comp = dim_filtrada[["PROFESIONAL", "EDV_LIMPIO"]].rename(columns={"EDV_LIMPIO": "GESTOR"}).copy()
                g_mtd = mtd_df.groupby("EDV_LIMPIO").size().reset_index(name="MTD_ACTUAL")
                g_lmtd = lmtd_df.groupby("EDV_LIMPIO").size().reset_index(name="LMTD_ANTERIOR")
                comp = base_comp.merge(g_mtd, left_on="GESTOR", right_on="EDV_LIMPIO", how="left").drop(columns=["EDV_LIMPIO"], errors="ignore")
                comp = comp.merge(g_lmtd, left_on="GESTOR", right_on="EDV_LIMPIO", how="left").drop(columns=["EDV_LIMPIO"], errors="ignore")
                comp[["MTD_ACTUAL", "LMTD_ANTERIOR"]] = comp[["MTD_ACTUAL", "LMTD_ANTERIOR"]].fillna(0).astype(int)
                comp["DIFERENCIA"] = comp["MTD_ACTUAL"] - comp["LMTD_ANTERIOR"]
                comp = comp.sort_values(["MTD_ACTUAL", "DIFERENCIA"], ascending=[False, False])
                render_tabla_corporativa(
                    comp,
                    "Comparativo_MTD_vs_LMTD.xlsx",
                    reglas_pildora={"DIFERENCIA": lambda v: "pill-green" if int(v) > 0 else ("pill-red" if int(v) < 0 else "pill-blue")},
                    cols_negrita=["GESTOR", "MTD_ACTUAL"]
                )
            with htab2:
                st.markdown("#### 📂 Ventas Conectadas por Meses")
                meses_nombre = {1: "Ene", 2: "Feb", 3: "Mar", 4: "Abr", 5: "May", 6: "Jun", 7: "Jul", 8: "Ago", 9: "Sep", 10: "Oct", 11: "Nov", 12: "Dic"}
                col_gest = "GESTOR" if "GESTOR" in hist_f.columns else "EDV_LIMPIO"
                if not validos.empty:
                    mes_actual_bo = (pd.Timestamp.utcnow() - pd.Timedelta(hours=4)).to_period("M")
                    validos["PERIODO_M"] = validos["DT"].dt.to_period("M")
                    periodos_ord = sorted([p for p in validos["PERIODO_M"].unique() if p < mes_actual_bo], reverse=True)
                    if periodos_ord:
                        nombres_tabs = [f"Ventas {meses_nombre[p.month]} {p.year}" for p in periodos_ord]
                        subtabs = st.tabs(nombres_tabs)
                        for idx, per in enumerate(periodos_ord):
                            with subtabs[idx]:
                                df_mes_h = validos[validos["PERIODO_M"] == per].reset_index(drop=True)
                                tabla_m = df_mes_h[["FECHA_TXT", "CUENTA", "CLIENTE", "PLAN", "LOCALIDAD", col_gest, "PROFESIONAL"]].copy()
                                tabla_m.columns = ["FECHA INSTALACIÓN", "CUENTA", "CLIENTE", "PLAN", "LOCALIDAD", "GESTOR", "PROFESIONAL"]
                                tabla_m.insert(0, "N°", df_mes_h.index + 1)
                                nombre_xlsx = f"Ventas_{meses_nombre[per.month]}_{per.year}.xlsx"
                                render_tabla_corporativa(tabla_m, nombre_xlsx, cols_negrita=["N°", "CUENTA", "GESTOR"])
                    else:
                        st.info("Aún no hay meses cerrados cargados en el histórico.")
                else:
                    st.info("No hay ventas con fecha válida para mostrar por mes.")

elif mod == "Ingresos Diarios":
    st.subheader("📝 Control de Ingresos Diarios del Mes (Acumulado Mañana/Tarde)")
    if fact_ingresos_hist.empty:
        st.info("Aún no hay ingresos guardados. Sube la base de Pendientes para iniciar el registro diario.")
    else:
        df_ih = fact_ingresos_hist.copy()
        df_ih["DT"] = pd.to_datetime(df_ih["FECHA_ING_DT"], errors="coerce")
        df_ih = df_ih.dropna(subset=["DT"]).copy()

        # Detectar mes actual automáticamente (hora Bolivia UTC-4)
        ahora_bo = pd.Timestamp.utcnow() - pd.Timedelta(hours=4)
        mes_actual_p = ahora_bo.to_period("M")

        df_mes = df_ih[(df_ih["DT"].dt.to_period("M") == mes_actual_p) & (df_ih["EDV_LIMPIO"].isin(gestores_activos))].copy()

        c_f1, c_f2 = st.columns([2, 2])
        with c_f1:
            canales_disp = ["TODOS"] + sorted(dim_filtrada["CANAL"].unique().tolist()) if "CANAL" in dim_filtrada.columns else ["TODOS", "GESTORES"]
            canal_sel = st.selectbox("🏢 Filtrar por Canal:", canales_disp, index=0)
        with c_f2:
            dia_max = int(ahora_bo.day)
            if not df_mes.empty:
                dia_max = max(dia_max, int(df_mes["DT"].dt.day.max()))
            dias_lista = list(range(1, dia_max + 1))
            dia_foco = st.selectbox("📅 Día para resumen de cierre:", dias_lista, index=len(dias_lista) - 1, format_func=lambda d: f"{d:02d}-{mes_actual_p.strftime('%b').lower()}")

        dim_canal = dim_filtrada.copy()
        if canal_sel != "TODOS" and "CANAL" in dim_canal.columns:
            dim_canal = dim_canal[dim_canal["CANAL"] == canal_sel]

        df_mes = df_mes[df_mes["EDV_LIMPIO"].isin(dim_canal["EDV_LIMPIO"])].copy()

        meses_es = {1: "ene", 2: "feb", 3: "mar", 4: "abr", 5: "may", 6: "jun", 7: "jul", 8: "ago", 9: "sep", 10: "oct", 11: "nov", 12: "dic"}
        abr_mes = meses_es[ahora_bo.month]
        cols_dias = [f"{d:02d}-{abr_mes}".upper() for d in dias_lista]

        # Matriz base con PROFESIONAL y GESTOR
        matriz_g = dim_canal[["PROFESIONAL", "EDV_LIMPIO"]].rename(columns={"EDV_LIMPIO": "GESTOR"}).copy()
        for d, col_d in zip(dias_lista, cols_dias):
            sub_d = df_mes[df_mes["DT"].dt.day == d].groupby("EDV_LIMPIO").size()
            matriz_g[col_d] = matriz_g["GESTOR"].map(sub_d).fillna(0).astype(int)

        matriz_g["TOTAL"] = matriz_g[cols_dias].sum(axis=1).astype(int)
        matriz_g = matriz_g.sort_values(["TOTAL", "PROFESIONAL", "GESTOR"], ascending=[False, True, True]).reset_index(drop=True)

        col_foco_str = f"{dia_foco:02d}-{abr_mes}".upper()
        tot_mes_ing = int(matriz_g["TOTAL"].sum())
        tot_dia_foco = int(matriz_g[col_foco_str].sum()) if col_foco_str in matriz_g.columns else 0
        sin_ing_foco = int((matriz_g[col_foco_str] == 0).sum()) if col_foco_str in matriz_g.columns else 0

        ik1, ik2, ik3 = st.columns(3)
        with ik1:
            st.markdown(f'<div class="kpi-card"><div class="kpi-title">INGRESOS DEL DÍA ({col_foco_str})</div><div class="kpi-value">{tot_dia_foco}</div><div class="kpi-sub">Solicitudes ingresadas en el día</div></div>', unsafe_allow_html=True)
        with ik2:
            st.markdown(f'<div class="kpi-card"><div class="kpi-title">ACUMULADO MES ({abr_mes.upper()})</div><div class="kpi-value">{tot_mes_ing}</div><div class="kpi-sub"><span class="kpi-green">Guardado mañana y tarde</span></div></div>', unsafe_allow_html=True)
        with ik3:
            st.markdown(f'<div class="kpi-card"><div class="kpi-title">EN CERO EL {col_foco_str}</div><div class="kpi-value">{sin_ing_foco}</div><div class="kpi-sub"><span class="kpi-red">Gestores sin ingreso ese día</span></div></div>', unsafe_allow_html=True)

        st.write("")

        def render_matriz_corporativa(df_mat, nombre_archivo, col_principal):
            html_t = '<div class="corp-table-card"><table class="corp-table"><thead><tr>'
            for col in df_mat.columns:
                html_t += f'<th>{col}</th>'
            html_t += '</tr></thead><tbody>'

            for _, row in df_mat.iterrows():
                html_t += '<tr>'
                for col in df_mat.columns:
                    val = row[col]
                    if col in cols_dias:
                        v_int = int(val)
                        clase_p = "pill-green" if v_int > 0 else "pill-red"
                        html_t += f'<td><span class="{clase_p}">{v_int}</span></td>'
                    elif col in [col_principal, "TOTAL"]:
                        html_t += f'<td class="td-bold">{val}</td>'
                    else:
                        html_t += f'<td>{val}</td>'
                html_t += '</tr>'

            # Fila TOTAL DÍA al pie con el mismo estilo corporativo
            html_t += '<tr style="background-color:#F4F5F8; border-top:2px solid #E2E8F0;">'
            for col in df_mat.columns:
                if col == col_principal:
                    html_t += '<td class="td-bold">TOTAL DÍA</td>'
                elif col in cols_dias or col == "TOTAL":
                    suma_c = int(df_mat[col].sum())
                    html_t += f'<td class="td-bold">{suma_c}</td>'
                else:
                    html_t += '<td></td>'
            html_t += '</tr></tbody></table></div>'

            st.markdown(html_t, unsafe_allow_html=True)

            # Exportación Excel con fila total
            fila_tot = {c: "" for c in df_mat.columns}
            fila_tot[col_principal] = "TOTAL DÍA"
            for c in cols_dias + ["TOTAL"]:
                fila_tot[c] = int(df_mat[c].sum())
            df_exp = pd.concat([df_mat, pd.DataFrame([fila_tot])], ignore_index=True)

            buf = io.BytesIO()
            with pd.ExcelWriter(buf, engine="openpyxl") as writer:
                df_exp.to_excel(writer, index=False, sheet_name="Ingresos_Diarios")
            st.download_button(
                label=f"📗 Descargar {nombre_archivo}",
                data=buf.getvalue(),
                file_name=nombre_archivo,
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                key=f"dl_{nombre_archivo}"
            )

        itab_g, itab_p = st.tabs(["👤 Por Gestor", "👔 Por Profesional"])

        with itab_g:
            render_matriz_corporativa(matriz_g, f"Ingresos_Gestor_{mes_actual_p}.xlsx", "GESTOR")

        with itab_p:
            matriz_p = matriz_g.groupby("PROFESIONAL")[cols_dias + ["TOTAL"]].sum().reset_index()
            matriz_p = matriz_p.sort_values(["TOTAL", "PROFESIONAL"], ascending=[False, True]).reset_index(drop=True)
            render_matriz_corporativa(matriz_p, f"Ingresos_Profesional_{mes_actual_p}.xlsx", "PROFESIONAL")

        # Gráfico de barras de ingresos por día
        st.subheader(f"📊 Evolución de Ingresos Diarios ({mes_actual_p})")
        df_bar = pd.DataFrame({
            "Día": cols_dias,
            "Ingresos": [int(matriz_g[c].sum()) for c in cols_dias]
        })
        fig_ing = px.bar(
            df_bar, x="Día", y="Ingresos", text="Ingresos",
            color_discrete_sequence=["#5B21B6"]
        )
        fig_ing.update_traces(textposition="outside", textfont=dict(size=13, color="#0F172A"))
        fig_ing.update_layout(
            plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)",
            xaxis_title="Fecha de Ingreso", yaxis_title="Cantidad de Ventas Ingresadas",
            margin=dict(t=30, b=20, l=10, r=10), height=360
        )
        st.plotly_chart(fig_ing, use_container_width=True)

elif mod == "Comisiones":
    st.markdown("""
    <div style="background: linear-gradient(90deg, #3B1C78 0%, #6D28D9 100%); padding: 18px 24px; border-radius: 12px; color: white; margin-bottom: 18px; box-shadow: 0 4px 12px rgba(59, 28, 120, 0.15);">
        <div style="font-size: 20px; font-weight: 800; letter-spacing: 0.3px;">💰 MODELO Y SIMULADOR DE COMISIONES - GESTORES HOGAR</div>
        <div style="font-size: 13px; opacity: 0.9; margin-top: 4px;">Cálculo en tiempo real de ingresos por Venta Generada (Flujo Inmediato) y Venta Instalada (TBM)</div>
    </div>
    """, unsafe_allow_html=True)

    def clasificar_plan(texto_plan):
        t = str(texto_plan).upper()
        if any(k in t for k in ["TRIPLE", "3P", "TV + TEL", "INTERNET + TV + TEL"]):
            return "TRIPLE"
        elif any(k in t for k in ["DOBLE", "2P", "INTERNET + TV", "INTERNET + TEL", "+ TV", "+ TEL"]):
            return "DOBLE"
        return "SIMPLE"

    def calcular_comisiones(n_sim, n_dob, n_tri):
        tot = n_sim + n_dob + n_tri
        if tot == 0:
            return {"tot": 0, "rango_inst": "Sin ventas", "rango_gen": "Mínimo 5 altas", "inst_total": 0, "tbm1": 0, "tbm2": 0, "gen_total": 0, "gran_total": 0, "tarifas": (0,0,0,0,0,0)}

        if tot <= 9:
            t_inst, r_inst = (170, 210, 260), "De 1 a 9 altas"
        elif tot <= 16:
            t_inst, r_inst = (190, 260, 310), "De 10 a 16 altas"
        else:
            t_inst, r_inst = (210, 310, 360), "De 17 en adelante"

        if tot < 5:
            t_gen, r_gen = (0, 0, 0), "Menos de 5 altas (Bs. 0)"
        elif tot <= 9:
            t_gen, r_gen = (33, 40, 50), "De 5 a 9 altas"
        elif tot <= 16:
            t_gen, r_gen = (37, 50, 59), "De 10 a 16 altas"
        else:
            t_gen, r_gen = (40, 59, 69), "De 17 en adelante"

        inst_total = n_sim * t_inst[0] + n_dob * t_inst[1] + n_tri * t_inst[2]
        gen_total = n_sim * t_gen[0] + n_dob * t_gen[1] + n_tri * t_gen[2]
        return {
            "tot": tot, "rango_inst": r_inst, "rango_gen": r_gen,
            "inst_total": inst_total, "tbm1": inst_total * 0.5, "tbm2": inst_total * 0.5,
            "gen_total": gen_total, "gran_total": inst_total + gen_total,
            "tarifas": (*t_inst, *t_gen)
        }

    col_pl_c = "PAQUETE/PLAN" if "PAQUETE/PLAN" in v_filt.columns else next((c for c in ["PAQUETE", "PLAN", "SERVICIO"] if c in v_filt.columns), None)
    if col_pl_c and not v_filt.empty:
        tipos_v = v_filt[col_pl_c].apply(clasificar_plan)
        real_sim = int((tipos_v == "SIMPLE").sum())
        real_dob = int((tipos_v == "DOBLE").sum())
        real_tri = int((tipos_v == "TRIPLE").sum())
    else:
        real_sim, real_dob, real_tri = 0, 0, 0

    res_real = calcular_comisiones(real_sim, real_dob, real_tri)
    ti_s, ti_d, ti_t, tg_s, tg_d, tg_t = res_real["tarifas"]

    # Barra de progreso motivacional hacia el siguiente tramo
    tot_r = res_real["tot"]
    if tot_r < 5:
        pct_meta, msg_tramo = tot_r / 5, f"🎯 Estás a <b>{5 - tot_r} ventas</b> de activar el bono de <b>Venta Generada (Flujo Inmediato)</b>."
    elif tot_r < 10:
        pct_meta, msg_tramo = tot_r / 10, f"🚀 Estás a <b>{10 - tot_r} ventas</b> de subir a la <b>Escala Media (10 a 16 altas)</b>."
    elif tot_r < 17:
        pct_meta, msg_tramo = tot_r / 17, f"🔥 Estás a <b>{17 - tot_r} ventas</b> de alcanzar la <b>Escala Máxima (17+ altas)</b>."
    else:
        pct_meta, msg_tramo = 1.0, "🏆 <b>¡FELICIDADES! Estás en la Escala Máxima (17+ altas)</b> cobrando las tarifas más altas."

    st.markdown(f'<div style="background:#F5F3FF; border-left:4px solid #7C3AED; padding:10px 14px; border-radius:8px; color:#3B1C78; font-size:13.5px; margin-bottom:8px;">{msg_tramo}</div>', unsafe_allow_html=True)
    st.progress(min(pct_meta, 1.0))

    # 4 Tarjetas Ejecutivas con degradados suaves
    ck1, ck2, ck3, ck4 = st.columns(4)
    ck1.markdown(f"""
    <div style="background: linear-gradient(135deg, #EEF2FF 0%, #FFFFFF 100%); border: 1px solid #C7D2FE; border-left: 5px solid #4F46E5; border-radius: 10px; padding: 14px; box-shadow: 0 2px 6px rgba(0,0,0,0.04);">
        <div style="font-size: 11px; font-weight: 700; color: #4338CA; text-transform: uppercase;">✅ Ventas Conectadas</div>
        <div style="font-size: 26px; font-weight: 800; color: #1E1B4B; margin: 4px 0;">{res_real["tot"]}</div>
        <div style="font-size: 11.5px; color: #475569;">Simple: <b>{real_sim}</b> | Doble: <b>{real_dob}</b> | Triple: <b>{real_tri}</b></div>
    </div>""", unsafe_allow_html=True)

    ck2.markdown(f"""
    <div style="background: linear-gradient(135deg, #FFFBEB 0%, #FFFFFF 100%); border: 1px solid #FDE68A; border-left: 5px solid #D97706; border-radius: 10px; padding: 14px; box-shadow: 0 2px 6px rgba(0,0,0,0.04);">
        <div style="font-size: 11px; font-weight: 700; color: #B45309; text-transform: uppercase;">⚡ Comisión Venta Generada</div>
        <div style="font-size: 26px; font-weight: 800; color: #78350F; margin: 4px 0;">Bs. {res_real["gen_total"]:,.0f}</div>
        <div style="font-size: 11.5px; color: #475569;">Pago 100%: <b>{res_real["rango_gen"]}</b></div>
    </div>""", unsafe_allow_html=True)

    ck3.markdown(f"""
    <div style="background: linear-gradient(135deg, #F5F3FF 0%, #FFFFFF 100%); border: 1px solid #DDD6FE; border-left: 5px solid #7C3AED; border-radius: 10px; padding: 14px; box-shadow: 0 2px 6px rgba(0,0,0,0.04);">
        <div style="font-size: 11px; font-weight: 700; color: #6D28D9; text-transform: uppercase;">📅 Comisión Venta Instalada</div>
        <div style="font-size: 26px; font-weight: 800; color: #3B1C78; margin: 4px 0;">Bs. {res_real["inst_total"]:,.0f}</div>
        <div style="font-size: 11.5px; color: #475569;">1ra TBM: <b>Bs. {res_real["tbm1"]:,.0f}</b> | 2da TBM: <b>Bs. {res_real["tbm2"]:,.0f}</b></div>
    </div>""", unsafe_allow_html=True)

    ck4.markdown(f"""
    <div style="background: linear-gradient(135deg, #ECFDF5 0%, #FFFFFF 100%); border: 1px solid #A7F3D0; border-left: 5px solid #059669; border-radius: 10px; padding: 14px; box-shadow: 0 2px 6px rgba(0,0,0,0.04);">
        <div style="font-size: 11px; font-weight: 700; color: #047857; text-transform: uppercase;">🏆 Ganancia Total Apuntada</div>
        <div style="font-size: 26px; font-weight: 800; color: #064E3B; margin: 4px 0;">Bs. {res_real["gran_total"]:,.0f}</div>
        <div style="font-size: 11.5px; color: #475569;">Escala: <b>{res_real["rango_inst"]}</b></div>
    </div>""", unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)

    # Resumen real desglosado por tipo de plan
    st.markdown("#### 📋 Resumen Real de tus Ventas Conectadas por Tipo de Plan")
    df_resumen_real = pd.DataFrame([
        {
            "TIPO DE PLAN": "Plan Simple", "CANTIDAD VENTAS": real_sim,
            "COM. VENTA GENERADA (c/u)": f"Bs. {tg_s}", "SUBTOTAL GENERADA": f"Bs. {real_sim * tg_s:,.0f}",
            "COM. VENTA INSTALADA (c/u)": f"Bs. {ti_s}",
            "1RA TBM (50%)": f"Bs. {(real_sim * ti_s) / 2:,.0f}", "2DA TBM (50%)": f"Bs. {(real_sim * ti_s) / 2:,.0f}",
            "TOTAL COMISIÓN PLAN": f"Bs. {real_sim * (tg_s + ti_s):,.0f}"
        },
        {
            "TIPO DE PLAN": "Plan Doble", "CANTIDAD VENTAS": real_dob,
            "COM. VENTA GENERADA (c/u)": f"Bs. {tg_d}", "SUBTOTAL GENERADA": f"Bs. {real_dob * tg_d:,.0f}",
            "COM. VENTA INSTALADA (c/u)": f"Bs. {ti_d}",
            "1RA TBM (50%)": f"Bs. {(real_dob * ti_d) / 2:,.0f}", "2DA TBM (50%)": f"Bs. {(real_dob * ti_d) / 2:,.0f}",
            "TOTAL COMISIÓN PLAN": f"Bs. {real_dob * (tg_d + ti_d):,.0f}"
        },
        {
            "TIPO DE PLAN": "Plan Triple / Triple +", "CANTIDAD VENTAS": real_tri,
            "COM. VENTA GENERADA (c/u)": f"Bs. {tg_t}", "SUBTOTAL GENERADA": f"Bs. {real_tri * tg_t:,.0f}",
            "COM. VENTA INSTALADA (c/u)": f"Bs. {ti_t}",
            "1RA TBM (50%)": f"Bs. {(real_tri * ti_t) / 2:,.0f}", "2DA TBM (50%)": f"Bs. {(real_tri * ti_t) / 2:,.0f}",
            "TOTAL COMISIÓN PLAN": f"Bs. {real_tri * (tg_t + ti_t):,.0f}"
        },
        {
            "TIPO DE PLAN": "TOTAL GENERAL", "CANTIDAD VENTAS": res_real["tot"],
            "COM. VENTA GENERADA (c/u)": "-", "SUBTOTAL GENERADA": f"Bs. {res_real['gen_total']:,.0f}",
            "COM. VENTA INSTALADA (c/u)": "-",
            "1RA TBM (50%)": f"Bs. {res_real['tbm1']:,.0f}", "2DA TBM (50%)": f"Bs. {res_real['tbm2']:,.0f}",
            "TOTAL COMISIÓN PLAN": f"Bs. {res_real['gran_total']:,.0f}"
        }
    ])
    render_tabla_corporativa(
        df_resumen_real, "Resumen_Comisiones_Plan.xlsx",
        reglas_pildora={"CANTIDAD VENTAS": lambda v: "pill-blue" if int(v) > 0 else "pill-yellow"},
        cols_negrita=["TIPO DE PLAN", "CANTIDAD VENTAS", "TOTAL COMISIÓN PLAN"]
    )

    st.markdown("<br>", unsafe_allow_html=True)

    # Simulador interactivo con contenedor estilizado
    with st.container(border=True):
        st.markdown("#### 🎯 Simulador de Meta: ¿Cuánto más puedes ganar este mes?")
        st.caption("Agrega ventas adicionales a tus conectadas actuales para proyectar tu salto de escala.")
        sc1, sc2, sc3 = st.columns(3)
        add_sim = sc1.number_input("➕ Sumar Planes Simples:", min_value=0, max_value=50, value=0, step=1)
        add_dob = sc2.number_input("➕ Sumar Planes Dobles:", min_value=0, max_value=50, value=0, step=1)
        add_tri = sc3.number_input("➕ Sumar Planes Triple / Triple +:", min_value=0, max_value=50, value=0, step=1)

        res_proy = calcular_comisiones(real_sim + add_sim, real_dob + add_dob, real_tri + add_tri)
        extra_ganado = res_proy["gran_total"] - res_real["gran_total"]

        sp1, sp2, sp3, sp4 = st.columns(4)
        sp1.metric("Total Ventas Proyectadas", f"{res_proy['tot']} altas", f"+{add_sim + add_dob + add_tri} nuevas")
        sp2.metric("Com. Venta Generada Proyectada", f"Bs. {res_proy['gen_total']:,.0f}", f"+Bs. {res_proy['gen_total'] - res_real['gen_total']:,.0f}")
        sp3.metric("Com. Venta Instalada (50%/50%)", f"Bs. {res_proy['inst_total']:,.0f}", f"+Bs. {res_proy['inst_total'] - res_real['inst_total']:,.0f}")
        sp4.metric("💰 Ganancia Total Proyectada", f"Bs. {res_proy['gran_total']:,.0f}", f"+Bs. {extra_ganado:,.0f} extra")

    if st.session_state.rol in ["ADMIN", "PROFESIONAL"] and not v_filt.empty and col_pl_c:
        with st.expander("📋 Ver Proyección de Comisiones por Gestor (Equipo)", expanded=False):
            filas_com = []
            for edv, grp in v_filt.groupby("EDV_LIMPIO"):
                t_g = grp[col_pl_c].apply(clasificar_plan)
                ns, nd, nt = int((t_g == "SIMPLE").sum()), int((t_g == "DOBLE").sum()), int((t_g == "TRIPLE").sum())
                rc = calcular_comisiones(ns, nd, nt)
                filas_com.append({
                    "GESTOR": edv, "SIMPLE": ns, "DOBLE": nd, "TRIPLE": nt, "TOTAL ALTAS": rc["tot"],
                    "COM. VENTA GENERADA (Bs)": int(rc["gen_total"]),
                    "1RA TBM (Bs)": int(rc["tbm1"]), "2DA TBM (Bs)": int(rc["tbm2"]),
                    "TOTAL GANADO (Bs)": int(rc["gran_total"])
                })
            df_com_eq = pd.DataFrame(filas_com).sort_values("TOTAL GANADO (Bs)", ascending=False).reset_index(drop=True)
            render_tabla_corporativa(df_com_eq, "Proyeccion_Comisiones_Equipo.xlsx", cols_negrita=["GESTOR", "TOTAL ALTAS", "TOTAL GANADO (Bs)"])

    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown("#### 📑 Escalas Oficiales del Modelo de Comisiones")
    t1, t2 = st.columns(2)
    with t1:
        st.markdown("""
        <div style="border-radius:10px; overflow:hidden; border:1px solid #DDD6FE; box-shadow:0 2px 6px rgba(0,0,0,0.04);">
            <div style="background:#5B21B6; color:white; padding:10px 14px; font-weight:700; font-size:13px;">
                1. COMISIÓN POR VENTA INSTALADA (50% 1ra TBM / 50% 2da TBM)
            </div>
            <table style="width:100%; border-collapse:collapse; font-size:13px; text-align:center; background:white;">
                <tr style="background:#F3E8FF; color:#4C1D95; font-weight:700;">
                    <td style="padding:8px; border-bottom:1px solid #E9D5FF;">Rango Altas</td>
                    <td style="padding:8px; border-bottom:1px solid #E9D5FF;">Simple</td>
                    <td style="padding:8px; border-bottom:1px solid #E9D5FF;">Doble</td>
                    <td style="padding:8px; border-bottom:1px solid #E9D5FF;">Triple / +</td>
                </tr>
                <tr>
                    <td style="padding:8px; border-bottom:1px solid #F1F5F9; font-weight:600;">De 1 a 9</td>
                    <td style="padding:8px; border-bottom:1px solid #F1F5F9;">Bs. 170</td>
                    <td style="padding:8px; border-bottom:1px solid #F1F5F9;">Bs. 210</td>
                    <td style="padding:8px; border-bottom:1px solid #F1F5F9;">Bs. 260</td>
                </tr>
                <tr style="background:#FAFAFA;">
                    <td style="padding:8px; border-bottom:1px solid #F1F5F9; font-weight:600;">De 10 a 16</td>
                    <td style="padding:8px; border-bottom:1px solid #F1F5F9;">Bs. 190</td>
                    <td style="padding:8px; border-bottom:1px solid #F1F5F9;">Bs. 260</td>
                    <td style="padding:8px; border-bottom:1px solid #F1F5F9;">Bs. 310</td>
                </tr>
                <tr>
                    <td style="padding:8px; font-weight:600;">De 17 a más</td>
                    <td style="padding:8px; font-weight:700; color:#5B21B6;">Bs. 210</td>
                    <td style="padding:8px; font-weight:700; color:#5B21B6;">Bs. 310</td>
                    <td style="padding:8px; font-weight:700; color:#5B21B6;">Bs. 360</td>
                </tr>
            </table>
        </div>
        """, unsafe_allow_html=True)

    with t2:
        st.markdown("""
        <div style="border-radius:10px; overflow:hidden; border:1px solid #FED7AA; box-shadow:0 2px 6px rgba(0,0,0,0.04);">
            <div style="background:#EA580C; color:white; padding:10px 14px; font-weight:700; font-size:13px;">
                2. COMISIÓN POR VENTA GENERADA (100% Flujo Inmediato)
            </div>
            <table style="width:100%; border-collapse:collapse; font-size:13px; text-align:center; background:white;">
                <tr style="background:#FFEDD5; color:#9A3412; font-weight:700;">
                    <td style="padding:8px; border-bottom:1px solid #FED7AA;">Rango Altas</td>
                    <td style="padding:8px; border-bottom:1px solid #FED7AA;">Simple</td>
                    <td style="padding:8px; border-bottom:1px solid #FED7AA;">Doble</td>
                    <td style="padding:8px; border-bottom:1px solid #FED7AA;">Triple / +</td>
                </tr>
                <tr>
                    <td style="padding:8px; border-bottom:1px solid #F1F5F9; font-weight:600;">De 5 a 9</td>
                    <td style="padding:8px; border-bottom:1px solid #F1F5F9;">Bs. 33</td>
                    <td style="padding:8px; border-bottom:1px solid #F1F5F9;">Bs. 40</td>
                    <td style="padding:8px; border-bottom:1px solid #F1F5F9;">Bs. 50</td>
                </tr>
                <tr style="background:#FAFAFA;">
                    <td style="padding:8px; border-bottom:1px solid #F1F5F9; font-weight:600;">De 10 a 16</td>
                    <td style="padding:8px; border-bottom:1px solid #F1F5F9;">Bs. 37</td>
                    <td style="padding:8px; border-bottom:1px solid #F1F5F9;">Bs. 50</td>
                    <td style="padding:8px; border-bottom:1px solid #F1F5F9;">Bs. 59</td>
                </tr>
                <tr>
                    <td style="padding:8px; font-weight:600;">De 17 a más</td>
                    <td style="padding:8px; font-weight:700; color:#EA580C;">Bs. 40</td>
                    <td style="padding:8px; font-weight:700; color:#EA580C;">Bs. 59</td>
                    <td style="padding:8px; font-weight:700; color:#EA580C;">Bs. 69</td>
                </tr>
            </table>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown("""
    <div style="background:#FFFBEB; border:1px solid #FDE68A; border-left:5px solid #D97706; border-radius:10px; padding:14px 18px; color:#78350F; font-size:13px;">
        <div style="font-weight:800; margin-bottom:6px; font-size:14px;">⚠️ DETALLE DE CALIDAD Y RETENCIÓN (CLAWBACK - CIERRE 7° MES)</div>
        <div>• <b>3 facturas pagadas en 7 meses:</b> Libre de Clawback (0% descuento).</div>
        <div>• <b>2 facturas pagadas en 7 meses:</b> 50% de Clawback aplicable sobre el bono.</div>
        <div>• <b>1 factura pagada o Baja / Downgrade en 7 meses:</b> 100% de Clawback de la comisión.</div>
    </div>
    """, unsafe_allow_html=True)
