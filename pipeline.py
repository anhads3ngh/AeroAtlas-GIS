"""Reproducible fictional airport CAD-to-GIS pipeline. No real airport data."""
from pathlib import Path
import csv, json, math, sqlite3, random
import ezdxf
import geopandas as gpd
from shapely.geometry import Point, LineString, Polygon
from pyproj import Transformer

ROOT = Path(__file__).parent
CRS = 'EPSG:32612'
ORIGIN = (500000, 2500000)
LAYERS = {'PAVEMENT':'polygon', 'BUILDING':'polygon', 'PATH':'line', 'ASSET':'point'}

def write_csv(path, rows, fields):
    with path.open('w', newline='', encoding='utf-8') as f:
        w=csv.DictWriter(f, fieldnames=fields); w.writeheader(); w.writerows(rows)

def generate(root=ROOT):
    data=root/'data'; data.mkdir(parents=True, exist_ok=True)
    doc=ezdxf.new('R2010'); doc.units=6; model=doc.modelspace()
    for layer in LAYERS: doc.layers.new(layer)
    attrs=[]; surveys=[]; rng=random.Random(27)
    def add(layer, ident, pts, category):
        if layer=='ASSET': ent=model.add_point(pts[0], dxfattribs={'layer':layer})
        else: ent=model.add_lwpolyline(pts, close=LAYERS[layer]=='polygon', dxfattribs={'layer':layer})
        attrs.append({'handle':ent.dxf.handle,'asset_id':ident,'category':category,'source_revision':'R1'})
    add('PAVEMENT','P-01',[(60,190),(940,190),(940,230),(60,230)],'Runway schematic')
    add('PAVEMENT','P-02',[(130,255),(870,255),(870,273),(130,273)],'Taxiway schematic')
    add('PAVEMENT','P-03',[(330,310),(670,310),(670,410),(330,410)],'Apron schematic')
    for i in range(4):
        x=355+i*80; add('BUILDING',f'B-{i+1:02}',[(x,425),(x+58,425),(x+58,475),(x,475)],'Building')
    for i in range(3):
        x=350+i*150; add('PATH',f'L-{i+1:02}',[(x,273),(x,310)],'Connector')
    transform=Transformer.from_crs(CRS,'EPSG:4326',always_xy=True)
    for i in range(60):
        x=100+(i%20)*40; y=120+(i//20)*190; aid=f'A-{i+1:03}'
        add('ASSET',aid,[(x,y)],['Marker','Sign','Inspection point'][i%3])
        dx,dy=(4.0,3.0) if i in (4,19,44) else (rng.uniform(-.5,.5),rng.uniform(-.5,.5))
        lon,lat=transform.transform(ORIGIN[0]+x+dx,ORIGIN[1]+y+dy)
        surveys.append({'asset_id':aid,'longitude':f'{lon:.9f}','latitude':f'{lat:.9f}','accuracy_m':0.2 if i!=51 else 3.0})
    surveys += [dict(surveys[0]),{'asset_id':'UNKNOWN','longitude':0,'latitude':0,'accuracy_m':.2},{'asset_id':'A-003','longitude':'bad','latitude':0,'accuracy_m':.2}]
    doc.saveas(data/'fictional_as_built.dxf')
    write_csv(data/'asset_register.csv',attrs,['handle','asset_id','category','source_revision'])
    write_csv(data/'gnss_observations.csv',surveys,['asset_id','longitude','latitude','accuracy_m'])
    (data/'crs.json').write_text(json.dumps({'crs':CRS,'origin_m':ORIGIN,'note':'Synthetic local metre coordinates; arbitrary projected origin, not an actual airport.'},indent=2))

def validate_observation(row, assets, seen, transformer):
    aid=row['asset_id']
    try:
        lon,lat,acc=map(float,[row['longitude'],row['latitude'],row['accuracy_m']])
        if not all(map(math.isfinite,[lon,lat,acc])) or not (-180<=lon<=180 and -90<=lat<=90 and acc>=0): raise ValueError()
    except (ValueError,TypeError): return 'INVALID',None,'Invalid coordinate or accuracy'
    if aid not in assets: return 'INVALID',None,'Unknown asset ID'
    if aid in seen: return 'INVALID',None,'Duplicate observation'
    seen.add(aid)
    x,y=transformer.transform(lon,lat)
    error=assets[aid].distance(Point(x,y))
    if not math.isfinite(error): return 'INVALID',None,'Projection failed'
    if acc>1: return 'REVIEW',round(error,3),'Reported accuracy exceeds 1 m'
    if error>2: return 'REVIEW',round(error,3),'Offset exceeds 2 m'
    return 'VERIFIED',round(error,3),'Within demo thresholds'

def run(root=ROOT):
    data=root/'data'; out=root/'outputs'; out.mkdir(exist_ok=True)
    meta=json.loads((data/'crs.json').read_text()); ox,oy=meta['origin_m']; crs=meta['crs']
    with (data/'asset_register.csv').open() as f: register={r['handle']:r for r in csv.DictReader(f)}
    doc=ezdxf.readfile(data/'fictional_as_built.dxf'); groups={k:[] for k in LAYERS}; ids=set()
    for ent in doc.modelspace():
        layer=ent.dxf.layer
        if layer not in LAYERS: continue
        attr=register[ent.dxf.handle]; aid=attr['asset_id']
        if aid in ids: raise ValueError('Duplicate CAD asset ID: '+aid)
        ids.add(aid)
        if layer=='ASSET':
            p=ent.dxf.location; geom=Point(p.x+ox,p.y+oy)
        else:
            pts=[(x+ox,y+oy) for x,y in ent.get_points('xy')]
            geom=Polygon(pts) if LAYERS[layer]=='polygon' else LineString(pts)
        if geom.is_empty or not geom.is_valid: raise ValueError('Invalid CAD geometry: '+aid)
        groups[layer].append({**attr,'geometry':geom})
    asset_lookup={r['asset_id']:r['geometry'] for r in groups['ASSET']}; results=[]; seen=set(); status={}
    transform=Transformer.from_crs('EPSG:4326',crs,always_xy=True)
    with (data/'gnss_observations.csv').open() as f:
        for n,row in enumerate(csv.DictReader(f),2):
            state,offset,reason=validate_observation(row,asset_lookup,seen,transform)
            results.append({'row':n,**row,'status':state,'offset_m':offset,'reason':reason})
            if state!='INVALID': status[row['asset_id']]=(state,offset)
    for r in groups['ASSET']: r['status'],r['offset_m']=status.get(r['asset_id'],('UNSURVEYED',None))
    gpkg=out/'airport.gpkg'
    if gpkg.exists(): gpkg.unlink()
    features=[]; map_features=[]
    for layer,rows in groups.items():
        frame=gpd.GeoDataFrame(rows,crs=crs)
        frame.to_file(gpkg,layer=layer.lower(),driver='GPKG',index=False)
        features.extend(json.loads(frame.to_crs('EPSG:4326').to_json(drop_id=True))['features'])
        for r in rows:
            geom=r['geometry']; coords=list(geom.exterior.coords) if geom.geom_type=='Polygon' else list(geom.coords)
            map_features.append({**{k:v for k,v in r.items() if k!='geometry'},'layer':layer,'kind':geom.geom_type,'xy':[[x-ox,y-oy] for x,y in coords]})
    (out/'airport.geojson').write_text(json.dumps({'type':'FeatureCollection','features':features},indent=2))
    write_csv(out/'survey_qa.csv',results,['row','asset_id','longitude','latitude','accuracy_m','status','offset_m','reason'])
    summary={'features':len(features),'assets':len(asset_lookup),'verified':sum(r['status']=='VERIFIED' for r in results),'review':sum(r['status']=='REVIEW' for r in results),'invalid':sum(r['status']=='INVALID' for r in results),'crs':crs}
    (out/'summary.json').write_text(json.dumps(summary,indent=2))
    with sqlite3.connect(gpkg) as db:
        db.execute('CREATE TABLE survey_qa (source_row INTEGER PRIMARY KEY, asset_id TEXT, status TEXT NOT NULL, offset_m REAL, reason TEXT NOT NULL)')
        db.executemany('INSERT INTO survey_qa VALUES (?,?,?,?,?)',[(r['row'],r['asset_id'],r['status'],r['offset_m'],r['reason']) for r in results])
        db.execute('CREATE INDEX survey_asset_idx ON survey_qa(asset_id)')
    return summary,map_features

if __name__=='__main__':
    generate(); summary,features=run(); print(json.dumps(summary,indent=2))
    template=(ROOT/'demo'/'template.html').read_text()
    (ROOT/'demo'/'index.html').write_text(template.replace('__DATA__',json.dumps({'summary':summary,'features':features})))
