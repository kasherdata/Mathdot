import fs from 'node:fs';
import assert from 'node:assert/strict';
const [contents,overview,formal]=process.argv.slice(2).map(p=>fs.readFileSync(p,'utf8'));
const index=JSON.parse(fs.readFileSync(new URL('./catalog.json',import.meta.url)));
const decl=JSON.parse(fs.readFileSync(new URL('./lean-declarations.json',import.meta.url)));
const fam=[...contents.matchAll(/\*\*(\d{3})\.\s+(.+?)\.\*\*/g)];
const categories={};let cat;
for(const line of overview.split('\n')){let m=line.match(/^\\cataloguesection\{([^}]+)\}\{\d+\}/);if(m)cat=m[1];m=line.match(/^\\resultentry\{(\d{3})\}/);if(m)categories[m[1]]=cat;}
const listed=new Set([...formal.matchAll(/^    id: \.\.\/(preprints\/.+?\.pdf)$/gm)].map(m=>m[1]));
const declarations=[...formal.matchAll(/^    - comparator_config: (.+)\n      declaration: (.+)\n      file: (.+)$/gm)].map(m=>['lean/'+m[1],m[2],'lean/'+m[3]]);
assert.equal(fam.length,382);assert.equal(index.families.length,382);assert.equal(new Set(fam.map(m=>m[1])).size,382);let all=[];
for(let i=0;i<fam.length;i++){let m=fam[i],item=index.families[i],block=contents.slice(m.index,i+1<fam.length?fam[i+1].index:undefined);assert.equal(item.family_id,m[1]);assert.equal(item.title,m[2]);assert.equal(item.category,categories[m[1]]);let papers=[...block.matchAll(/&emsp;\[(.+?)\]\((preprints\/.+?\.pdf)\)/g)];assert.equal(item.papers.length,papers.length);for(let k=0;k<papers.length;k++){assert.equal(item.papers[k].path,papers[k][2]);assert.equal(item.papers[k].title,papers[k][1]);assert.equal(item.papers[k].publisher_formalization_source,listed.has(papers[k][2]));all.push(papers[k][2]);}}
assert.equal(all.length,764);assert.equal(new Set(all).size,764);assert.equal(listed.size,212);assert.equal(decl.length,310);assert.deepEqual(decl.map(x=>[x.config,x.declaration,x.file]),declarations);console.log('PASS exact metadata coverage: 382 families, 764 manuscripts, 310 declaration records');
