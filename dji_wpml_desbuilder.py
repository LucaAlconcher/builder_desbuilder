import os
import json
import math
import requests
import zipfile
import io
import psycopg2
from datetime import datetime
from lxml import etree

# DJI WPML Imports
from dji_wpml.core import KMZGenerator
from dji_wpml.models.mission_information import MissionInformation
from dji_wpml.models.mission_config import MissionConfig, DroneInfo, PayloadInfo
from dji_wpml.models.template_information import TemplateInformation
from dji_wpml.models.waylines_information import WaylinesInformation
from dji_wpml.models.waypoint_info import WaypointInfo
from dji_wpml.models.coordinate_parameter_info import CoordinateParameterInfo
from dji_wpml.models.actions import *
from dji_wpml.enums.device_enums import DeviceEnum
from dji_wpml.enums.general_enums import *

# --- CONFIGURACIÓN ---
DB_CONFIG = {
    "host": "localhost",
    "database": "postgres",
    "user": "postgres",
    "password": "lucauali",
    "port": "5432"
}

RADIO_X_METROS = 100 
OUTPUT_FOLDER = "rutas_limpias"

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
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        cur = conn.cursor()
        query = """
            SELECT DISTINCT ra.name_route, rf.url, a.lat, a.lon, a.name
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
        print(f"❌ Error en la base de datos: {e}")
        return []

def procesar_kmz_mixto(content):
    with zipfile.ZipFile(io.BytesIO(content)) as z:
        archivos = z.namelist()
        if 'wpmz/template.json' in archivos:
            data = json.loads(z.read('wpmz/template.json'))
            return data['document']
        else:
            kml_names = [f for f in archivos if f.endswith('.kml')]
            if not kml_names: return []
            root = etree.fromstring(z.read(kml_names[0]))
            ns = {'k': 'http://www.opengis.net/kml/2.2'}
            coords_nodes = root.xpath('//k:coordinates/text()', namespaces=ns)
            placemarks = []
            for i, txt in enumerate(coords_nodes):
                for c in txt.strip().split():
                    lon, lat, *alt = c.split(',')
                    placemarks.append({
                        'index': i,
                        'point': {'coordinates': f"{lon},{lat}"},
                        'executeHeight': float(alt[0]) if alt else 50.0
                    })
            return {'folder': {'placemarks': placemarks, 'templateId': 0, 'executeHeightMode': 'relativeToStartPoint'}}

# --- PIPELINE PRINCIPAL ---
def main_pipeline(lista_activos):
    datos = fetch_data_completa(lista_activos)
    if not datos:
        print("⚠️ No se encontraron coincidencias en la DB.")
        return

    rutas_agrupadas = {}
    for r_name, r_url, a_lat, a_lon, a_name in datos:
        if r_name not in rutas_agrupadas:
            rutas_agrupadas[r_name] = {'url': r_url, 'activos': []}
        rutas_agrupadas[r_name]['activos'].append({'name': a_name, 'lat': a_lat, 'lon': a_lon})

    print(f"📊 Se procesarán {len(rutas_agrupadas)} rutas únicas.")

    for r_name, info in rutas_agrupadas.items():
        print(f"\n🌍 Procesando Ruta: {r_name}")
        
        try:
            response = requests.get(info['url'], timeout=20)
            response.raise_for_status()
            puntos_originales = procesar_kmz_mixto(response.content)

            filtered_waypoints = []
            new_idx = 0

            for wp in puntos_originales:
                coords = wp.get('point', {}).get('coordinates', "0,0")
                lon, lat = map(float, coords.split(',')[:2])
                
                if any(get_distance_metres(lat, lon, a['lat'], a['lon']) <= RADIO_X_METROS for a in info['activos']):
                    continue

                wp_info = WaypointInfo(
                    index=new_idx,
                    latitude=lat,
                    longitude=lon,
                    height=wp.get('executeHeight', 50.0),
                    ellipsoid_height=wp.get('ellipsoidHeight', 0.0),
                    waypoint_speed=wp.get('waypointSpeed', 5.0),
                    waypoint_heading_param=0,
                    waypoint_turn_param=0.2,
                    use_straight_line=True,
                    is_risky=False,
                    use_global_height=True,
                    use_global_speed=True,
                    use_global_heading_param=True,
                    use_global_turn_param=True,
                    gimbal_pitch_angle=0.0,
                    quick_ortho_mapping_enable=False,
                    quick_ortho_mapping_pitch=0.0,
                    action_group=None
                )
                filtered_waypoints.append(wp_info)
                new_idx += 1

            # CONSTRUIR KMZ
            mission_config = MissionConfig(
                fly_to_wayline_mode=FlyToWaylineMode.SAFELY,
                finish_action=FinishAction.GO_HOME,
                exit_on_rc_lost=ExitOnRCLost.EXECUTE_LOST_ACTION,
                execute_rc_lost_action=ExecuteRCLostAction.GO_HOME,
                take_off_security_height=50.0,
                global_transitional_speed=10.0,
                global_rth_height=100.0,
                drone_info=DroneInfo(data=DeviceEnum.M3TD),
                payload_info=PayloadInfo(data=DeviceEnum.M3TD_CAMERA),
                auto_reroute_info=None
            )

            template_info = TemplateInformation(
                template_type=TemplateType.WAYPOINT,
                template_id=0,
                auto_flight_speed=10.0,
                waypoint_info=filtered_waypoints,
                payload_param=None,  # <--- CORRECCIÓN: Argumento ahora obligatorio
                wayline_coordinate_sys_param=CoordinateParameterInfo(
                    height_mode=ExecuteHeightMode.RELATIVE_TO_START_POINT,
                    positioning_type=LatitudeAndLongitudeAndAltitudeDataSources.GPS
                )
            )

            waylines_info = WaylinesInformation(
                template_id=0,
                wayline_id=0,
                auto_flight_speed=10.0,
                execute_height_mode=ExecuteHeightMode.RELATIVE_TO_START_POINT,
                waypoint_info=filtered_waypoints
            )

            mission_info = MissionInformation(
                author="System",
                mission_config=mission_config,
                template_information=template_info,
                waylines_information=waylines_info
            )

            generator = KMZGenerator(mission_info)
            generator.build(f"CLEAN_{r_name}.kmz", output_dir=OUTPUT_FOLDER)
            print(f"✅ KMZ generado: {OUTPUT_FOLDER}/CLEAN_{r_name}.kmz")
            
        except Exception as e:
            print(f"❌ Error en {r_name}: {e}")

if __name__ == "__main__":
    main_pipeline(['PET-16', 'PET-818', 'PET-837'])