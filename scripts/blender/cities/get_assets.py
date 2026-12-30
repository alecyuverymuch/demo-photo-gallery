"""Fetch the Poly Haven (CC0) scans, props, interiors and skies the city scenes use.

export CITY_ASSETS=<empty folder>
python scripts/blender/cities/get_assets.py
blender -b --python scripts/blender/cities/products.py     # product shots for the billboards
node scripts/blender/cities/signs.mjs                      # billboards, shop signs, rooms behind windows
blender -b --python scripts/blender/cities/jiufen.py -- <out dir> 2304 40
python scripts/plates.py --cities <out dir> public/plates/cities
"""
import json,os,urllib.request,concurrent.futures as cf
os.chdir(os.environ['CITY_ASSETS'])
def get(u): return urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'asset-fetch/1.0'}),timeout=60).read()
def save(u,p):
    if os.path.exists(p): return
    os.makedirs(os.path.dirname(p),exist_ok=True); d=get(u); open(p,'wb').write(d)
TEX='asphalt_02 clean_asphalt concrete_pavers_02 concrete_pavement large_red_bricks brown_brick_02 brick_wall_006 concrete_wall_006 large_sandstone_blocks_01 concrete_tile_facade japanese_cedar_planks weathered_plank_siding green_rough_planks dark_wooden_planks grey_roof_tiles bitumen castle_brick_02_white concrete_moss corrugated_iron_02 concrete_wall_003 damaged_plaster rustic_stone_wall beige_wall_001 clay_plaster bark_platanus wood_peeling_paint_weathered concrete_floor_worn_001 rusty_painted_metal floor_pattern_02 blue_plaster_weathered japanese_sycamore'.split()
MOD='exterior_aircon_unit outdoor_table_chair_set_01 shrub_01 shrub_02 shrub_03 shrub_04 potted_plant_01 potted_plant_02 potted_plant_04 planter_box_01 metal_trash_can trashbag fire_hydrant water_manhole_cover utility_box_01 power_box_01 modular_fire_escape modular_electric_cables fern_02 standing_chalkboard_01 wicker_basket_01 plastic_crate_01 wooden_crate_01 cardboard_box_01 wooden_stool_01 digital_wrist_watch boombox round_spectacles croissant Camera_01 mid_century_lounge_chair Ukulele_01 tea_set_01 gamepad pocket_watch carrot_cake modular_urban_apartments_facade security_camera_01 industrial_wall_lamp'.split()
HDR='comfy_cafe decor_shop bush_restaurant cinema_lobby hotel_room entrance_hall colorful_studio lebombo'.split()
def t(k):
    f=json.loads(get('https://api.polyhaven.com/files/'+k))
    for m,n in (('Diffuse','d'),('nor_gl','n'),('Rough','r')):
        if m in f: save(f[m]['2k' if n!='r' else '1k']['jpg']['url'],f'tex/{k}_{n}.jpg')
def m(k):
    f=json.loads(get('https://api.polyhaven.com/files/'+k))['gltf']['1k']['gltf']; save(f['url'],f'mod/{k}/{k}.gltf')
    for p,q in f['include'].items():
        assert '..' not in p and not p.startswith('/'); save(q['url'],f'mod/{k}/{p}')
def h(k):
    f=json.loads(get('https://api.polyhaven.com/files/'+k)); save(f['tonemapped']['url'],f'hdr/{k}.jpg')
SKY='kloofendal_48d_partly_cloudy_puresky belfast_sunset_puresky kloofendal_misty_morning_puresky qwantani_night_puresky'.split()
def s(k): save(json.loads(get('https://api.polyhaven.com/files/'+k))['hdri']['2k']['hdr']['url'],f'hdr/{k}.hdr')
def run(a):
    try: a[0](a[1])
    except Exception as e: return a[1],str(e)
with cf.ThreadPoolExecutor(10) as p:
    for r in p.map(run,[(t,k) for k in TEX]+[(m,k) for k in MOD]+[(h,k) for k in HDR]+[(s,k) for k in SKY]):
        if r: print(r)
