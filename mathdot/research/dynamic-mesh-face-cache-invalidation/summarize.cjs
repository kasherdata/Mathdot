const data=require("./native-results.json");
function centers(arr){return arr.map((_,i)=>i%3===0?arr.slice(i,i+3).reduce((s,p)=>s+p[0],0)/3:null).filter(x=>x!==null);}
let out={};for(let [k,c]of Object.entries(data.cases)){let expected=c.surfaces.flatMap(centers),actual=centers(c.faces),shape=centers(c.fresh_shape_faces),hit=Object.entries(c.hits).filter(([_,x])=>x).map(([x])=>Number(x));out[k]={expected,actual,shape,hit,ok:JSON.stringify(expected)===JSON.stringify(actual)&&JSON.stringify(expected)===JSON.stringify(shape)&&JSON.stringify(expected)===JSON.stringify(hit)};}
console.log(JSON.stringify(out,null,2));
