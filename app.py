import re
import random
import requests
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go

# ----------------------------------------------------
# 1. PAGE CONFIGURATION & RICH AESTHETICS
# ----------------------------------------------------
st.set_page_config(
    page_title="Dashboard ClickUp - Control de Flujo",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Reference date representing 'Today' for sprint calculations
TODAY = datetime(2026, 6, 15)

# Custom CSS for glassmorphic cards and modern typography
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@300;400;500;600;700;800&display=swap');
    
    html, body, [class*="css"], .stApp {
        font-family: 'Plus Jakarta Sans', sans-serif;
    }
    
    /* Metrics panel decoration */
    div[data-testid="stMetric"] {
        background: rgba(30, 41, 59, 0.45);
        backdrop-filter: blur(10px);
        border: 1px solid rgba(255, 255, 255, 0.08);
        border-radius: 16px;
        padding: 22px 25px;
        box-shadow: 0 8px 32px 0 rgba(0, 0, 0, 0.3);
        transition: transform 0.2s ease-in-out;
    }
    div[data-testid="stMetric"]:hover {
        transform: translateY(-4px);
        border: 1px solid rgba(139, 92, 246, 0.3);
    }
    
    /* Header card gradient */
    .header-container {
        background: linear-gradient(135deg, #1e1b4b 0%, #311042 50%, #0f172a 100%);
        border: 1px solid rgba(139, 92, 246, 0.2);
        border-radius: 20px;
        padding: 30px;
        margin-bottom: 25px;
        box-shadow: 0 10px 30px rgba(0,0,0,0.5);
    }
    
    .header-title {
        color: #f8fafc;
        font-size: 2.5rem;
        font-weight: 800;
        margin: 0;
        background: linear-gradient(90deg, #c084fc, #6366f1, #38bdf8);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
    }
    
    .header-subtitle {
        color: #94a3b8;
        font-size: 1.1rem;
        margin-top: 10px;
        font-weight: 400;
    }
    
    /* Custom tab headers */
    .stTabs [data-baseweb="tab-list"] {
        gap: 15px;
        border-bottom: 1px solid rgba(255,255,255,0.1);
    }
    .stTabs [data-baseweb="tab"] {
        height: 50px;
        padding: 10px 20px;
        border-radius: 8px 8px 0 0;
        background-color: transparent;
        border: none;
        color: #94a3b8;
        font-size: 1rem;
        font-weight: 600;
        transition: all 0.3s;
    }
    .stTabs [data-baseweb="tab"]:hover {
        color: #c084fc;
        background-color: rgba(255,255,255,0.02);
    }
    .stTabs [aria-selected="true"] {
        color: #8b5cf6 !important;
        border-bottom: 2px solid #8b5cf6 !important;
    }
    
    /* Status indicators */
    .status-badge {
        display: inline-block;
        padding: 4px 10px;
        border-radius: 20px;
        font-size: 0.8rem;
        font-weight: 600;
        text-align: center;
    }
    .badge-ontrack { background-color: rgba(16, 185, 129, 0.15); color: #34d399; border: 1px solid rgba(16, 185, 129, 0.3); }
    .badge-atrisk { background-color: rgba(245, 158, 11, 0.15); color: #fbbf24; border: 1px solid rgba(245, 158, 11, 0.3); }
    .badge-critical { background-color: rgba(239, 68, 68, 0.15); color: #f87171; border: 1px solid rgba(239, 68, 68, 0.3); }
</style>
""", unsafe_allow_html=True)

# Helper function to style Plotly layouts globally
def customize_plotly(fig):
    fig.update_layout(
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        font_color='#e2e8f0',
        title_font_color='#f8fafc',
        legend_title_font_color='#f8fafc',
        margin=dict(t=50, b=40, l=40, r=30),
        xaxis=dict(
            gridcolor='rgba(255,255,255,0.07)',
            zeroline=False,
            title_font=dict(size=12, color='#94a3b8')
        ),
        yaxis=dict(
            gridcolor='rgba(255,255,255,0.07)',
            zeroline=False,
            title_font=dict(size=12, color='#94a3b8')
        ),
        hoverlabel=dict(
            bgcolor='#1e293b',
            font_size=13,
            font_family='Plus Jakarta Sans'
        )
    )
    return fig

# ----------------------------------------------------
# 2. CLICKUP DESCRIPTION PARSER
# ----------------------------------------------------
def parse_description(description):
    """
    Parses key-value metric tags from a ClickUp task description.
    """
    if not description or not isinstance(description, str):
        return {}
    
    parsed = {}
    
    # Extract numerical fields
    pts_match = re.search(r'Puntos_Carga:\s*([\d.]+)', description, re.IGNORECASE)
    parsed['Puntos_Carga'] = float(pts_match.group(1)) if pts_match else 0
    
    ranking_match = re.search(r'Ranking:\s*([12])', description, re.IGNORECASE)
    parsed['Ranking'] = int(ranking_match.group(1)) if ranking_match else 0
    
    # Extract URLs
    url_match = re.search(r'Entregable_Final:\s*(https?://[^\s\n\r]+)', description, re.IGNORECASE)
    parsed['Entregable_Final'] = url_match.group(1).strip() if url_match else None
    
    # Extract general strings
    sol_match = re.search(r'Solicitante:\s*([^\n\r]+)', description, re.IGNORECASE)
    parsed['Solicitante'] = sol_match.group(1).strip() if sol_match else None
    
    # Matches 'País' or 'Pais'
    pais_match = re.search(r'Pa\u00eds:\s*([^\n\r]+)', description, re.IGNORECASE) or re.search(r'Pais:\s*([^\n\r]+)', description, re.IGNORECASE)
    parsed['País'] = pais_match.group(1).strip() if pais_match else None
    
    # Matches 'Categoría' or 'Categoria'
    cat_match = re.search(r'Categor\u00eda:\s*([^\n\r]+)', description, re.IGNORECASE) or re.search(r'Categoria:\s*([^\n\r]+)', description, re.IGNORECASE)
    parsed['Categoría'] = cat_match.group(1).strip() if cat_match else None
    
    # Matches dates
    fecha_sol_match = re.search(r'Fecha_Entrega_Solicitada:\s*([\d\-]+)', description, re.IGNORECASE)
    parsed['Fecha_Entrega_Solicitada'] = fecha_sol_match.group(1).strip() if fecha_sol_match else None
    
    # Diseño state
    estado_match = re.search(r'Estado_Entrega:\s*([^\n\r]+)', description, re.IGNORECASE)
    parsed['Estado_Entrega'] = estado_match.group(1).strip() if estado_match else None
    
    # Matches 'Célula_País' or 'Celula_Pais'
    celula_match = re.search(r'C\u00e9lula_Pa\u00eds:\s*([^\n\r]+)', description, re.IGNORECASE) or re.search(r'Celula_Pais:\s*([^\n\r]+)', description, re.IGNORECASE)
    parsed['Célula_País'] = celula_match.group(1).strip() if celula_match else None
    
    # Matches 'Fecha_Entrega_Límite' or 'Fecha_Entrega_Limite'
    fecha_lim_match = re.search(r'Fecha_Entrega_L\u00edmite:\s*([\d\-]+)', description, re.IGNORECASE) or re.search(r'Fecha_Entrega_Limite:\s*([\d\-]+)', description, re.IGNORECASE)
    parsed['Fecha_Entrega_Límite'] = fecha_lim_match.group(1).strip() if fecha_lim_match else None
    
    return parsed

# ----------------------------------------------------
# 3. MOCK DATA GENERATION
# ----------------------------------------------------
@st.cache_data
def generate_mock_data():
    """
    Generates consistent mock tasks across three teams.
    """
    tasks = []
    
    # --- 1. EQUIPO AUDIOVISUAL ---
    av_assignees = ["Ana Martínez", "Carlos Pérez", "Laura Gómez"]
    av_categories = ["Video Promo", "Animación 3D", "Locución", "Social Media Clip", "Edición Premium"]
    av_countries = ["México", "Colombia", "Chile", "Perú", "Argentina"]
    av_solicitantes = ["MKT Director", "Branding Lead", "Product Owner", "HR Manager", "CEO Office"]
    
    for i in range(1, 13):
        assignee = random.choice(av_assignees)
        cat = random.choice(av_categories)
        country = random.choice(av_countries)
        sol = random.choice(av_solicitantes)
        pts = random.choice([2, 3, 5, 8, 13])
        
        # Distribute delivery dates (overdue, due today, future)
        days_offset = random.choice([-5, -2, 0, 1, 3, 5, 8, 12])
        delivery_date = TODAY + timedelta(days=days_offset)
        delivery_str = delivery_date.strftime("%Y-%m-%d")
        
        status = random.choice(["Open", "Doing", "Review", "Closed"])
        created_days_ago = random.randint(5, 12)
        created_at = TODAY - timedelta(days=created_days_ago)
        
        desc = (
            f"Proyecto audiovisual solicitado por el área de Growth.\n"
            f"Requerimientos adicionales: Mantener línea gráfica del sprint.\n\n"
            f"Puntos_Carga: {pts}\n"
            f"Entregable_Final: https://clickup-assets.s3.amazonaws.com/av/{1000+i}.mp4\n"
            f"Solicitante: {sol}\n"
            f"País: {country}\n"
            f"Categoría: {cat}\n"
            f"Fecha_Entrega_Solicitada: {delivery_str}"
        )
        
        tasks.append({
            "task_id": f"AV-{100+i}",
            "task_name": f"Producir {cat} ({country})",
            "assignee": assignee,
            "status": status,
            "team": "Audiovisual",
            "created_at": created_at,
            "doing_at": created_at + timedelta(days=2) if status in ["Doing", "Review", "Closed"] else None,
            "closed_at": created_at + timedelta(days=random.randint(4, 7)) if status == "Closed" else None,
            "description": desc
        })
        
    # --- 2. EQUIPO FRONT / DESARROLLO ---
    dev_assignees = ["Diego Torres", "Sofía Ruiz", "Esteban Quito"]
    dev_features = [
        "Componente Login 2FA", "Formulario Registro Multi-step", "Integración Pasarela de Pago",
        "Refactor Grid Productos", "Dashboard de Analíticas", "Modo Oscuro Web", "Optimizaciones SEO Core Web Vitals"
    ]
    
    for i in range(1, 11):
        assignee = random.choice(dev_assignees)
        ranking = random.choice([1, 2]) # 1: Simple, 2: Complejo
        status = random.choice(["Open", "Doing", "Review", "Closed"])
        
        created_days_ago = random.randint(6, 16)
        created_at = TODAY - timedelta(days=created_days_ago)
        
        # Simulating resolution times (Simple: 1-3 days, Complex: 4-9 days)
        if status == "Closed":
            res_days = random.randint(1, 3) if ranking == 1 else random.randint(4, 9)
            closed_at = created_at + timedelta(days=res_days, hours=random.randint(0, 12))
        else:
            closed_at = None
            
        desc = (
            f"Implementación técnica de interfaz de usuario en React/TypeScript.\n"
            f"Instrucciones: Integrar con endpoints de la API de desarrollo.\n\n"
            f"Ranking: {ranking}\n"
            f"Entregable_Final: https://github.com/company/frontend/pull/{450+i}"
        )
        
        tasks.append({
            "task_id": f"DEV-{200+i}",
            "task_name": f"Front: {random.choice(dev_features)}",
            "assignee": assignee,
            "status": status,
            "team": "Front / Desarrollo",
            "created_at": created_at,
            "doing_at": created_at + timedelta(days=1) if status in ["Doing", "Review", "Closed"] else None,
            "closed_at": closed_at,
            "description": desc
        })
        
    # --- 3. EQUIPO DISEÑO / BRAND ---
    design_assignees = ["Gabriela Mistral", "María Izquierdo", "Elena Garro"]
    design_deliverables = [
        "Branding Re-launch", "Key Visual Campaña Verano", "Ilustración Web Landing",
        "Diseño Social Media Kit", "Infografía Técnica Cloud", "Web Banner Promocional"
    ]
    design_delivery_states = ["A tiempo", "Atrasado por diseño", "Atrasado por contenido", "Cancelado"]
    design_cells = ["Célula MX", "Célula CO", "Célula CL", "Célula PE"]
    
    for i in range(1, 14):
        assignee = random.choice(design_assignees)
        pts_hours = random.choice([2, 4, 8, 16, 24, 32]) # hours
        status_delivery = random.choice(design_delivery_states)
        cell = random.choice(design_cells)
        
        days_offset = random.choice([-6, -3, 0, 2, 4, 7, 10])
        limit_date = TODAY + timedelta(days=days_offset)
        limit_str = limit_date.strftime("%Y-%m-%d")
        
        status = random.choice(["Open", "Doing", "Review", "Closed"])
        created_days_ago = random.randint(7, 15)
        created_at = TODAY - timedelta(days=created_days_ago)
        
        doing_at = created_at + timedelta(days=random.randint(1, 3))
        
        # Doing to Closed duration (Simulating 4 hrs to 4 days)
        if status == "Closed":
            doing_to_closed_hours = random.randint(4, 96)
            closed_at = doing_at + timedelta(hours=doing_to_closed_hours)
        else:
            closed_at = None
            doing_at = doing_at if status in ["Doing", "Review"] else None
            
        desc = (
            f"Desarrollo gráfico y conceptual para activos digitales de marca.\n"
            f"Notas: Seguir directrices de Brand Book v2.\n\n"
            f"Puntos_Carga: {pts_hours}\n"
            f"Estado_Entrega: {status_delivery}\n"
            f"Entregable_Final: https://figma.com/file/brand_{i}_design_assets\n"
            f"Célula_País: {cell}\n"
            f"Fecha_Entrega_Límite: {limit_str}"
        )
        
        tasks.append({
            "task_id": f"DSN-{300+i}",
            "task_name": f"Diseño: {random.choice(design_deliverables)}",
            "assignee": assignee,
            "status": status,
            "team": "Diseño / Brand",
            "created_at": created_at,
            "doing_at": doing_at,
            "closed_at": closed_at,
            "description": desc
        })
        
    return pd.DataFrame(tasks)

# ----------------------------------------------------
# 3.5. CLICKUP API INTEGRATION
# ----------------------------------------------------
def fetch_clickup_data():
    """
    Fetches tasks from ClickUp API. Falls back to mock data if credentials are not set.
    """
    if "CLICKUP_TOKEN" not in st.secrets or "LIST_ID" not in st.secrets:
        st.warning(
            "⚠️ **Configuración de ClickUp Incompleta**: No se detectaron las credenciales en los secrets de Streamlit. "
            "Cargando datos simulados (Mock Data) de respaldo."
        )
        return generate_mock_data()
        
    token = st.secrets["CLICKUP_TOKEN"]
    list_id = st.secrets["LIST_ID"]
    
    url = f"https://api.clickup.com/api/v2/list/{list_id}/task?include_closed=true"
    headers = {
        "Authorization": token,
        "Content-Type": "application/json"
    }
    
    try:
        response = requests.get(url, headers=headers, timeout=10)
        if response.status_code != 200:
            st.error(f"❌ Error al consultar ClickUp API ({response.status_code}): {response.text}")
            st.info("Cargando datos simulados de respaldo...")
            return generate_mock_data()
            
        data = response.json()
        tasks = []
        
        for item in data.get("tasks", []):
            assignees = item.get("assignees", [])
            assignee_name = assignees[0].get("username") if assignees else "Sin Asignar"
            
            created_ms = item.get("date_created")
            closed_ms = item.get("date_closed")
            start_ms = item.get("start_date")
            
            created_at = datetime.fromtimestamp(float(created_ms) / 1000.0) if created_ms else None
            closed_at = datetime.fromtimestamp(float(closed_ms) / 1000.0) if closed_ms else None
            doing_at = datetime.fromtimestamp(float(start_ms) / 1000.0) if start_ms else created_at
            
            # Determine team from tags
            tags = [t.get("name", "").lower() for t in item.get("tags", [])]
            
            if any(tag in ["audiovisual", "av"] for tag in tags):
                team = "Audiovisual"
            elif any(tag in ["front", "desarrollo", "dev"] for tag in tags):
                team = "Front / Desarrollo"
            else:
                team = "Diseño / Brand"
                
            tasks.append({
                "task_id": item.get("id"),
                "task_name": item.get("name"),
                "assignee": assignee_name,
                "status": item.get("status", {}).get("status", "Open").title(),
                "team": team,
                "created_at": created_at,
                "doing_at": doing_at,
                "closed_at": closed_at,
                "description": item.get("description", "")
            })
            
        if not tasks:
            st.info("La lista seleccionada de ClickUp no contiene tareas. Cargando datos simulados de respaldo...")
            return generate_mock_data()
            
        return pd.DataFrame(tasks)
        
    except Exception as e:
        st.error(f"❌ Ocurrió un problema de conexión: {str(e)}")
        st.info("Cargando datos simulados de respaldo...")
        return generate_mock_data()

# ----------------------------------------------------
# 4. DATA PROCESSING
# ----------------------------------------------------
# Populate session state with data
if 'raw_df' not in st.session_state:
    st.session_state.raw_df = fetch_clickup_data()

# Process descriptions to add parsed columns
@st.cache_data
def process_parsed_data(df):
    parsed_list = []
    for _, row in df.iterrows():
        parsed_list.append(parse_description(row['description']))
    
    parsed_df = pd.DataFrame(parsed_list)
    combined_df = pd.concat([df.reset_index(drop=True), parsed_df.reset_index(drop=True)], axis=1)
    
    # Convert dates to datetime objects
    combined_df['Fecha_Entrega_Solicitada_dt'] = pd.to_datetime(combined_df['Fecha_Entrega_Solicitada'], errors='coerce')
    combined_df['Fecha_Entrega_Límite_dt'] = pd.to_datetime(combined_df['Fecha_Entrega_Límite'], errors='coerce')
    
    return combined_df

df_parsed = process_parsed_data(st.session_state.raw_df)

# ----------------------------------------------------
# 5. HEADER SECTION
# ----------------------------------------------------
st.markdown(f"""
<div class="header-container">
    <h1 class="header-title">📊 Control Dashboard - Flujo ClickUp</h1>
    <div class="header-subtitle">
        Visualización automatizada de métricas de Sprint procesadas desde las descripciones de ClickUp.<br/>
        <b>Fecha de Reporte (Sprint Reference):</b> {TODAY.strftime('%d/%m/%Y')} | <b>Total de Tareas:</b> {len(df_parsed)}
    </div>
</div>
""", unsafe_allow_html=True)

# ----------------------------------------------------
# 6. SIDEBAR FILTERS & CONTROLS
# ----------------------------------------------------
with st.sidebar:
    st.image("https://img.icons8.com/color/144/clickup.png", width=70)
    st.markdown("### Filtros Globales")
    
    selected_status = st.multiselect(
        "Filtrar por Estado de ClickUp",
        options=["Open", "Doing", "Review", "Closed"],
        default=["Open", "Doing", "Review", "Closed"]
    )
    
    # Reload button
    st.markdown("---")
    st.markdown("### Controles de ClickUp")
    if st.button("🔄 Sincronizar Datos de ClickUp", use_container_width=True):
        st.cache_data.clear()
        st.session_state.raw_df = fetch_clickup_data()
        st.rerun()
        
    st.caption("Nota: La sincronización descarga las tareas actuales desde ClickUp e interpreta las métricas en tiempo real.")

# Filter dataset globally by Selected Statuses
df_filtered = df_parsed[df_parsed['status'].isin(selected_status)]

# ----------------------------------------------------
# 7. TAB LAYOUT
# ----------------------------------------------------
tab_general, tab_av, tab_dev, tab_design = st.tabs([
    "📈 VISTA GENERAL", 
    "🎬 EQUIPO AUDIOVISUAL", 
    "💻 EQUIPO FRONT / DESARROLLO", 
    "🎨 EQUIPO DISEÑO / BRAND"
])

# ====================================================
# TAB: VISTA GENERAL
# ====================================================
with tab_general:
    st.markdown("### 📋 Resumen Corporativo del Sprint")
    
    # Top metrics
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric(
            label="Total Tareas Activas", 
            value=len(df_filtered[df_filtered['status'] != 'Closed']),
            delta=f"{len(df_filtered[df_filtered['status'] == 'Doing'])} en progreso"
        )
    with col2:
        st.metric(
            label="Tareas Cerradas", 
            value=len(df_filtered[df_filtered['status'] == 'Closed']),
            delta="Completadas",
            delta_color="normal"
        )
    with col3:
        av_tasks = df_filtered[df_filtered['team'] == 'Audiovisual']
        total_pts_av = av_tasks['Puntos_Carga'].sum()
        st.metric(
            label="Puntos Sprint Audiovisual", 
            value=f"{int(total_pts_av)} pts",
            delta=f"{len(av_tasks)} tareas"
        )
    with col4:
        dev_tasks = df_filtered[df_filtered['team'] == 'Front / Desarrollo']
        total_pts_dev = (dev_tasks['Ranking']).sum()
        st.metric(
            label="Carga Front (Ranking Ponderado)", 
            value=f"{int(total_pts_dev)} pts",
            delta=f"{len(dev_tasks)} tareas"
        )
        
    st.markdown("---")
    
    # Main visual summary
    col_left, col_right = st.columns([1, 1])
    
    with col_left:
        st.markdown("#### Distribución de Tareas por Estado y Equipo")
        fig_team_status = px.histogram(
            df_filtered, 
            x="team", 
            color="status",
            barmode="group",
            color_discrete_map={"Open": "#3b82f6", "Doing": "#f59e0b", "Review": "#8b5cf6", "Closed": "#10b981"},
            category_orders={"status": ["Open", "Doing", "Review", "Closed"]},
            labels={"team": "Equipo", "count": "Cantidad", "status": "Estado"}
        )
        fig_team_status.update_layout(height=350)
        st.plotly_chart(customize_plotly(fig_team_status), use_container_width=True)
        
    with col_right:
        st.markdown("#### Relación de Entregables Registrados")
        # Extract deliverable count
        entregables = df_filtered[df_filtered['Entregable_Final'].notna()]
        st.dataframe(
            entregables[['task_id', 'task_name', 'team', 'status', 'Entregable_Final']],
            column_config={
                "task_id": "ID",
                "task_name": "Nombre Tarea",
                "team": "Equipo",
                "status": "Estado",
                "Entregable_Final": st.column_config.LinkColumn("Enlace Entregable", display_text="Ver Entregable Link")
            },
            hide_index=True,
            use_container_width=True,
            height=300
        )

# ====================================================
# TAB: EQUIPO AUDIOVISUAL
# ====================================================
with tab_av:
    st.markdown("### 🎬 Métricas del Equipo Audiovisual")
    
    df_av = df_filtered[df_filtered['team'] == 'Audiovisual']
    
    if df_av.empty:
        st.warning("No hay tareas del equipo Audiovisual que cumplan con los filtros seleccionados.")
    else:
        # Audiovisual metrics
        col_av_1, col_av_2, col_av_3 = st.columns(3)
        
        with col_av_1:
            total_charge = df_av['Puntos_Carga'].sum()
            st.metric(label="Carga Audiovisual Total", value=f"{int(total_charge)} pts", delta=f"{len(df_av)} tareas")
            
        with col_av_2:
            # Deliveries overdue
            df_av_active = df_av[df_av['status'] != 'Closed']
            overdue_count = 0
            if not df_av_active.empty:
                overdue_count = sum((df_av_active['Fecha_Entrega_Solicitada_dt'].dt.date < TODAY.date()))
            st.metric(
                label="Entregas Críticas/Atrasadas", 
                value=f"{overdue_count} tareas", 
                delta="Requiere atención inmediata", 
                delta_color="inverse" if overdue_count > 0 else "normal"
            )
            
        with col_av_3:
            completed_av = len(df_av[df_av['status'] == 'Closed'])
            pct = (completed_av / len(df_av)) * 100 if len(df_av) > 0 else 0
            st.metric(label="Tasa de Cierre", value=f"{pct:.1f}%", delta=f"{completed_av} completadas")
            
        st.markdown("---")
        
        # 1. Carga de Trabajo Total por Persona
        col_av_left, col_av_right = st.columns([1.2, 1])
        
        with col_av_left:
            st.markdown("#### ⏳ Carga de Trabajo Total (Puntos Carga por Asignado)")
            workload_av = df_av.groupby('assignee')['Puntos_Carga'].sum().reset_index()
            
            fig_workload_av = px.bar(
                workload_av,
                x='Puntos_Carga',
                y='assignee',
                orientation='h',
                color='Puntos_Carga',
                color_continuous_scale=px.colors.sequential.Agsunset,
                labels={'Puntos_Carga': 'Puntos de Carga', 'assignee': 'Asignado'}
            )
            fig_workload_av.update_layout(coloraxis_showscale=False, height=300)
            st.plotly_chart(customize_plotly(fig_workload_av), use_container_width=True)
            
        with col_av_right:
            st.markdown("#### 🚦 Semáforo de Entregas (Tareas Activas)")
            
            # Build semaphore data
            semaphore_data = []
            for _, row in df_av.iterrows():
                if row['status'] == 'Closed':
                    continue
                
                req_date = row['Fecha_Entrega_Solicitada_dt']
                if pd.isna(req_date):
                    continue
                
                days_left = (req_date.date() - TODAY.date()).days
                
                if days_left < 0:
                    sem_status = "🔴 Crítico (Atrasado)"
                elif 0 <= days_left <= 2:
                    sem_status = "🟡 En Riesgo (Próximo)"
                else:
                    sem_status = "🟢 A tiempo"
                    
                semaphore_data.append({
                    "Tarea": row['task_name'],
                    "Asignado": row['assignee'],
                    "Solicitada": row['Fecha_Entrega_Solicitada'],
                    "Días Restantes": days_left,
                    "Semáforo": sem_status
                })
                
            if semaphore_data:
                df_sem = pd.DataFrame(semaphore_data).sort_values("Días Restantes")
                st.dataframe(
                    df_sem,
                    column_config={
                        "Tarea": "Nombre Tarea",
                        "Asignado": "Asignado",
                        "Solicitada": "Fecha Solicitud",
                        "Días Restantes": st.column_config.NumberColumn(
                            "Días Restantes",
                            format="%d d"
                        ),
                        "Semáforo": st.column_config.TextColumn(
                            "Estado de Entrega",
                            help="🔴 Atrasado | 🟡 <= 2 días | 🟢 > 2 días"
                        )
                    },
                    hide_index=True,
                    use_container_width=True,
                    height=250
                )
            else:
                st.success("🎉 ¡No hay tareas pendientes en el Semáforo de Entregas!")
                
        st.markdown("---")
        
        # 2. Gráficos de Volumen (Categoría y País)
        col_vol_1, col_vol_2 = st.columns(2)
        
        with col_vol_1:
            st.markdown("#### 📂 Volumen por Categoría")
            cat_counts = df_av['Categoría'].value_counts().reset_index()
            cat_counts.columns = ['Categoría', 'Cantidad']
            fig_cat = px.bar(
                cat_counts,
                x='Cantidad',
                y='Categoría',
                orientation='h',
                color='Cantidad',
                color_continuous_scale=px.colors.sequential.Purp,
                labels={'Cantidad': 'Cantidad de Tareas', 'Categoría': 'Categoría'}
            )
            fig_cat.update_layout(coloraxis_showscale=False, height=280)
            st.plotly_chart(customize_plotly(fig_cat), use_container_width=True)
            
        with col_vol_2:
            st.markdown("#### 🌎 Volumen por País")
            country_counts = df_av['País'].value_counts().reset_index()
            country_counts.columns = ['País', 'Cantidad']
            fig_country = px.bar(
                country_counts,
                x='País',
                y='Cantidad',
                color='Cantidad',
                color_continuous_scale=px.colors.sequential.Teal,
                labels={'Cantidad': 'Cantidad de Tareas', 'País': 'País'}
            )
            fig_country.update_layout(coloraxis_showscale=False, height=280)
            st.plotly_chart(customize_plotly(fig_country), use_container_width=True)

# ====================================================
# TAB: EQUIPO FRONT / DESARROLLO
# ====================================================
with tab_dev:
    st.markdown("### 💻 Métricas del Equipo Front / Desarrollo")
    
    df_dev = df_filtered[df_filtered['team'] == 'Front / Desarrollo']
    
    if df_dev.empty:
        st.warning("No hay tareas del equipo Front/Desarrollo que cumplan con los filtros seleccionados.")
    else:
        # Dev metrics
        col_dev_1, col_dev_2, col_dev_3 = st.columns(3)
        
        with col_dev_1:
            # Weighted workload: Ranking 2 count doubles, Ranking 1 count normal.
            # This is equivalent to summing the Ranking column values.
            total_weighted_points = df_dev['Ranking'].sum()
            st.metric(label="Carga de Trabajo Real (Ranking Ponderado)", value=f"{int(total_weighted_points)} pts", delta=f"{len(df_dev)} tareas netas")
            
        with col_dev_2:
            # Calculate resolution times
            df_dev_closed = df_dev[df_dev['status'] == 'Closed'].copy()
            if not df_dev_closed.empty:
                df_dev_closed['res_time_days'] = (df_dev_closed['closed_at'] - df_dev_closed['created_at']).dt.total_seconds() / (24 * 3600)
                avg_res_time = df_dev_closed['res_time_days'].mean()
                st.metric(label="Tiempo Promedio de Cierre", value=f"{avg_res_time:.1f} días", delta="Sprint actual")
            else:
                st.metric(label="Tiempo Promedio de Cierre", value="N/A", delta="Sin tareas cerradas")
                
        with col_dev_3:
            complex_tasks = len(df_dev[df_dev['Ranking'] == 2])
            st.metric(label="Tareas Complejas (Ranking 2)", value=f"{complex_tasks}", delta=f"{len(df_dev) - complex_tasks} tareas simples")
            
        st.markdown("---")
        
        col_d_left, col_d_right = st.columns(2)
        
        with col_d_left:
            st.markdown("#### 🏋️ Carga de Trabajo Real por Desarrollador")
            # Group by assignee and sum Ranking
            dev_workload = df_dev.groupby('assignee')['Ranking'].sum().reset_index()
            dev_workload.columns = ['Desarrollador', 'Carga Real Ponderada']
            
            # Simple card count vs weighted points table next to it or custom bars
            fig_dev_work = px.bar(
                dev_workload,
                x='Desarrollador',
                y='Carga Real Ponderada',
                color='Carga Real Ponderada',
                color_continuous_scale=px.colors.sequential.Magenta,
                labels={'Carga Real Ponderada': 'Puntos de Carga (Ranking Ponderado)'}
            )
            fig_dev_work.update_layout(coloraxis_showscale=False, height=320)
            st.plotly_chart(customize_plotly(fig_dev_work), use_container_width=True)
            
            st.caption("ℹ️ *Una tarea con Ranking 2 (Complejo) equivale al peso de dos tarjetas con Ranking 1 (Simple).*")
            
        with col_d_right:
            st.markdown("#### ⏱️ Tiempos de Resolución Promedio por Complejidad")
            
            if not df_dev_closed.empty:
                # Group by Ranking (1 vs 2) and calculate mean resolution time
                res_by_rank = df_dev_closed.groupby('Ranking')['res_time_days'].mean().reset_index()
                res_by_rank['Tipo Tarea'] = res_by_rank['Ranking'].map({1: "Simple (Ranking 1)", 2: "Complejo (Ranking 2)"})
                
                fig_res_time = px.bar(
                    res_by_rank,
                    x='Tipo Tarea',
                    y='res_time_days',
                    color='Tipo Tarea',
                    color_discrete_map={"Simple (Ranking 1)": "#38bdf8", "Complejo (Ranking 2)": "#a855f7"},
                    labels={'res_time_days': 'Días Promedio', 'Tipo Tarea': 'Complejidad'}
                )
                fig_res_time.update_layout(showlegend=False, height=320)
                st.plotly_chart(customize_plotly(fig_res_time), use_container_width=True)
            else:
                st.info("💡 Genera o cierra tareas en el dashboard para ver el gráfico de Tiempos de Resolución Promedio.")

# ====================================================
# TAB: EQUIPO DISEÑO / BRAND
# ====================================================
with tab_design:
    st.markdown("### 🎨 Métricas del Equipo Diseño / Brand")
    
    df_design = df_filtered[df_filtered['team'] == "Diseño / Brand"]
    
    if df_design.empty:
        st.warning("No hay tareas del equipo Diseño/Brand que cumplan con los filtros seleccionados.")
    else:
        # Design metrics
        col_dsn_1, col_dsn_2, col_dsn_3 = st.columns(3)
        
        with col_dsn_1:
            total_hours = df_design['Puntos_Carga'].sum()
            st.metric(label="Carga de Trabajo Total (Horas)", value=f"{int(total_hours)} hrs", delta=f"{len(df_design)} tareas")
            
        with col_dsn_2:
            # Doing to Closed calculation
            df_dsn_closed = df_design[(df_design['status'] == 'Closed') & (df_design['doing_at'].notna()) & (df_design['closed_at'].notna())].copy()
            if not df_dsn_closed.empty:
                df_dsn_closed['doing_to_closed_hours'] = (df_dsn_closed['closed_at'] - df_dsn_closed['doing_at']).dt.total_seconds() / 3600
                avg_crucial_hours = df_dsn_closed['doing_to_closed_hours'].mean()
                if avg_crucial_hours >= 24:
                    avg_val_str = f"{avg_crucial_hours/24:.1f} días"
                else:
                    avg_val_str = f"{avg_crucial_hours:.1f} horas"
                st.metric(label="Tiempo Crucial Promedio (Doing a Closed)", value=avg_val_str, delta="Eficiencia de Ejecución")
            else:
                st.metric(label="Tiempo Crucial Promedio (Doing a Closed)", value="N/A", delta="Sin datos de ciclo")
                
        with col_dsn_3:
            # Ontrack rate
            ontrack_tasks = len(df_design[df_design['Estado_Entrega'] == 'A tiempo'])
            total_eff = (ontrack_tasks / len(df_design)) * 100 if len(df_design) > 0 else 0
            st.metric(label="Entregas A Tiempo (Ratio)", value=f"{total_eff:.1f}%", delta="Meta Sprint: >90%")
            
        st.markdown("---")
        
        col_dsn_l, col_dsn_r = st.columns(2)
        
        with col_dsn_l:
            st.markdown("#### ⏳ Carga Semanal por Diseñadora (Horas)")
            dsn_workload = df_design.groupby('assignee')['Puntos_Carga'].sum().reset_index()
            dsn_workload.columns = ['Diseñadora', 'Horas Asignadas']
            
            fig_dsn_work = px.bar(
                dsn_workload,
                x='Horas Asignadas',
                y='Diseñadora',
                orientation='h',
                color='Horas Asignadas',
                color_continuous_scale=px.colors.sequential.Sunsetdark,
                labels={'Horas Asignadas': 'Horas de Carga', 'Diseñadora': 'Diseñadora'}
            )
            fig_dsn_work.update_layout(coloraxis_showscale=False, height=280)
            st.plotly_chart(customize_plotly(fig_dsn_work), use_container_width=True)
            
        with col_dsn_r:
            st.markdown("#### 🍰 Eficiencia de Entregas (Estados de Entrega)")
            
            delivery_efficiency = df_design['Estado_Entrega'].value_counts().reset_index()
            delivery_efficiency.columns = ['Estado_Entrega', 'Cantidad']
            
            fig_pie = px.pie(
                delivery_efficiency,
                names='Estado_Entrega',
                values='Cantidad',
                color='Estado_Entrega',
                color_discrete_map={
                    "A tiempo": "#10b981", 
                    "Atrasado por diseño": "#f59e0b", 
                    "Atrasado por contenido": "#ec4899", 
                    "Cancelado": "#ef4444"
                },
                hole=0.4
            )
            fig_pie.update_traces(textposition='inside', textinfo='percent+label')
            fig_pie.update_layout(height=280, showlegend=False)
            st.plotly_chart(customize_plotly(fig_pie), use_container_width=True)
            
        st.markdown("---")
        
        # Doing to Closed Detail
        st.markdown("#### ⏱️ Medición de Tiempo Crucial (Doing a Closed) por Tarea Completada")
        if not df_dsn_closed.empty:
            # Detail table of completed tasks and hours
            df_dsn_closed['Doing to Closed (Horas)'] = df_dsn_closed['doing_to_closed_hours'].round(1)
            df_dsn_closed['Doing to Closed (Días)'] = (df_dsn_closed['doing_to_closed_hours'] / 24).round(2)
            
            fig_crucial = px.bar(
                df_dsn_closed,
                x='task_id',
                y='Doing to Closed (Horas)',
                hover_data=['task_name', 'assignee', 'Doing to Closed (Días)'],
                color='Doing to Closed (Horas)',
                color_continuous_scale=px.colors.sequential.Viridis,
                labels={'task_id': 'ID Tarea', 'Doing to Closed (Horas)': 'Horas Transcurridas'}
            )
            fig_crucial.update_layout(coloraxis_showscale=False, height=280)
            st.plotly_chart(customize_plotly(fig_crucial), use_container_width=True)
            
            st.dataframe(
                df_dsn_closed[['task_id', 'task_name', 'assignee', 'Estado_Entrega', 'Doing to Closed (Horas)', 'Doing to Closed (Días)']],
                column_config={
                    "task_id": "ID",
                    "task_name": "Nombre Tarea",
                    "assignee": "Asignado",
                    "Estado_Entrega": "Estado Entrega",
                    "Doing to Closed (Horas)": st.column_config.NumberColumn("Duración (Horas)", format="%d hrs"),
                    "Doing to Closed (Días)": st.column_config.NumberColumn("Equivalente (Días)", format="%.2f d")
                },
                hide_index=True,
                use_container_width=True,
                height=200
            )
        else:
            st.info("💡 En este sprint no hay tareas cerradas con transiciones registradas para graficar el Tiempo Crucial.")

# ----------------------------------------------------
# 8. RAW DATA & EXTRACTED METRICS VIEW
# ----------------------------------------------------
st.markdown("---")
with st.expander("🔍 Inspeccionar Base de Datos de ClickUp Completa (Simulación)"):
    st.markdown("A continuación se visualizan las descripciones de ClickUp sin procesar junto con los campos extraídos automáticamente:")
    
    inspect_df = df_parsed.copy()
    
    # Clean datetime columns for display
    for col in ['created_at', 'doing_at', 'closed_at']:
        inspect_df[col] = inspect_df[col].dt.strftime('%Y-%m-%d %H:%M')
        
    st.dataframe(
        inspect_df[[
            'task_id', 'task_name', 'team', 'assignee', 'status', 
            'Puntos_Carga', 'Ranking', 'Estado_Entrega', 'Entregable_Final', 
            'País', 'Categoría', 'Fecha_Entrega_Solicitada', 'description'
        ]],
        column_config={
            "task_id": "ID",
            "task_name": "Nombre",
            "team": "Equipo",
            "assignee": "Asignado",
            "status": "Estado ClickUp",
            "Puntos_Carga": "Puntos Carga / Horas",
            "Ranking": "Ranking Complejidad",
            "Estado_Entrega": "Diseño Estado",
            "Entregable_Final": st.column_config.LinkColumn("Entregable"),
            "País": "País (AV)",
            "Categoría": "Categoría (AV)",
            "Fecha_Entrega_Solicitada": "Fecha Entrega (AV)",
            "description": st.column_config.TextColumn("Descripción ClickUp (Raw Text)", width="large")
        },
        use_container_width=True,
        height=400
    )
