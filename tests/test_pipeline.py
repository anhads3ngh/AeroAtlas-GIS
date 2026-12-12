import csv, json, sqlite3
import geopandas as gpd
import pytest
from pyproj import Transformer
from shapely.geometry import Point
from pipeline import generate, run, validate_observation, CRS, ORIGIN

@pytest.fixture(scope='module')
def built(tmp_path_factory):
    p=tmp_path_factory.mktemp('aeroatlas'); generate(p); summary,features=run(p); return p,summary,features

def test_counts(built):
    _,s,f=built; assert (s['features'],s['assets'],s['verified'],s['review'],s['invalid'])==(70,60,56,4,3); assert len(f)==70

def test_geopackage_layers(built):
    p,_,_=built; db=p/'outputs'/'airport.gpkg'
    for layer,n in [('pavement',3),('building',4),('path',3),('asset',60)]:
        g=gpd.read_file(db,layer=layer); assert len(g)==n; assert g.crs.to_epsg()==32612; assert g.geometry.is_valid.all()

def test_geojson(built):
    p,_,_=built; fc=json.loads((p/'outputs'/'airport.geojson').read_text()); assert len(fc['features'])==70
    point=next(f['geometry']['coordinates'] for f in fc['features'] if f['geometry']['type']=='Point'); assert -180<point[0]<180 and -90<point[1]<90

def test_audit_table(built):
    p,_,_=built
    with sqlite3.connect(p/'outputs'/'airport.gpkg') as db:
        assert db.execute('SELECT COUNT(*) FROM survey_qa').fetchone()[0]==63
        assert db.execute("SELECT COUNT(*) FROM survey_qa WHERE status='INVALID'").fetchone()[0]==3

def test_qa_reasons(built):
    p,_,_=built
    with (p/'outputs'/'survey_qa.csv').open() as f: rows=list(csv.DictReader(f))
    assert {r['reason'] for r in rows if r['status']=='INVALID'}=={'Invalid coordinate or accuracy','Unknown asset ID','Duplicate observation'}
    assert sum(r['reason']=='Offset exceeds 2 m' for r in rows)==3
    assert sum(r['reason']=='Reported accuracy exceeds 1 m' for r in rows)==1

def test_unique_asset_ids(built):
    _,_,f=built; assert len({x['asset_id'] for x in f})==70

def test_repeatable(tmp_path):
    generate(tmp_path); a,_=run(tmp_path); b,_=run(tmp_path); assert a==b

@pytest.mark.parametrize('coords,accuracy,expected', [((0,0),.2,'VERIFIED'),((4,3),.2,'REVIEW'),((0,0),3,'REVIEW'),((0,0),-1,'INVALID'),((0,0),float('nan'),'INVALID')])
def test_thresholds(coords,accuracy,expected):
    x,y=ORIGIN; to_geo=Transformer.from_crs(CRS,'EPSG:4326',always_xy=True); lon,lat=to_geo.transform(x+coords[0],y+coords[1]); back=Transformer.from_crs('EPSG:4326',CRS,always_xy=True)
    result=validate_observation({'asset_id':'A','longitude':lon,'latitude':lat,'accuracy_m':accuracy},{'A':Point(x,y)},set(),back)
    assert result[0]==expected
