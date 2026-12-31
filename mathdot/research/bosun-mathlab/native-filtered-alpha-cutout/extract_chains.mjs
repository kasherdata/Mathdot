// Exact sibling source extraction; no fit/oracle changes.
import {readFileSync} from 'node:fs';
const src=readFileSync(new URL('../filtered_alpha_mip_witness.mjs',import.meta.url),'utf8');
const final='console.log(JSON.stringify([run(),run(0x8f3c12a7)],null,2));';
if(!src.includes(final))throw Error("Unexpected pinned source");
const original=new Function(src.replace(final,'return run();'))();
let s=src.replace('let out={seed,controls:', 'let nativeChains={}; let out={seed,controls:');
s=s.replace('records=[];if(name===','records=[];nativeChains[name]={base:base.flat().map(x=>Math.round(x*255).toString(16).padStart(2,"0")).join(""),box:[],center:[],filtered:[]};if(name===');
s=s.replace('for(let [k,m] of Object.entries(meth)){let c=oracle(m.a)', 'for(let [k,m] of Object.entries(meth)){nativeChains[name][k].push(m.a.flat().map(x=>Math.round(x*255).toString(16).padStart(2,"0")).join(""));let c=oracle(m.a)');
s=s.replace('out.trainEvals=trainEvals;','out.nativeChains=nativeChains;out.trainEvals=trainEvals;');
const extracted=new Function(s.replace(final,'return run();'))(),chains=extracted.nativeChains;delete extracted.nativeChains;
if(JSON.stringify(original)!==JSON.stringify(extracted))throw Error("Extraction altered metrics");
console.log(JSON.stringify({source_commit:"be7b4d06259b836af7a91a2833966f6c601be9fb",source_blob:"c797b38168d4f542e4836fc45ab1718b887330b9",seed:extracted.seed,width:64,threshold:.5,chains}));
