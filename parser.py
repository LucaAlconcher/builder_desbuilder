import zipfile
import psycopg2
import os
import re
from lxml import etree
from bs4 import BeautifulSoup
from psycopg2.extras import execute_values

# Configuración de tu base de datos PostgreSQL
DB_CONFIG = {
    "host": "localhost",
    "database": "postgres",
    "user": "postgres",
    "password": "lucauali",
    "port": "5432"
}

def clean_se_text(text):
    if not text:
        return text
    # Separa palabras pegadas (ej: BombeoMecanico -> Bombeo Mecanico)
    text = re.sub(r'([a-z])([A-Z])', r'\1 \2', text)
    # Corrige específicamente la tilde de Mecánico si existe la palabra
    text = text.replace("Mecanico", "Mecánico")
    return text

def process_xml(file_handle, cur, conn):
    context = etree.iterparse(file_handle, events=('end',), tag='{http://www.opengis.net/kml/2.2}Placemark')
    
    buffer_activos = []
    count = 0

    for event, elem in context:
        ns = {'kml': 'http://www.opengis.net/kml/2.2'}
        desc_node = elem.find('kml:description', namespaces=ns)
        
        if desc_node is not None and desc_node.text:
            soup = BeautifulSoup(desc_node.text, 'lxml')
            rows = soup.find_all('tr')
            
            data = {}
            for row in rows:
                cols = row.find_all('td')
                if len(cols) == 2:
                    data[cols[0].get_text(strip=True)] = cols[1].get_text(strip=True)
            
            name = data.get('Nombre PAE') or data.get('ID')
            raw_lat = data.get('Lat')
            raw_lon = data.get('Long')
            yac = data.get('YACIMIENTO_PROD')
            id_s = data.get('ID sist')
            
            # NUEVO: Extraer y limpiar el campo SE
            raw_se = data.get('SE')
            se_limpio = clean_se_text(raw_se)

            if name and raw_lat and raw_lon:
                try:
                    lat_fixed = float(raw_lat.replace(',', '.').strip())
                    lon_fixed = float(raw_lon.replace(',', '.').strip())
                    
                    # Agregamos se_limpio a la tupla
                    buffer_activos.append((name, lat_fixed, lon_fixed, yac, id_s, se_limpio))
                    count += 1
                except ValueError:
                    continue

        if len(buffer_activos) >= 500:
            # Actualizada la consulta con la columna 'se'
            execute_values(cur, """
                INSERT INTO activos_GSJ_pae (name, lat, lon, yacimiento, id_sist, well_type) 
                VALUES %s
            """, buffer_activos)
            conn.commit()
            buffer_activos = []
            print(f"✅ Procesados {count} registros...")

        elem.clear()
        while elem.getprevious() is not None:
            del elem.getparent()[0]

    if buffer_activos:
        execute_values(cur, "INSERT INTO activos_GSJ_pae (name, lat, lon, yacimiento, id_sist, well_type) VALUES %s", buffer_activos)
        conn.commit()
    
    return count

def kmz_to_postgresql(file_path):
    if not os.path.exists(file_path):
        print(f"❌ Error: No se encuentra el archivo {file_path}")
        return

    try:
        conn = psycopg2.connect(**DB_CONFIG)
        cur = conn.cursor()
        
        # Agregamos la columna 'se' a la creación de la tabla
        cur.execute('''
            CREATE TABLE IF NOT EXISTS activos_GSJ_pae (
                id SERIAL PRIMARY KEY,
                name TEXT,
                lat DOUBLE PRECISION,
                lon DOUBLE PRECISION,
                yacimiento TEXT,
                id_sist TEXT,
                well_type TEXT,
                fecha_carga TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
        ''')
        conn.commit()

        print(f"🚀 Iniciando procesamiento de: {file_path}")

        # Intentar como KMZ (ZIP)
        try:
            with zipfile.ZipFile(file_path, 'r') as z:
                kml_name = [f for f in z.namelist() if f.endswith('.kml')][0]
                with z.open(kml_name) as f:
                    total = process_xml(f, cur, conn)
        # Si falla el ZIP, intentar como KML directo
        except zipfile.BadZipFile:
            with open(file_path, 'rb') as f:
                total = process_xml(f, cur, conn)

        print(f"🎉 Finalizado. Total de activos en base de datos: {total}")

    except Exception as e:
        print(f"❌ Error general: {e}")
    finally:
        if 'cur' in locals(): cur.close()
        if 'conn' in locals(): conn.close()

if __name__ == "__main__":
    # Asegúrate de que el nombre del archivo coincida exactamente
    kmz_to_postgresql('20250901_GSJ.kmz')