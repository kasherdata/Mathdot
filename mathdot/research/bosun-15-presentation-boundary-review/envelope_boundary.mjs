const results=(()=>{

const fs=48000,T=.005,fade=u=>u<=0?1:u>=1?0:.5*(1+Math.cos(Math.PI*u)),slope=u=>u<=0||u>=1?0:-.5*Math.PI*Math.sin(Math.PI*u)/T;
// Readback math: same timestamp is valid; advanced audio time cannot reset phase without amplitude discontinuity.
const repeat=[];for(let n of [0,1,16,48,96,120,192,239,240]){let t=n/fs,g=fade(t/T);repeat.push({n,time_ms:t*1000,old_gain:g,restart_gain:1,restart_jump:1-g,old_slope_per_s:slope(t/T)});}
let cases=0,nonzero=0,maxJump=0,rms=0;for(let delay=1;delay<240;delay++)for(let phi=0;phi<64;phi++){let t=delay/fs,carrier=Math.sin(2*Math.PI*phi/64),jump=(1-fade(t/T))*carrier;cases++;if(Math.abs(jump)>1e-9)nonzero++;maxJump=Math.max(maxJump,Math.abs(jump));rms+=jump*jump;}
let repeated=[];for(let gap of [1,2,4,6]){let start=0;for(let t=gap;t<=100;t+=gap){if(t-start>=5)break;start=t;}repeated.push({gap_ms:gap,retire_at_ms:start+5});}
return {repeat,carrier_controls:{cases,nonzero,maxJump,rms:Math.sqrt(rms/cases)},persistent_cancel:repeated};

})();
console.log(JSON.stringify(results,null,2));
