# 📊 ClickUp Flow Control Dashboard

Este proyecto es una aplicación web interactiva desarrollada en **Python** con **Streamlit** que sirve como panel de control para un flujo automatizado de ClickUp. La aplicación descarga las tareas de una lista específica en tiempo real y extrae métricas clave analizando expresiones regulares en la descripción en texto plano de cada tarea.

## 🚀 Instalación y Ejecución Local

Para que tu líder o cualquier otro desarrollador configure el proyecto localmente, debe seguir estos pasos:

1. **Clonar el repositorio:**
   ```bash
   git clone https://github.com/panaya-dot/clickup.git
   cd clickup
   ```

2. **Instalar dependencias:**
   Se recomienda usar un entorno virtual de Python (versión 3.9 o superior).
   ```bash
   pip install -r requirements.txt
   ```

3. **Configurar credenciales locales:**
   Crea un archivo de configuración para secrets en `.streamlit/secrets.toml`:
   ```toml
   CLICKUP_TOKEN = "pk_tu_token_personal_de_clickup"
   LIST_ID = "tu_id_de_lista_numerico"
   ```

4. **Ejecutar el dashboard:**
   ```bash
   streamlit run app.py
   ```

---

## 🔑 Configuración de Credenciales en la Nube

Para el despliegue en **Streamlit Community Cloud**:
1. Accede a los ajustes de la aplicación (**App settings**).
2. Entra a la pestaña **Secrets**.
3. Pega tus credenciales en formato TOML y guarda:
   ```toml
   CLICKUP_TOKEN = "pk_TU_TOKEN_PERSONAL_DE_CLICKUP"
   LIST_ID = "TU_ID_DE_LISTA_NUMERICO"
   ```

---

## 📝 Guía de Formato para Tareas en ClickUp

El parser de la aplicación lee las líneas de texto dentro del campo **Descripción** de cada tarea. Para que los gráficos e indicadores muestren información real, las tareas en ClickUp deben contener los siguientes campos de texto (respetando las etiquetas exactas):

### 🎬 1. EQUIPO AUDIOVISUAL
Las tareas de este equipo deben incluir la etiqueta o tag `AV` o `Audiovisual` en ClickUp. En la descripción debe escribirse:
```text
Puntos_Carga: 5
Entregable_Final: https://url-al-video.mp4
Solicitante: Pilar Anaya
País: México
Categoría: Video Promo
Fecha_Entrega_Solicitada: 2026-06-25
```
* *Categorías sugeridas:* `Video Promo`, `Animación 3D`, `Locución`, `Social Media Clip`, `Edición Premium`.
* *Formato de fecha:* `YYYY-MM-DD`.

### 💻 2. EQUIPO FRONT / DESARROLLO
Las tareas de este equipo deben incluir el tag `Front`, `Desarrollo` o `DEV` en ClickUp. En la descripción debe escribirse:
```text
Ranking: 2
Entregable_Final: https://github.com/usuario/repo/pull/12
```
* *Ranking:* `1` (Simple - Peso 1) o `2` (Complejo - Peso 2).

### 🎨 3. EQUIPO DISEÑO / BRAND
Si no coincide con los tags anteriores, la tarea se asignará a este equipo por defecto. En la descripción debe escribirse:
```text
Puntos_Carga: 16
Estado_Entrega: A tiempo
Entregable_Final: https://figma.com/file/id_del_archivo
Célula_País: Célula MX
Fecha_Entrega_Límite: 2026-06-20
```
* *Puntos_Carga:* Número de horas estimadas (1 punto = 1 hora).
* *Estado_Entrega:* Debe ser uno de los siguientes: `A tiempo`, `Atrasado por diseño`, `Atrasado por contenido`, `Cancelado`.

---

## 🛠️ Tecnologías Utilizadas
- **Python**: Lenguaje base.
- **Streamlit**: Framework ágil para la interfaz web interactiva.
- **Pandas & NumPy**: Procesamiento y estructuración de datos.
- **Plotly Express**: Gráficos interactivos y dinámicos (barras, circulares).
- **Requests**: Conexión HTTPS con la API v2 de ClickUp.
