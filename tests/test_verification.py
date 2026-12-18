"""Verification of the core processing operations on small synthetic inputs.

Each test builds inputs whose correct output can be worked out by hand and compares it
with what FricMaps produces:

* attribute-dependent buffering of roads and railways (Eqs. 1-2 of the paper);
* removal of transport segments at selected wildlife crossing structures;
* the scenario reconstruction (modal value in an 11 x 11-pixel window).

Priority-based rasterisation of overlapping classes is verified in
``test_rasterization.py``, and a full run is compared with the expected rasters of the
test dataset with ``tools/compare_rasters.py``.

They need QGIS (PyQGIS, Processing and GDAL) and are skipped without it. Run from the
repository root, with the Python interpreter of QGIS::

    python -m unittest tests.test_verification -v
"""

import os
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

HAVE_QGIS = True
try:
    for candidate in ("/usr/share/qgis/python/plugins",):
        if os.path.isdir(candidate) and candidate not in sys.path:
            sys.path.append(candidate)
    import numpy as np
    from osgeo import gdal, osr
    from qgis.core import (
        QgsApplication,
        QgsCoordinateReferenceSystem,
        QgsCoordinateTransformContext,
        QgsFeature,
        QgsGeometry,
        QgsPointXY,
        QgsRectangle,
        QgsVectorFileWriter,
        QgsVectorLayer,
    )

    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    _APP = QgsApplication.instance() or QgsApplication([], False)
    if QgsApplication.instance() is _APP:
        _APP.initQgis()
    import processing  # noqa: F401
    from processing.core.Processing import Processing

    Processing.initialize()
    from fricmaps_plugin.core import data_processing as dp
    from fricmaps_plugin.core import raster_processing as rp
except Exception:  # pragma: no cover - depends on the interpreter
    HAVE_QGIS = False

X0, Y0 = 900000.0, 6800000.0  # south-west corner of the synthetic area (Lambert-93)
CRS = "EPSG:2154"


# --------------------------------------------------------------------------- helpers
def P(x, y):
    return QgsPointXY(X0 + x, Y0 + y)


def line(x1, y1, x2, y2):
    return QgsGeometry.fromPolylineXY([P(x1, y1), P(x2, y2)])


def memory_layer(uri, rows):
    """Memory layer from a URI and a list of ``(geometry, {field: value})``."""
    layer = QgsVectorLayer(uri, "tmp", "memory")
    feats = []
    for geom, attrs in rows:
        f = QgsFeature(layer.fields())
        f.setGeometry(geom)
        for k, v in attrs.items():
            f[k] = v
        feats.append(f)
    layer.dataProvider().addFeatures(feats)
    return layer


def write_gpkg_layer(layer, path, name):
    options = QgsVectorFileWriter.SaveVectorOptions()
    options.driverName = "GPKG"
    options.layerName = name
    actions = getattr(QgsVectorFileWriter, "ActionOnExistingFile", QgsVectorFileWriter)
    options.actionOnExistingFile = (
        actions.CreateOrOverwriteLayer if os.path.exists(path) else actions.CreateOrOverwriteFile
    )
    result = QgsVectorFileWriter.writeAsVectorFormatV3(
        layer, path, QgsCoordinateTransformContext(), options
    )
    no_error = getattr(getattr(QgsVectorFileWriter, "WriterError", QgsVectorFileWriter), "NoError")
    if result[0] != no_error:
        raise RuntimeError(f"could not write {name}: {result}")


# Roads: (TEST_ID, NATURE, LARGEUR, POS_SOL, geometry) -- expected radius from Eq. (1)
ROAD = "ROUTE À 1 CHAUSSÉE"
ROADS = [
    ("road_w8", ROAD, 8.0, 0, line(100, 100, 300, 100)),  # 8/2 + 1 = 5.0 m
    ("road_w12", "ROUTE À 2 CHAUSSÉES", 12.0, 0, line(100, 200, 300, 200)),  # 7.0 m
    ("road_w3", ROAD, 3.0, 0, line(100, 300, 300, 300)),  # < 5 m -> 2.5 m
    ("road_wnull", ROAD, None, 0, line(100, 400, 300, 400)),  # missing -> 2.5 m
    # a road split at a bridge over a selected underpass (crossing point at x = 200)
    ("road_before_bridge", ROAD, 8.0, 0, line(100, 500, 185, 500)),
    ("road_bridge", ROAD, 8.0, 1, line(185, 500, 215, 500)),
    ("road_after_bridge", ROAD, 8.0, 0, line(215, 500, 300, 500)),
    # a track through the same crossing area: not a road nature targeted by the structure
    ("track_at_crossing", "CHEMIN", None, 0, line(200, 470, 200, 530)),
    # a road passing under a railway bridge (crossing point of railway type at x = 600)
    ("road_under_rail_bridge", ROAD, 8.0, 0, line(600, 960, 600, 1080)),
]
EXPECTED_ROAD_RADIUS = {"road_w8": 5.0, "road_w12": 7.0, "road_w3": 2.5, "road_wnull": 2.5}

