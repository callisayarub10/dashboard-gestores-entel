import os
import re
import pandas as pd

CARPETA_DATOS = "Datos"

def limpiar_texto(serie):
    return serie.astype(str).str.strip().str.upper().str.replace(r'\s+', ' ', regex=True)

def normalizar_cuenta(serie):
    return (
        serie.astype(str)
        .str.strip()
        .str.replace(r'\.0$', '', regex=True)
        .apply(lambda x: re.sub(r'\D', '', x).lstrip('0'))
    )

def cargar_esquema_estrella():
    os.makedirs(CARPETA_DATOS, exist_ok=True)
    archivos = [f for f in os.listdir(CARPETA_DATOS) if f.endswith(('.xlsx', '.xls'))]
    
    df_maestro = None
    lista_ventas = []
    lista_pendientes = []
    df_mora = None

    for archivo in archivos:
        if "HISTORICO" in archivo.upper() and "NOVIEMBRE" not in archivo.upper():
            continue
        ruta = os.path.join(CARPETA_DATOS, archivo)
        excel_obj = pd.ExcelFile(ruta)
        for hoja in excel_obj.sheet_names:
            df_temp = pd.read_excel(excel_obj, sheet_name=hoja)
            if df_temp.empty:
                continue
            cols = [str(c).strip().upper() for c in df_temp.columns]

            if "EDV" in cols and "PROFESIONAL" in cols and df_maestro is None:
                df_maestro = df_temp
            elif any("FACT_0" in c or "CTA_CUENTA" in c for c in cols) and df_mora is None:
                df_mora = df_temp
            elif any("FECHA INSTALACI" in c or "FECHA_INSTALACI" in c for c in cols):
                df_temp.columns = cols
                df_temp = df_temp.loc[:, ~df_temp.columns.duplicated()].copy()
                lista_ventas.append(df_temp)
            elif any(k in cols for k in ["SOLICITUD", "ESTADO_SOLICITUD", "ULTIMA_TAREA"]):
                df_temp.columns = cols
                lista_pendientes.append(df_temp)
    df_pendientes = pd.concat(lista_pendientes, ignore_index=True) if lista_pendientes else None
    
    df_ventas = pd.concat(lista_ventas, ignore_index=True, sort=False) if lista_ventas else None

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

    # 1. Ventas Conectadas: Cuenta en Columna AA (índice 26)
    fact_ventas = pd.DataFrame(columns=["EDV_LIMPIO"])
    cuentas_conectadas = set()
    huerfanos = []
    if df_ventas is not None:
        ventas = df_ventas.copy()
        ventas.columns = [str(c).strip().upper() for c in ventas.columns]
        if "SERVICIO" in ventas.columns:
            ventas = ventas[ventas["SERVICIO"].astype(str).str.upper().str.contains("HOGAR", na=False)]
        
        col_cta_v = next((c for c in ventas.columns if "CUENTA" in c), None)
        if col_cta_v:
            serie_cta = ventas[col_cta_v].iloc[:, 0] if isinstance(ventas[col_cta_v], pd.DataFrame) else ventas[col_cta_v]
            ventas["CUENTA_STR"] = normalizar_cuenta(serie_cta.fillna("").astype(str).str.replace(r"\.0$", "", regex=True))
        elif len(ventas.columns) > 26:
            ventas["CUENTA_STR"] = normalizar_cuenta(ventas.iloc[:, 26])
        else:
            ventas["CUENTA_STR"] = ""

        ventas = ventas[ventas["CUENTA_STR"] != ""].drop_duplicates(subset=["CUENTA_STR"])
        cuentas_conectadas = set(ventas["CUENTA_STR"]) - {""}

        col_vend_v = next((c for c in ventas.columns if any(k in c for k in ["EJECUTIVO", "VENDEDOR", "GESTOR", "EDV"])), ventas.columns[0])
        ventas["EDV_LIMPIO"] = limpiar_texto(ventas[col_vend_v])

        col_vend_v = next((c for c in ventas.columns if any(k in c for k in ["EJECUTIVO", "VENDEDOR", "GESTOR", "EDV", "NOMBRE USUARIO", "USUARIO"])), ventas.columns[0])
        ventas["EDV_LIMPIO"] = limpiar_texto(ventas[col_vend_v])

        huerfanos = ventas[~ventas["EDV_LIMPIO"].isin(gestores_validos)][col_vend_v].unique().tolist()
        fact_ventas = ventas[ventas["EDV_LIMPIO"].isin(gestores_validos)].copy()

    # 2. Pendientes: Unifica hojas, elimina duplicados por solicitud y excluye Columna R ya instalada en Columna AA
    fact_pendientes = pd.DataFrame(columns=["EDV_LIMPIO"])
    if df_pendientes is not None:
        pend = df_pendientes.copy()
        pend.columns = [str(c).strip().upper() for c in pend.columns]

        if "SOLICITUD" in pend.columns:
            pend = pend.drop_duplicates(subset=["SOLICITUD"]).copy()

        col_vend_p = next((c for c in pend.columns if any(k in c for k in ["EJECUTIVO", "VENDEDOR", "GESTOR", "EDV"])), None)
        if col_vend_p:
            pend["EDV_LIMPIO"] = limpiar_texto(pend[col_vend_p])
            pend = pend[pend["EDV_LIMPIO"].isin(gestores_validos)].copy()
            
            if len(pend.columns) > 17:
                pend["CUENTA_STR"] = normalizar_cuenta(pend.iloc[:, 17])
            else:
                col_cta_p = next((c for c in pend.columns if "CUENTA" in c), None)
                pend["CUENTA_STR"] = normalizar_cuenta(pend[col_cta_p]) if col_cta_p else ""

            # Excluir únicamente las cuentas de Columna R que ya figuran instaladas en Columna AA
        pend = pend[(pend["CUENTA_STR"] == "") | (~pend["CUENTA_STR"].isin(cuentas_conectadas))].copy()
        col_tarea = next((c for c in pend.columns if "TAREA" in c.upper()), None)
        if col_tarea:
            pend = pend[~limpiar_texto(pend[col_tarea]).str.replace("Ó", "O").str.contains("EDITAR REPORTE INSTALACION", na=False)].copy()
        fact_pendientes = pend


    # 3. Cartera y Mora
    fact_mora = pd.DataFrame(columns=["EDV_LIMPIO"])
    if df_mora is not None:
        mora = df_mora.copy()
        mora.columns = [str(c).strip().upper() for c in mora.columns]
        col_vend_m = next((c for c in mora.columns if any(k in c for k in ["VENDEDOR", "EJECUTIVO", "GESTOR", "EDV"])), None)
        if col_vend_m:
            mora["EDV_LIMPIO"] = limpiar_texto(mora[col_vend_m])
            fact_mora = mora[mora["EDV_LIMPIO"].isin(gestores_validos)].copy()
        if fact_mora.empty and "CTA_CUENTA_DES" in mora.columns and "CUENTA_STR" in fact_ventas.columns:
            mapa_cuenta_edv = dict(zip(fact_ventas["CUENTA_STR"], fact_ventas["EDV_LIMPIO"]))
            mora["EDV_LIMPIO"] = normalizar_cuenta(mora["CTA_CUENTA_DES"]).map(mapa_cuenta_edv)
            fact_mora = mora.dropna(subset=["EDV_LIMPIO"]).copy()

    return dim_gestores, fact_ventas, fact_pendientes, fact_mora, huerfanos
