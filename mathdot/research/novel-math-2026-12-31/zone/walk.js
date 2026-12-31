const o={0:{mode:0},8:{mode:1,R:8,f:4},12:{mode:1,R:12,f:4}};
require('./runz.js')(async(g,shot)=>{const a=Date.now();for(const n of process.argv.slice(2))for(let i=0;i<66;i++){await shot({...o[n],t:.1+i/30,ss:1},`w${n}/${String(i).padStart(3,0)}.png`);if(i%12==0)console.log(n,i,(Date.now()-a)/1000);}});
