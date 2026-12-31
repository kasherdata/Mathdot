const {chromium}=require('playwright'),http=require('http'),fs=require('fs'),path=require('path');
module.exports=async f=>{const s=http.createServer((q,r)=>{const p=path.join(__dirname,decodeURI(q.url.split('?')[0]));fs.readFile(p,(e,d)=>{if(e){r.writeHead(404);return r.end();}r.writeHead(200,{'content-type':p.endsWith('js')?'text/javascript':p.endsWith('html')?'text/html':'application/octet-stream'});r.end(d);});}).listen(0);
const b=await chromium.launch({args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']});const g=await b.newPage();g.on('console',m=>{const t=m.text();if(!/GPU stall|GL Driver/.test(t))console.log(t.slice(0,300))});g.on('pageerror',e=>console.log('ERR',e.message));
await g.goto(`http://localhost:${s.address().port}/zone.html`);await g.waitForFunction('window.ready',null,{timeout:90000});
const shot=async(o,name)=>{const i=await g.evaluate(async o=>{const i=await ({tris:draw(o)});const c=document.querySelector('canvas');i.d=c.toDataURL('image/png');return i;},o);fs.writeFileSync(name,Buffer.from(i.d.split(',')[1],'base64'));return i.tris;};
try{await f(g,shot,b);}finally{await b.close();s.close();}};
