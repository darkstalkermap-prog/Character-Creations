"""Import the character assets and catalogue from a Giantborn checkout."""
from pathlib import Path
import sys, shutil, json
from relaxed_idle import write_relaxed_idle
source = Path(sys.argv[1])
lab = Path(__file__).resolve().parents[1]/'testing-ground'
def copy(path):
    target=lab/path
    target.parent.mkdir(parents=True,exist_ok=True)
    shutil.copy2(source/path,target)
for directory in ['assets/giant','assets/people','assets/creatures','assets/shaders']:
    shutil.copytree(source/directory,lab/directory,dirs_exist_ok=True)
clips = Path('assets/giant/giant_clips.glb')
write_relaxed_idle(source/clips, lab/clips)
for path in ['scripts/progression/appearance.gd','scripts/presentation/giant_look.gd','scripts/presentation/giant_model.gd','scripts/presentation/person_model.gd','scripts/presentation/person_look.gd','tools/giant/part_import.gd','tools/giant/far_lods.gd','scenes/player/giant_model.tscn','scenes/people/person_model.tscn']:
    copy(path)
model=lab/'scripts/presentation/person_model.gd'
model.write_text(model.read_text(encoding='utf8').replace('CrowdRenderer.drop_caches()','pass # No crowd renderer in the single-character lab.'),encoding='utf8')
records={}
for category in ['appearance','people','npcs','enemies','titans','growth']:
    for path in sorted((source/'data'/category).glob('*.json')):
        record=json.loads(path.read_text(encoding='utf8'));records[record['id']]=record
(lab/'roster_records.json').write_text(json.dumps(records),encoding='utf8')
rows=[dict(id='giantborn-wanderer',name='Giantborn · The Wanderer',model='res://models/wanderer.glb',height=3.6576,speed=4,run_speed=7.5)]
def add(key,name,kind,h=1.8,w=3,r=6,**kw):
    rows.append(dict(id=key,name=name,kind=kind,height=h,speed=w,run_speed=r,**kw))
for k,d in records.items():
    if k.startswith('appearance_preset.'):
        add(k,'Giant · '+d['display_name'],'giant',3.6576,4,7.5,preset=k)
manifest=json.loads((source/'assets/people/manifest.json').read_text())
for role in manifest['roles']:
    for variant in manifest['roles'][role]['variants']:
        add('variant.'+variant,'Human · '+variant.replace('_',' ').title(),'person',body={'role':'person_role.'+role,'variant':variant})
for k,d in records.items():
    if not k.startswith(('npc.','enemy.')) or k.endswith('sparring_post'):continue
    args=[k,d['display_name'],'',d.get('height_m',1.8),max(.5,d.get('walk_speed_mps',3)),max(1,d.get('run_speed_mps',6))]
    body=d.get('body',{})
    if d.get('appearance'):
        args[2]='giant';add(*args,preset=d['appearance'])
    elif 'role' in body:
        args[2]='person';add(*args,body=body,mounted=k=='enemy.cavalry')
    else:
        args[2]='creature';family=body.get('creature',k.split('.')[-1])
        add(*args,family=family,variant=body.get('variant',family),outfit=body.get('outfit',''),palette=body.get('palette',{}))
add('horse','Horse','creature',1.8,4.8,9,family='horse',variant='horse')
add('horse.tacked','Horse · Saddled','creature',1.8,4.8,9,family='horse',variant='horse_tacked')
(lab/'characters.json').write_text(json.dumps({'characters':rows},indent=2)+'\n',encoding='utf8')
print(len(rows),'selectable entries')
