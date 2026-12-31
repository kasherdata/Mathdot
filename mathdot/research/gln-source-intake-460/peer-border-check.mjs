"use strict";
// Independent reconstruction of only published rounded convex analytic inlay border;
// no native source execution. Integer Float32 coordinate proof; source uses 2^24.
const B=[];for(let i=0;i<4;i++){let q=i*Math.PI/2,cx=.83*Math.sign(Math.cos(q+.785)),cy=.83*Math.sign(Math.sin(q+.785));for(let j=0;j<25;j++){let t=q+j*Math.PI/48;B.push([BigInt(Math.round(Math.fround(cx+.17*Math.cos(t))*2**24)),BigInt(Math.round(Math.fround(cy+.17*Math.sin(t))*2**24))])}}
function cross(a,b,c){return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])}
let minCorner=null,minGlobal=null,viol=0,area=0n;for(let i=0;i<B.length;i++){let a=B[i],b=B[(i+1)%B.length],c=B[(i+2)%B.length],z=cross(a,b,c);if(minCorner===null||z<minCorner)minCorner=z;area+=a[0]*b[1]-a[1]*b[0];for(let j=0;j<B.length;j++)if(j!==i&&j!==(i+1)%B.length){let v=cross(a,b,B[j]);if(minGlobal===null||v<minGlobal)minGlobal=v;if(v<=0n)viol++}}
function result(){return {vertices:B.length,distinct:new Set(B.map(x=>x.join(","))).size,exactArea2:String(area),minExactCornerCross:String(minCorner),minGlobalSupportCross:String(minGlobal),globalTests:B.length*(B.length-2),nonpositiveGlobalSupport:viol,matchesPeerRecordedArea:area===2237797683976760n,matchesPeerRecordedMinCorner:minCorner===2277956175n}}
if(typeof process!=="undefined") console.log(JSON.stringify(result(),null,2));