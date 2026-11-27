#!/usr/bin/env python3
"""ROADGUARD VN: review-first OSM candidate importer; no unverified driving alerts."""
import argparse,csv,datetime,json,math,pathlib,urllib.parse,urllib.request
ROOT=pathlib.Path(__file__).resolve().parents[1]
FIELDS=['id','kind','latitude','longitude','title','speedLimitKmh','directionDegrees','verified','updatedAt','sourceUrl','evidence','reviewedAt','reviewer','note','osmLastEdited']
# Only a rough pilot capture window around Cao Bang city, NOT an administrative boundary.
BBOX=(22.55,106.05,22.85,106.50)
QUERY='''[out:json][timeout:90];(
 node["highway"="speed_camera"]({s},{w},{n},{e});
 node["traffic_sign"]({s},{w},{n},{e});
 node["enforcement"]({s},{w},{n},{e});
 node["surveillance:type"="ALPR"]({s},{w},{n},{e});
);out meta;'''.format(s=BBOX[0],w=BBOX[1],n=BBOX[2],e=BBOX[3])
ENDPOINT='https://overpass.kumi.systems/api/interpreter'

def classify(t):
    cam=t.get('highway')=='speed_camera' or t.get('enforcement')=='maxspeed'
    if cam:return 'Camera tốc độ'
    if t.get('enforcement') in ('traffic_signals','red_light_camera'):return 'Camera đèn đỏ'
    sign=t.get('traffic_sign','').lower()
    if 'maxspeed' in sign or 'speed_limit' in sign:return 'Giới hạn tốc độ'
    if 'city_limit' in sign or 'zone:traffic' in t:return 'Khu dân cư'
    if 'overtaking' in sign:return 'Cấm vượt'
    if t.get('surveillance:type')=='ALPR':return 'Camera giám sát'
    return ''

def fetch(path, input_json=None):
    if input_json: payload=json.loads(pathlib.Path(input_json).read_text(encoding='utf-8'))
    else:
        req=urllib.request.Request(ENDPOINT,data=urllib.parse.urlencode({'data':QUERY}).encode(),headers={'User-Agent':'RoadGuardVN-personal-OSM-review/0.8 (noncommercial)'})
        with urllib.request.urlopen(req,timeout=120) as r:payload=json.load(r)
    rows=[]
    for el in payload.get('elements',[]):
        if el.get('type')!='node' or not isinstance(el.get('lat'),(int,float)) or not isinstance(el.get('lon'),(int,float)):continue
        tag=el.get('tags',{});kind=classify(tag)
        if not kind:continue
        speed=tag.get('maxspeed','')
        speed=speed if speed.isdigit() and 0<int(speed)<=200 else ''
        rows.append({'id':f"osm-node-{el['id']}",'kind':kind,'latitude':str(el['lat']),'longitude':str(el['lon']),
        'title':tag.get('name') or f'{kind} (OSM #{el["id"]})','speedLimitKmh':speed,'directionDegrees':'',
        'verified':'false','updatedAt':'','sourceUrl':f'https://www.openstreetmap.org/node/{el["id"]}',
        'evidence':'','reviewedAt':'','reviewer':'','note':'ỨNG VIÊN OSM: phải xác minh camera thực tế, hướng đường và hiệu lực trước khi duyệt',
        'osmLastEdited':el.get('timestamp','')})
    rows.sort(key=lambda x:x['id']);path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('w',newline='',encoding='utf-8-sig') as f:
        w=csv.DictWriter(f,fieldnames=FIELDS);w.writeheader();w.writerows(rows)
    return len(rows)

def export(review,out):
    rows=list(csv.DictReader(open(review,newline='',encoding='utf-8-sig')))
    alerts=[];rejected=[]
    kinds={'Camera tốc độ','Camera đèn đỏ','Camera giám sát','Giới hạn tốc độ','Khu dân cư','Cấm vượt','Trạm thu phí'}
    for row in rows:
        if row.get('verified','').strip().lower() not in ('true','yes','1'):continue
        try:
            lat=float(row['latitude']);lon=float(row['longitude']);direction=float(row['directionDegrees'])
            assert math.isfinite(lat) and 22<=lat<=24 and math.isfinite(lon) and 105<=lon<=108
            assert math.isfinite(direction) and 0<=direction<360
            assert row['kind'] in kinds and row['title'].strip() and row['id'].strip()
            assert row['sourceUrl'].startswith('https://') and row['evidence'].strip() and row['reviewer'].strip() and row['reviewedAt'].strip()
            speed=int(row['speedLimitKmh']) if row['speedLimitKmh'].strip() else None
            assert speed is None or 1<=speed<=200
            assert row['kind']!='Giới hạn tốc độ' or speed is not None
            assert row['id'] not in {x['id'] for x in alerts}
        except (ValueError,KeyError,AssertionError) as ex:
            rejected.append((row.get('id','?'),str(ex) or 'Missing or invalid review fields'));continue
        alerts.append(dict(id=row['id'],kind=row['kind'],latitude=lat,longitude=lon,title=row['title'].strip(),speedLimitKmh=speed,directionDegrees=direction,verified=True,updatedAt=row['reviewedAt']))
    out.parent.mkdir(parents=True,exist_ok=True)
    obj={'version':'caobang-reviewed-'+datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%d'),'source':'ROADGUARD VN - reviewed candidates (OSM ODbL + manually supplied evidence)','verifiedAt':datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%d'),'hazards':alerts}
    out.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(f'Exported {len(alerts)} verified alerts; rejected {len(rejected)} invalid review rows')
    for id,reason in rejected:print('REJECT',id,reason)
    if rejected:raise SystemExit(2)

def main():
    p=argparse.ArgumentParser();sub=p.add_subparsers(dest='cmd',required=True)
    f=sub.add_parser('fetch');f.add_argument('--output',default=str(ROOT/'data/osm_candidates.csv'));f.add_argument('--input-json',help='offline test fixture')
    e=sub.add_parser('export');e.add_argument('--review',default=str(ROOT/'data/reviewed.csv'));e.add_argument('--output',default=str(ROOT/'data/hazards.json'))
    a=p.parse_args()
    if a.cmd=='fetch':print('Candidates:',fetch(pathlib.Path(a.output),a.input_json))
    else:export(pathlib.Path(a.review),pathlib.Path(a.output))
if __name__=='__main__':main()