# Railways: (TEST_ID, NB_VOIES, geometry) -- expected radius from Eq. (2), 3.5 m for one track
RAILS = [
    ("rail_1", 1, line(100, 700, 300, 700)),  # 3.5 m
    ("rail_2", 2, line(100, 780, 300, 780)),  # 10.5 + 2.5 * (2 - 4) = 5.5 m
    ("rail_4", 4, line(100, 860, 300, 860)),  # 10.5 m
    ("rail_8", 8, line(100, 940, 300, 940)),  # 10.5 + 2.5 * 4 = 20.5 -> capped at 20 m
    ("rail_before_bridge", 2, line(500, 1020, 585, 1020)),
    ("rail_bridge", 2, line(585, 1020, 615, 1020)),
    ("rail_after_bridge", 2, line(615, 1020, 700, 1020)),
]
EXPECTED_RAIL_RADIUS = {"rail_1": 3.5, "rail_2": 5.5, "rail_4": 10.5, "rail_8": 20.0}

# Selected crossing structures, as produced by process_wildlife_crossing (10 m buffers)
CROSSINGS = [
    (P(200, 500), "Passage sous ILT", "route"),
    (P(600, 1020), "Passage sous ILT", "voie ferree"),
]


def run_lti(tmp):
    """Run the transport-infrastructure step on the synthetic inputs above."""
    base = os.path.join(tmp, "data", "BDTOPO_D088")
    os.makedirs(base)
    gpkg = os.path.join(base, "BDTOPO_D088.gpkg")
    extent = QgsGeometry.fromRect(QgsRectangle(X0, Y0, X0 + 1200, Y0 + 1200))
    write_gpkg_layer(
        memory_layer(
            f"Polygon?crs={CRS}&field=code_insee:string", [(extent, {"code_insee": "88"})]
        ),
        gpkg,
        "departement",
    )
    roads = memory_layer(
        f"LineString?crs={CRS}&field=test_id:string&field=nature:string&field=largeur:double"
        "&field=pos_sol:integer&field=fictif:string&field=acces_vl:string",
        [
            (
                g,
                {
                    "test_id": i,
                    "nature": n,
                    "largeur": w,
                    "pos_sol": ps,
                    "fictif": "NON",
                    "acces_vl": "LIBRE",
                },
            )
            for i, n, w, ps, g in ROADS
        ],
    )
    write_gpkg_layer(roads, gpkg, "troncon_de_route")
    rails = memory_layer(
        f"LineString?crs={CRS}&field=test_id:string&field=nature:string&field=nb_voies:integer"
        "&field=pos_sol:integer",
        [
            (g, {"test_id": i, "nature": "VOIE FERRÉE PRINCIPALE", "nb_voies": nv, "pos_sol": 0})
            for i, nv, g in RAILS
        ],
    )
    write_gpkg_layer(rails, gpkg, "troncon_de_voie_ferree")
    buffers = memory_layer(
        f"Polygon?crs={CRS}&field=OA_Franc_p:string&field=ILT_Type:string",
        [
            (QgsGeometry.fromPointXY(pt).buffer(10.0, 5), {"OA_Franc_p": fp, "ILT_Type": t})
            for pt, fp, t in CROSSINGS
        ],
    )
    ocs = memory_layer(f"Polygon?crs={CRS}&field=CODE_US:string", [])
    return dp.process_linear_transport_infrastructure(
        base_dir=os.path.join(tmp, "data"),
        output_dir=os.path.join(tmp, "out"),
        extent=extent,
        area_name_clean="synthetic",
        crs_ref=QgsCoordinateReferenceSystem(CRS),
        ocs_layer=ocs,
        orfeh_buffer_layer=buffers,
        save_outputs=False,
    )


def polygons_by_id(layer):
    idx = next(i for i, f in enumerate(layer.fields()) if f.name().upper() == "TEST_ID")
    return {f.attributes()[idx]: f.geometry() for f in layer.getFeatures()}


# --------------------------------------------------------------------------- tests
@unittest.skipUnless(HAVE_QGIS, "QGIS (PyQGIS, Processing, GDAL) is required")
class TransportInfrastructureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.polys = polygons_by_id(run_lti(cls.tmp.name))

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def half_width(self, test_id):
        """Half of the north-south extent of the buffer of a west-east segment."""
        bb = self.polys[test_id].boundingBox()
        return bb.height() / 2.0

    def test_road_buffer_follows_the_width_attribute(self):
        for test_id, radius in EXPECTED_ROAD_RADIUS.items():
            with self.subTest(test_id=test_id):
                self.assertAlmostEqual(self.half_width(test_id), radius, places=2)

    def test_railway_buffer_follows_the_number_of_tracks(self):
        for test_id, radius in EXPECTED_RAIL_RADIUS.items():
            with self.subTest(test_id=test_id):
                self.assertAlmostEqual(self.half_width(test_id), radius, places=2)

    def test_segments_over_a_selected_structure_are_removed(self):
        self.assertNotIn("road_bridge", self.polys)
        self.assertNotIn("rail_bridge", self.polys)

    def test_segments_outside_the_crossing_area_are_kept(self):
        for test_id in (
            "road_before_bridge",
            "road_after_bridge",
            "rail_before_bridge",
            "rail_after_bridge",
        ):
            with self.subTest(test_id=test_id):
                self.assertIn(test_id, self.polys)

    def test_only_the_infrastructure_type_of_the_structure_is_removed(self):
        # a track is not a road nature targeted by a road structure, and a road passing
        # under a railway bridge is not removed by the buffer of that railway structure
        self.assertIn("track_at_crossing", self.polys)
        self.assertIn("road_under_rail_bridge", self.polys)


