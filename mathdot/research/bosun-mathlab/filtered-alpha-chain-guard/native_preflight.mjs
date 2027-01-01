// Independent predeclared native sample grid CPU witness. No reselection.
import {readFileSync} from 'node:fs';
const read=p=>JSON.parse(readFileSync(new URL(p,import.meta.url),'utf8'));
const text=readFileSync(new URL('selector.mjs',import.meta.url),'utf8');
const start=text.indexOf('const METHODS='),end=text.indexOf('const strict=run(manifests,original);');
if(start<0||end<=start)throw Error('unexpected exact selector source');
const code=text.slice(start,end);
const extra=`function nativeGridPreflight(manifests,original,lockedRows){BUDGET=BUDGETS.find(b=>b.name==="B");let g={name:"native_predeclared_137_center",n:137,offset:[.5,.5],phases:[[.19/64,-.31/64],[-.43/64,.27/64],[.33/64,.47/64]]};let rows=[];for(let j=0;j<manifests.length;j++)for(let name of AUTHORED){let prior=lockedRows.find(r=>r.seed===manifests[j].seed&&r.name===name);let path=prior.fails.length?[0,0,0,0,0]:prior.locked.map(x=>METHODS.indexOf(x));let c=chainChecks(fixture(manifests[j].chains[name],g),path,original[j].masks[name]);rows.push({seed:manifests[j].seed,name,path:path.map(x=>METHODS[x]),fails:c.fail,stats:summarizeChain(c),maxRegression:worstDeltas(c)})}return rows}`;
const result=new Function('manifests','original','lockedRows',code+extra+'return nativeGridPreflight(manifests,original,lockedRows)')([read('../native-filtered-alpha-cutout/chains.json'),read('chains_seed2.json')],read('../native-filtered-alpha-cutout/reproduced_results.json'),read('result.json').lockedResults);
console.log(JSON.stringify(result,null,2));
