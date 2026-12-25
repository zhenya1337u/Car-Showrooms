import base64, json, pathlib, re, shutil, sys
root=pathlib.Path(sys.argv[1]).resolve();out=pathlib.Path(sys.argv[2]).resolve()
if out.exists():raise SystemExit('output must be new')
out.mkdir(parents=True)
for path in ('index.html','README.md','.nojekyll'):
 shutil.copy2(root/path,out/path)
shutil.copytree(root/'covers',out/'covers')
loader=(root/'tools/resilient-loader.js').read_text()
chunk_size=768*1024
def chunks(dir_,kind,entry,files):
 dest=dir_/'parts';dest.mkdir()
 manifest={'kind':kind,'entry':entry,'files':[]}
 for n,(name,mime,data) in enumerate(files):
  parts=[]
  for i,start in enumerate(range(0,len(data),chunk_size)):
   part=data[start:start+chunk_size];p=f'{n:02d}-{i:03d}.bin';(dest/p).write_bytes(part)
   parts.append({'url':'./parts/'+p,'size':len(part)})
  manifest['files'].append({'name':name,'mime':mime,'size':len(data),'parts':parts})
 (dir_/'manifest.json').write_text(json.dumps(manifest,separators=(',',':')))
 (dir_/'resilient-loader.js').write_text(loader)
 print(kind,len(files),'assets',sum(len(f['parts']) for f in manifest['files']),'parts')
# Extract only the existing embedded resources; no third-party downloads.
p=out/'porsche';p.mkdir();shutil.copy2(root/'porsche/credits.txt',p/'credits.txt')
html=(root/'porsche/index.html').read_text()
block=re.search(r'<script>window\.__files=\{\};function put\(k,t,b\).*?</script>',html,flags=re.S)
if not block:raise ValueError('missing Porsche asset block')
files=[(json.loads(n),m,base64.b64decode(b,validate=True)) for n,m,b in re.findall(r'put\(("[^"\n]+"),"([^"]+)","([A-Za-z0-9+/=]+)"\);',block.group())]
if len(files)!=27:raise ValueError(f'Porsche asset count {len(files)}')
html=html[:block.start()]+html[block.end():]
mod=re.search(r'<script type="module">(.*?)</script>',html,flags=re.S)
if not mod:raise ValueError('missing Porsche application bundle')
(p/'showroom.js').write_text(mod.group(1))
html=html[:mod.start()]+'<script type="module" src="./resilient-loader.js"></script>'+html[mod.end():]
(p/'index.html').write_text(html)
chunks(p,'porsche','./showroom.js',files)
# Jesko uses the same asset map as its existing standalone build.
j=out/'jesko';shutil.copytree(root/'jesko',j)
html=(j/'index.html').read_text()
mod=re.search(r'<script type="module"[^>]+src="([^"]+)"[^>]*></script>',html)
if not mod:raise ValueError('missing Jesko application bundle')
entry=mod.group(1)
html=html[:mod.start()]+'<script type="module" src="./resilient-loader.js"></script>'+html[mod.end():]
(j/'index.html').write_text(html)
paths=[('assets/absolut.glb','model/gltf-binary'),('assets/forest.webp','image/webp'),('assets/winter.hdr','application/octet-stream'),('assets/cement.webp','image/webp'),('assets/cement-n.webp','image/webp'),('assets/v8.mp3','audio/mpeg'),('crest.svg','image/svg+xml')]
chunks(j,'jesko',entry,[(name,mime,(j/name).read_bytes()) for name,mime in paths])
print('All assets extracted successfully.')
