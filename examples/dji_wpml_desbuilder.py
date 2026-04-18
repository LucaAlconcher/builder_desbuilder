import os
import math
import requests
import zipfile
import io
import psycopg2
from lxml import etree

# --- CONFIGURACIÓN ---
DB_CONFIG = {
    "host": "localhost",
    "database": "postgres",
    "user": "postgres",
    "password": "lucauali",
    "port": "5432"
}
RADIO_X_METROS = 100 
OUTPUT_FOLDER = "poc"

if not os.path.exists(OUTPUT_FOLDER):
    os.makedirs(OUTPUT_FOLDER)

# --- UTILIDADES ---
def get_distance_metres(lat1, lon1, lat2, lon2):
    R = 6371000.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = math.sin(dphi/2)**2 + math.cos(phi1)*math.cos(phi2)*math.sin(dlon/2)**2
    return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1-a))

def fetch_data_completa(asset_names):
    print(f"📡 Paso 1: Buscando activos en DB...")
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        cur = conn.cursor()
        query = """
            SELECT ra.name_route, rf.url, a.lat, a.lon, a.name
            FROM rutas_activos ra
            JOIN activos_gsj_pae a ON ra.name = a.name
            JOIN rutas_fh2 rf ON ra.name_route = rf.name
            WHERE a.name IN %s 
            AND (ra.name_route LIKE 'D-%%' OR ra.name_route LIKE 'BP-%%');
        """
        cur.execute(query, (tuple(asset_names),))
        results = cur.fetchall()
        cur.close()
        conn.close()
        return results
    except Exception as e:
        print(f"❌ Error DB: {e}")
        return []

def run_cleaner(activos_input):
    datos = fetch_data_completa(activos_input)
    rutas_agrupadas = {}
    
    # 1. Agrupamos los datos
    for r_name, r_url, a_lat, a_lon, a_name in datos:
        if r_name not in rutas_agrupadas:
            rutas_agrupadas[r_name] = {'url': r_url, 'activos': []}
        rutas_agrupadas[r_name]['activos'].append({'lat': a_lat, 'lon': a_lon, 'name': a_name})
    
    # IMPORTANTE: Aquí NO debe haber un return.
    
    # 2. Procesamos cada ruta
    for r_name, info in rutas_agrupadas.items():
        print(f"\n🌍 Procesando Ruta: {r_name}")
        try:
            res = requests.get(info['url'], timeout=20)
            res.raise_for_status()
            
            kmz_buffer = io.BytesIO(res.content)
            
            with zipfile.ZipFile(kmz_buffer, 'r') as z_in:
                kml_content = z_in.read('wpmz/template.kml')
                
                parser = etree.XMLParser(remove_blank_text=True)
                root = etree.fromstring(kml_content, parser=parser)
                ns = {'k': 'http://www.opengis.net/kml/2.2', 'wpml': 'http://www.dji.com/wpmz/1.0.6'}
                
                placemarks = root.xpath('//k:Placemark', namespaces=ns)
                eliminados = 0
                for pm in placemarks:
                    coords_text = pm.xpath('.//k:coordinates/text()', namespaces=ns)[0].strip()
                    lon, lat, *_ = map(float, coords_text.split(','))

                    if any(get_distance_metres(lat, lon, a['lat'], a['lon']) <= RADIO_X_METROS for a in info['activos']):
                        pm.getparent().remove(pm)
                        eliminados += 1
                
                remaining_pms = root.xpath('//k:Placemark', namespaces=ns)
                for i, pm in enumerate(remaining_pms):
                    index_tag = pm.xpath('.//wpml:index', namespaces=ns)
                    if index_tag: index_tag[0].text = str(i)
                    
                    ag_start = pm.xpath('.//wpml:actionGroupStartIndex', namespaces=ns)
                    if ag_start: ag_start[0].text = str(i)
                    ag_end = pm.xpath('.//wpml:actionGroupEndIndex', namespaces=ns)
                    if ag_end: ag_end[0].text = str(i)

                new_xml = etree.tostring(root, pretty_print=True, xml_declaration=True, encoding='UTF-8')

                output_path = os.path.join(OUTPUT_FOLDER, f"CLEAN_{r_name}.kmz")
                with zipfile.ZipFile(output_path, 'w') as z_out:
                    for item in z_in.infolist():
                        if item.filename not in ['wpmz/template.kml', 'wpmz/waylines.wpml']:
                            z_out.writestr(item, z_in.read(item.filename))
                    
                    z_out.writestr('wpmz/template.kml', new_xml)
                    z_out.writestr('wpmz/waylines.wpml', new_xml)
                
                print(f"✅ KMZ generado: {output_path}")

        except Exception as e:
            print(f"❌ Error crítico en {r_name}: {e}")

    # EL RETORNO VA AQUÍ (Al final de todo)
    return len(rutas_agrupadas)
if __name__ == "__main__":
    run_cleaner(['PET-16', 'PET-818', 'PET-837'])