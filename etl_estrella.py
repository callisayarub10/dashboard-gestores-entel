import os
import pandas as pd

CARPETA_DATOS = "Datos"

def limpiar_texto(serie):
    return serie.astype(str).str.strip().str.upper().str.replace(r'\s+', ' ', regex=True)

def cargar_esquema_estrella():
    os.makedirs(CARPETA_DATOS, exist_ok=True)
    archivos = [f for f in os.listdir(CARPETA_DATOS) if f.endswith(('.xlsx', '.xls'))]
    
    df_maestro = None
    df_ventas = None
    df_pendientes = None
    df_mora = None

    for archivo in archivos:
        ruta = os.path.join(CARPETA_DATOS, archivo)
        excel_obj = pd.ExcelFile(ruta)
        for hoja in excel_obj.sheet_names:
            df_temp = pd.read_excel(excel_obj, sheet_name=hoja)
            cols = [str(c).strip().upper() for c in df_temp.columns]

            if "EDV" in cols and "PROFESIONAL" in cols and df_maestro is None:
                df_maestro = df_temp
            elif ("FECHA INSTALACIÓN" in cols or "EJECUTIVO VENTA" in cols) and df_ventas is None:
                df_ventas = df_temp
            elif "ESTADO_SOLICITUD" in cols and df_pendientes is None:
                df_pendientes = df_temp
            elif any("CTA_CUENTA" in c or "FACT_0" in c for c in cols) and df_mora is None:
                df_mora = df_temp

    if df_maestro is None:
        dim_vacia = pd.DataFrame(columns=["PROFESIONAL", "EDV", "OBJETIVO", "EDV_LIMPIO"])
        return dim_vacia, pd.DataFrame(), pd.DataFrame(), pd.DataFrame(), []

    dim_gestores = df_maestro.copy()
    dim_gestores.columns = [str(c).strip().upper() for c in dim_gestores.columns]
    dim_gestores["EDV_LIMPIO"] = limpiar_texto(dim_gestores["EDV"])
    dim_gestores["PROFESIONAL"] = limpiar_texto(dim_gestores["PROFESIONAL"])
    dim_gestores["OBJETIVO"] = pd.to_numeric(dim_gestores["OBJETIVO"], errors="coerce").fillna(0)
    dim_gestores = dim_gestores.drop_duplicates(subset=["EDV_LIMPIO"])
    gestores_validos = set(dim_gestores["EDV_LIMPIO"])

    fact_ventas = pd.DataFrame(columns=["EDV_LIMPIO"])
    huerfanos = []
    if df_ventas is not None:
        ventas = df_ventas.copy()
        ventas.columns = [str(c).strip().upper() for c in ventas.columns]
        if "SERVICIO" in ventas.columns:
            ventas = ventas[ventas["SERVICIO"].astype(str).str.upper().str.contains("HOGAR", na=False)]
        if "CUENTA" in ventas.columns:
            ventas["CUENTA_STR"] = ventas["CUENTA"].astype(str).str.strip().str.replace(r'\.0$', '', regex=True)
            ventas = ventas.drop_duplicates(subset=["CUENTA_STR"])
        else:
            ventas["CUENTA_STR"] = ""

        col_vend_v = next((c for c in ventas.columns if "EJECUTIVO" in c or "VENDEDOR" in c), ventas.columns[0])
        ventas["EDV_LIMPIO"] = limpiar_texto(ventas[col_vend_v])
        huerfanos = ventas[~ventas["EDV_LIMPIO"].isin(gestores_validos)][col_vend_v].unique().tolist()
        fact_ventas = ventas[ventas["EDV_LIMPIO"].isin(gestores_validos)].copy()

    cuentas_conectadas = set(fact_ventas["CUENTA_STR"]) - {"", "NAN", "NONE"} if "CUENTA_STR" in fact_ventas.columns else set()

    fact_pendientes = pd.DataFrame(columns=["EDV_LIMPIO"])
    if df_pendientes is not None:
        pend = df_pendientes.copy()
        pend.columns = [str(c).strip().upper() for c in pend.columns]
        col_vend_p = next((c for c in pend.columns if "EJECUTIVO" in c or "VENDEDOR" in c), None)
        if col_vend_p:
            pend["EDV_LIMPIO"] = limpiar_texto(pend[col_vend_p])
            pend = pend[pend["EDV_LIMPIO"].isin(gestores_validos)].copy()
            col_cta_p = next((c for c in pend.columns if "CUENTA" in c), None)
            if col_cta_p:
                pend["CUENTA_STR"] = pend[col_cta_p].astype(str).str.strip().str.replace(r'\.0$', '', regex=True)
                pend = pend[~pend["CUENTA_STR"].isin(cuentas_conectadas)].copy()
            fact_pendientes = pend

    fact_mora = pd.DataFrame(columns=["EDV_LIMPIO"])
    if df_mora is not None:
        mora = df_mora.copy()
        mora.columns = [str(c).strip().upper() for c in mora.columns]
        col_vend_m = next((c for c in mora.columns if "VENDEDOR" in c or "EJECUTIVO" in c or "GESTOR" in c), None)
        if col_vend_m:
            mora["EDV_LIMPIO"] = limpiar_texto(mora[col_vend_m])
            fact_mora = mora[mora["EDV_LIMPIO"].isin(gestores_validos)].copy()
        if fact_mora.empty and "CTA_CUENTA_DES" in mora.columns and "CUENTA_STR" in fact_ventas.columns:
            mapa_cuenta_edv = dict(zip(fact_ventas["CUENTA_STR"], fact_ventas["EDV_LIMPIO"]))
            mora["EDV_LIMPIO"] = mora["CTA_CUENTA_DES"].astype(str).str.strip().str.replace(r'\.0$', '', regex=True).map(mapa_cuenta_edv)
            fact_mora = mora.dropna(subset=["EDV_LIMPIO"]).copy()

    return dim_gestores, fact_ventas, fact_pendientes, fact_mora, huerfanos

