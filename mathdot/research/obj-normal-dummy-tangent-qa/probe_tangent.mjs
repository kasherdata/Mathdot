// Separate OBJ no-UV dummy tangent diagnostic; models float operations, no actual importer.
const F=Math.fround;
const cross=(a,b)=>[F(F(a[1]*b[2])-F(a[2]*b[1])),F(F(a[2]*b[0])-F(a[0]*b[2])),F(F(a[0]*b[1])-F(a[1]*b[0]))];
const sq=v=>F(F(F(v[0]*v[0])+F(v[1]*v[1]))+F(v[2]*v[2]));
function normalize(v){if(!v.every(Number.isFinite))return [0,0,0];let s=sq(v);return s===0?[0,0,0]:v.map(x=>F(x/F(Math.sqrt(s))));}
function wide(v){if(!v.every(Number.isFinite))return null;let l=Math.sqrt(v.reduce((s,x)=>s+x*x,0));return l===0?null:v.map(x=>F(x/l));}
function perm(v){return [v[2],-v[0],v[1]];}
function least(v){let i=0;for(let j=1;j<3;j++)if(Math.abs(v[j])<Math.abs(v[i]))i=j;let a=[0,0,0];a[i]=1;return normalize(cross(v,a));}
function engine_helper(v){let i=Math.abs(v[0])<=Math.abs(v[1])&&Math.abs(v[0])<=Math.abs(v[2])?0:1;let a=[0,0,0];a[i]=1;return normalize(cross(v,a));}
const norm=v=>Math.hypot(...v), dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0);
function residual(n,t){return Math.max(Math.abs(norm(n)-1),Math.abs(norm(t)-1),Math.abs(dot(n,t)));}
function rng(seed){return ()=>{seed^=seed<<13;seed^=seed>>>17;seed^=seed<<5;return (seed>>>0)/4294967296;};}
const T=4e-7, results=[];
for(const seed of [0x912819,0xD93124]){
 const r=rng(seed);
 for(const family of ['ordinary_unit','near_permutation_eigenvector','near_engine_helper_axis','nonunit_extreme','invalid']){
  let s={seed,family,n:0,legacy_bad:0,wide_permutation_bad:0,engine_helper_bad:0,least_bad:0,explicit_refusal:0,legacy_preserved:0,repair_required:0,min_cross:1,min_helper_cross:1,max_legacy:0,max_wide_permutation:0,max_engine_helper:0,max_least:0};
  for(let i=0;i<2048;i++){
   let a;const h=2**(-5-Math.floor(r()*25)), sign=r()<.5?-1:1;
   if(family==='ordinary_unit')a=[r()*2-1,r()*2-1,r()*2-1];
   else if(family==='near_permutation_eigenvector')a=[sign,sign+h,-sign];
   else if(family==='near_engine_helper_axis')a=[h,sign,0];
   else if(family==='nonunit_extreme')a=[r()*2-1,r()*2-1,r()*2-1];
   else a=i%2?[0,0,0]:[Infinity,0,0];
   if(family!=='invalid'){const m=norm(a);a=a.map(x=>x/m);if(family==='nonunit_extreme'){const e=(i%2?1:-1)*(70+Math.floor(r()*60));a=a.map(x=>x*2**e);}}a=a.map(F);
   const n=wide(a);s.n++;
   if(!n){s.explicit_refusal++;continue;}
   const old=normalize(cross(perm(a),normalize(a))), wp=normalize(cross(perm(n),n)), hp=engine_helper(n), lp=least(n);
   for(const [key,z] of [['legacy',old],['wide_permutation',wp],['engine_helper',hp],['least',lp]]){
    // For raw legacy, compare to true unit direction to isolate the tangent defect.
    const e=residual(n,z);if(!Number.isFinite(e)||e>T)s[key+'_bad']++;s['max_'+key]=Math.max(s['max_'+key],e);
   }
   // Source stores raw imported normal. Explicit QA only: preserve existing output if raw normal and tangent are both good.
   if(residual(a,old)<=T)s.legacy_preserved++;else s.repair_required++;
   const axis=[0,0,0];let idx=0;for(let j=1;j<3;j++)if(Math.abs(n[j])<Math.abs(n[idx]))idx=j;axis[idx]=1;
   s.min_cross=Math.min(s.min_cross,norm(cross(n,axis)));
   const ha=[0,0,0];ha[Math.abs(n[0])<=Math.abs(n[1])&&Math.abs(n[0])<=Math.abs(n[2])?0:1]=1;
   s.min_helper_cross=Math.min(s.min_helper_cross,norm(cross(n,ha)));
  }
  results.push(s);
 }
}
console.log(JSON.stringify({tolerance:T,results},null,2));