# Scenario reconstruction ------------------------------------------------------------
FOREST, FIELD, ROAD_R, MAX_R = 1.0, 100.0, 500.0, 10000.0
ROAD_CLASS, OTHER_CLASS = 36, 1


def write_tif(path, array, gdal_type):
    rows, cols = array.shape
    ds = gdal.GetDriverByName("GTiff").Create(path, cols, rows, 1, gdal_type)
    ds.SetGeoTransform((X0, 5.0, 0.0, Y0 + rows * 5.0, 0.0, -5.0))
    srs = osr.SpatialReference()
    srs.ImportFromEPSG(2154)
    ds.SetProjection(srs.ExportToWkt())
    ds.GetRasterBand(1).WriteArray(array)
    ds = None


def reconstruct(friction, classes, tmp, targets=(ROAD_CLASS,)):
    fp, cp, op = (os.path.join(tmp, n) for n in ("f.tif", "c.tif", "o.tif"))
    write_tif(fp, friction.astype(np.float32), gdal.GDT_Float32)
    write_tif(cp, classes.astype(np.uint16), gdal.GDT_UInt16)
    rp.replace_obstacle_friction_by_local_interp(
        fp, cp, list(targets), op, nodata_value=0, window_size=11
    )
    ds = gdal.Open(op)
    out = ds.GetRasterBand(1).ReadAsArray()
    ds = None
    return out


@unittest.skipUnless(HAVE_QGIS, "QGIS (PyQGIS, Processing, GDAL) is required")
class ScenarioReconstructionTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()

    def tearDown(self):
        self.tmp.cleanup()

    def test_wide_road_takes_the_value_of_the_surrounding_land_cover(self):
        # a 7-pixel-wide road across a field: road pixels outnumber field pixels in most
        # windows, so they must be ignored for the road not to be rebuilt from itself
        friction = np.full((31, 31), FIELD)
        classes = np.full((31, 31), OTHER_CLASS)
        friction[12:19, :] = ROAD_R
        classes[12:19, :] = ROAD_CLASS
        out = reconstruct(friction, classes, self.tmp.name)
        self.assertTrue(np.all(out[12:19, :] == FIELD))
        self.assertTrue(np.all(out[:12, :] == FIELD))  # other pixels unchanged

    def test_majority_class_of_the_window_wins(self):
        # vertical road between a forest (8 columns on the west) and a field (east)
        friction = np.full((21, 21), FIELD)
        classes = np.full((21, 21), OTHER_CLASS)
        friction[:, :8] = FOREST
        friction[:, 10] = ROAD_R
        classes[:, 10] = ROAD_CLASS
        out = reconstruct(friction, classes, self.tmp.name)
        # window columns 5-15 without the road column: 3 forest columns (5-7) vs 7 field
        self.assertTrue(np.all(out[:, 10] == FIELD))

    def test_ties_go_to_the_lowest_value(self):
        friction = np.full((21, 21), FIELD)
        classes = np.full((21, 21), OTHER_CLASS)
        friction[:, :10] = FOREST
        friction[:, 10] = ROAD_R
        classes[:, 10] = ROAD_CLASS
        out = reconstruct(friction, classes, self.tmp.name)
        # 5 forest columns and 5 field columns in every window: tie -> lowest value
        self.assertTrue(np.all(out[:, 10] == FOREST))

    def test_maximum_resistance_neighbours_are_ignored(self):
        friction = np.full((21, 21), MAX_R)
        classes = np.full((21, 21), OTHER_CLASS)
        friction[10, 6] = 50.0  # one valid neighbour, in the window
        friction[10, 10] = ROAD_R
        classes[10, 10] = ROAD_CLASS
        out = reconstruct(friction, classes, self.tmp.name)
        self.assertEqual(out[10, 10], 50.0)

    def test_pixel_without_valid_neighbour_keeps_its_value(self):
        friction = np.full((21, 21), MAX_R)
        classes = np.full((21, 21), OTHER_CLASS)
        friction[10, 10] = ROAD_R
        classes[10, 10] = ROAD_CLASS
        out = reconstruct(friction, classes, self.tmp.name)
        self.assertEqual(out[10, 10], ROAD_R)


if __name__ == "__main__":
    unittest.main()
