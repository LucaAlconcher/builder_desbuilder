import os
import requests
import zipfile
import io
import uuid
import psycopg2
from lxml import etree

DB_CONFIG = {
    "host": "localhost",
    "database": "postgres",
    "user": "postgres",
    "password": "lucauali",
    "port": "5432"
}

NS = {
    'k': 'http://www.opengis.net/kml/2.2',
    'wpml': 'http://www.dji.com/wpmz/1.0.6'
}

def fetch_assets_and_routes(asset_names):
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        cur = conn.cursor()
        # Buscamos la ruta que coincida con el activo (usando LIKE para el sufijo)
        query = """
            SELECT a.name as activo, a.dock, rf.url, rf.name as ruta_name
            FROM activos_pae a
            JOIN rutas_fh2 rf ON rf.name LIKE a.name || '%%'
            WHERE a.name IN %s
        """
        cur.execute(query, (tuple(asset_names),))
        results = cur.fetchall()
        cur.close()
        conn.close()
        return results
    except Exception as e:
        print(f"❌ Error DB: {e}")
        return []

def run_dock_merger(asset_names, nombre_base):
    raw_data = fetch_assets_and_routes(asset_names)
    if not raw_data:
        return 0

    # Agrupamos por Dock por si seleccionaste activos de distintos docks
    docks_map = {}
    for activo, dock, url, r_name in raw_data:
        if dock not in docks_map:
            docks_map[dock] = []
        docks_map[dock].append({'url': url, 'activo': activo})

    base_dir = os.path.dirname(os.path.abspath(__file__))
    output_folder = os.path.join(base_dir, "poc")
    if not os.path.exists(output_folder):
        os.makedirs(output_folder)

    for dock_id, items in docks_map.items():
        if len(items) < 2 and nombre_base.lower() != "falla com":
            # Si solo hay uno y no es un nombre especial, podrías saltarlo o procesarlo igual
            pass

        # Determinar nombre de archivo según tu lógica anterior
        nombres_activos = "-".join([item['activo'] for item in items])
        if nombre_base.strip().lower() == "falla com":
            filename = f"Falla Com-{dock_id}-{nombres_activos}.kmz"
        elif nombre_base.strip():
            filename = f"{nombre_base}.kmz"
        else:
            filename = f"{dock_id}-{nombres_activos}.kmz"

        output_path = os.path.join(output_folder, filename)
        
        all_placemarks = []
        base_kmz_content = None
        parser = etree.XMLParser(remove_blank_text=True)

        # 1. Descarga y extracción
        for idx, item in enumerate(items):
            res = requests.get(item['url'])
            if res.status_code != 200: continue
            
            kmz_bytes = res.content
            with zipfile.ZipFile(io.BytesIO(kmz_bytes), 'r') as z:
                kml_data = z.read('wpmz/template.kml')
                root = etree.fromstring(kml_data, parser=parser)
                placemarks = root.xpath('//k:Placemark', namespaces=NS)
                all_placemarks.extend(placemarks)
                
                if idx == 0:
                    base_kmz_content = kmz_bytes

        if not base_kmz_content: continue

        # 2. Unión y Re-indexación (Vital para FlightHub)
        with zipfile.ZipFile(io.BytesIO(base_kmz_content), 'r') as z_base:
            template_root = etree.fromstring(z_base.read('wpmz/template.kml'), parser=parser)
            
            # Nuevo UUID para que FlightHub no use caché vieja
            new_id = str(uuid.uuid4())
            uuid_tag = template_root.xpath('//wpml:templateUuid', namespaces=NS)
            if uuid_tag: uuid_tag[0].text = new_id

            document = template_root.xpath('//k:Document', namespaces=NS)[0]
            
            # Limpiar originales
            for old_pm in document.xpath('k:Placemark', namespaces=NS):
                document.remove(old_pm)
            
            # Insertar todos con índices nuevos
            for i, pm in enumerate(all_placemarks):
                idx_tag = pm.xpath('.//wpml:index', namespaces=NS)
                if idx_tag: idx_tag[0].text = str(i)
                
                for ag_s in pm.xpath('.//wpml:actionGroupStartIndex', namespaces=NS): ag_s.text = str(i)
                for ag_e in pm.xpath('.//wpml:actionGroupEndIndex', namespaces=NS): ag_e.text = str(i)
                
                document.append(pm)

            final_xml = etree.tostring(template_root, pretty_print=True, xml_declaration=True, encoding='UTF-8')

            # 3. Guardado físico
            with zipfile.ZipFile(output_path, 'w') as z_out:
                for f_info in z_base.infolist():
                    if f_info.filename not in ['wpmz/template.kml', 'wpmz/waylines.wpml']:
                        z_out.writestr(f_info, z_base.read(f_info.filename))
                
                z_out.writestr('wpmz/template.kml', final_xml)
                z_out.writestr('wpmz/waylines.wpml', final_xml)

        print(f"✅ Generado: {filename}")

    return len(docks_map)