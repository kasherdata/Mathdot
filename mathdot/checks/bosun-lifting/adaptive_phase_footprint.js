// SPDX-License-Identifier: MIT
// Original synthetic adaptive periodic phase-footprint follow-up. Run: node adaptive_phase_footprint.js
// No engine code or private data; composite quadrature is a numerical reference, not an exact oracle.
const results = (function(){

function rng(seed){return()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296}}
const X=[-.9602898564975363,-.7966664774136267,-.525532409916329,-.1834346424956498,.1834346424956498,.525532409916329,.7966664774136267,.9602898564975363];
const W=[.1012285362903763,.2223810344533745,.3137066458778873,.362683783378362,.362683783378362,.3137066458778873,.2223810344533745,.1012285362903763];
function q(p,u,v){return p[0]+p[1]*u+p[2]*v+(p[3]*u*u+2*p[4]*u*v+p[5]*v*v)/2}
function ref(p,k){let s=0;for(let j=0;j<k;j++)for(let i=0;i<k;i++)for(let a=0;a<8;a++)for(let b=0;b<8;b++){let u=(i+(1+X[a])/2)/k-.5,v=(j+(1+X[b])/2)/k-.5;s+=W[a]*W[b]*Math.cos(q(p,u,v))}return s/(4*k*k)}
function sinc(x){return Math.abs(x)<1e-5?1-x*x/6:Math.sin(x)/x}
function approx(p,n){let s=0;for(let j=0;j<n;j++)for(let i=0;i<n;i++){let u=(i+.5)/n-.5,v=(j+.5)/n-.5;let gu=p[1]+p[3]*u+p[4]*v,gv=p[2]+p[4]*u+p[5]*v;s+=Math.cos(q(p,u,v))*sinc(gu/(2*n))*sinc(gv/(2*n))}return s/(n*n)}
function mid(p,n){let s=0;for(let j=0;j<n;j++)for(let i=0;i<n;i++)s+=Math.cos(q(p,(i+.5)/n-.5,(j+.5)/n-.5));return s/(n*n)}
function test(seed){let r=rng(seed),worstRef=0,violations=0,rows=[];for(let curvature of [0,.8,4,16,48]){let errs=[0,0,0],maxErr=0,extra=0,ns={};for(let t=0;t<100;t++){let p=[6.283*r(),(r()-.5)*220,(r()-.5)*220,(2*r()-1)*curvature,(2*r()-1)*curvature,(2*r()-1)*curvature],B=(Math.abs(p[3])+Math.abs(p[5]))/24+Math.abs(p[4])/16,n=1;while(B/n**2>.02)n*=2;let a=ref(p,8),b=ref(p,12);worstRef=Math.max(worstRef,Math.abs(a-b));let ea=Math.abs(approx(p,n)-b),em=Math.abs(mid(p,n)-b),ef=Math.abs(approx(p,4)-b);errs[0]+=ea*ea;errs[1]+=em*em;errs[2]+=ef*ef;maxErr=Math.max(maxErr,ea);if(ea>B/n**2+1e-9)violations++;extra+=n*n;ns[n]=(ns[n]||0)+1;}rows.push({curvature,adaptiveRMS:Math.sqrt(errs[0]/100),equalCentersMidRMS:Math.sqrt(errs[1]/100),fixed16AnalyticRMS:Math.sqrt(errs[2]/100),maxAdaptive:maxErr,meanCells:extra/100,cellSizes:ns});}return {seed,worstRef,violations,rows}}
return [test(0x8afe2c1),test(0xb74d551)];
})();
console.log(JSON.stringify(results,null,2));
if(results.some(r=>r.violations!==0))process.exitCode=1;
