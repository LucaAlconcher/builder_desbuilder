from pyproj import Transformer
import numpy as np
import json
from pathlib import Path

GRID = Path(__file__).parent / "geoidear-16" / "geoidear16.gtx"
class Geoidear:

    def __init__(self, data=None):
        if data is not None:

            if isinstance(data, list):
                self.dataList = np.array(data, dtype=float)

            elif isinstance(data, str):
                try:
                    self.dataList = np.array(json.loads(data), dtype=float)
                except json.JSONDecodeError:
                    self.dataList = self.createListFromString(data)
            else:
                raise TypeError("data must be list or string")

        self.transformer = Transformer.from_pipeline(
            f"""
            +proj=pipeline
            +step +proj=unitconvert +xy_in=deg +xy_out=rad
            +step +proj=vgridshift +grids={GRID.as_posix()}
            """
        )

    def transform(self, lon, lat, h):
        _, _, H = self.transformer.transform(lon, lat, h)
        return H

    def processList(self):
        lat = self.dataList[:, 0]
        lon = self.dataList[:, 1]
        h   = self.dataList[:, 2]

        _, _, H = self.transformer.transform(lon, lat, h)

        return np.column_stack((
            np.round(lat, 6),
            np.round(lon, 6),
            np.round(H, 3)
        ))

    def createListFromString(self, data):
        data = data.replace(',', ' ')
        rows = []
        for line in data.splitlines():
            v = line.split()
            if len(v) < 3:
                v.append(0)
            rows.append(v)
        return np.array(rows, dtype=float)