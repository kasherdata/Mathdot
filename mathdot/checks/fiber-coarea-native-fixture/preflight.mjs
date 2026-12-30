// Isolated rounded-FP32 + 8-bit subtexel model; not actual driver behavior.
import {readFileSync} from 'node:fs';
const read=name=>readFileSync(new URL(name,import.meta.url),'utf8').trim();
const d=JSON.parse(read('fixture_header.json'));
for(const [k,n] of Object.entries(d.chunks))d[k]=Array.from({length:n},(_,i)=>read(k+'.'+i+'.b64')).join('');
function dec(s){const abc="ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";const map={};for(let i=0;i<64;i++)map[abc[i]]=i;let out=new Uint8Array(Math.floor(s.length*3/4)),n=0;for(let i=0;i<s.length;i+=4){let a=(map[s[i]]<<18)|(map[s[i+1]]<<12)|((map[s[i+2]]??0)<<6)|(map[s[i+3]]??0);out[n++]=a>>16;if(s[i+2]!="=")out[n++]=a>>8;if(s[i+3]!="=")out[n++]=a}return out.slice(0,n)}
const f32=s=>new Float32Array(dec(s).buffer);
const half=s=>Float32Array.from(new Uint16Array(dec(s).buffer),x=>{let sign=x&32768?-1:1,ex=(x>>10)&31,m=x&1023;return ex===0?sign*m*2**-24:ex===31?(m?NaN:sign*Infinity):sign*(1+m/1024)*2**(ex-15)});
const atlas=half(d.atlas_rgba16f),it=half(d.normalizer_r16f),par=f32(d.params_f32),Q=f32(d.queries_f32),E=f32(d.expected_f32);
const f=Math.fround,add=(a,b)=>f(f(a)+f(b)),sub=(a,b)=>f(f(a)-f(b)),mul=(a,b)=>f(f(a)*f(b)),div=(a,b)=>f(f(a)/f(b)),sq=x=>mul(x,x),sqrt=x=>f(Math.sqrt(f(x))),exp=x=>f(Math.exp(f(x))),cos=x=>f(Math.cos(f(x))),sin=x=>f(Math.sin(f(x))),asin=x=>f(Math.asin(f(x))),acos=x=>f(Math.acos(f(x))),PI=f(Math.PI),HI=f(.999);
const cl=(x,a,b)=>Math.max(f(a),Math.min(f(b),x)),dot=(a,b)=>add(add(mul(a[0],b[0]),mul(a[1],b[1])),mul(a[2],b[2])),norm=a=>sqrt(dot(a,a)),scale=(a,b)=>a.map(x=>mul(x,b)),plus=(a,b)=>a.map((x,i)=>add(x,b[i])),minus=(a,b)=>a.map((x,i)=>sub(x,b[i])),normalize=a=>scale(a,div(1,norm(a))),cross=(a,b)=>[sub(mul(a[1],b[2]),mul(a[2],b[1])),sub(mul(a[2],b[0]),mul(a[0],b[2])),sub(mul(a[0],b[1]),mul(a[1],b[0]))],mix=(a,b,t)=>add(mul(a,sub(1,t)),mul(b,t)),Z=[0,0,1];
function tex(data,layer,u,v,w,h,ch){
    let x=sub(mul(u,w),.5),y=sub(mul(v,h),.5),i=Math.floor(x),j=Math.floor(y),a=Math.round((x-i)*256)/256,b=Math.round((y-j)*256)/256;
    let at=(ix,iy,k)=>data[((layer*h+Math.max(0,Math.min(h-1,iy)))*w+Math.max(0,Math.min(w-1,ix)))*ch+k];
    return Array.from({length:ch},(_,k)=>mix(mix(at(i,j,k),at(i+1,j,k),a),mix(at(i,j+1,k),at(i+1,j+1,k),a),b));
}
function i0e(K){
    if(K>=8){let t=div(1,K),t2=sq(t);return [div(add(add(add(1,div(t,8)),div(mul(9,t2),128)),div(mul(mul(225,t2),t),3072)),sqrt(mul(mul(2,PI),K))),0]}
    return [tex(it,0,div(add(mul(div(K,8),128),.5),129),.5,129,1,1)[0],1];
}
const x3=[-1.2247448714,0,1.2247448714],x5=[-2.0201828705,-.9585724646,0,.9585724646,2.0201828705],w3=[.2954089752,1.1816359006,.2954089752],w5=[.0199532421,.3936193232,.9453087205,.3936193232,.0199532421];
const invalid=()=>({rgb:[-1,-1,-1],ok:0,reads:0,skips:0});
function node(D,N,r,k,p,count,chord){
    let P=minus(Z,scale(N,N[2])),a=cl(norm(P),0,1),K=mul(k,a),e1=a>1e-10?scale(P,div(1,a)):normalize(cross(N,[1,0,0])),e2=cross(N,e1);
    let base=div(mul(k,exp(mul(k,sub(a,1)))),sub(1,exp(mul(-2,k))));if(!chord)base=div(base,r);
    if(mul(base,par[p*4+3])<=f(1e-5))return {rgb:[0,0,0],ok:1,reads:0,skips:1};
    let uvs=[],ss=[],weights=[],sumw=0;
    for(let i=0;i<count;i++){
        let c,s,w;
        if(K>5){
            let t=div((count===3?x3:x5)[i],sqrt(mul(2,K))),j=sqrt(Math.max(0,sub(1,sq(t))));
            c=sub(1,mul(2,sq(t)));s=mul(mul(2,t),j);w=div((count===3?w3:w5)[i],j);
        }else{
            let phi=sub(div(mul(mul(add(i,.5),2),PI),count),PI);c=cos(phi);s=sin(phi);w=exp(mul(K,sub(c,1)));
        }
        let T=plus(scale(e1,c),scale(e2,s)),mu=Math.abs(dot(T,D));
        if(mu>HI)return invalid();
        let sw=sqrt(Math.max(0,sub(1,sq(mu))));if(sw<1e-10)return invalid();
        let phi=mul(2,acos(cl(div(r,mul(2,sw)),0,1)));
        uvs.push([div(add(mul(div(phi,PI),64),.5),65),div(add(mul(div(asin(mu),asin(HI)),16),.5),17)]);
        weights.push(w);ss.push(sw);sumw=add(sumw,w);
    }
    const [nv,reads]=i0e(K);let result=[0,0,0];
    for(let i=0;i<count;i++){
        const v=tex(atlas,p,...uvs[i],65,17,4).slice(0,3),fac=mul(div(weights[i],sumw),ss[i]);result=plus(result,scale(v,fac));
    }
    return {rgb:scale(result,mul(base,nv)),ok:1,reads:count+reads,skips:0};
}
function sector(D,k,p,count,b){
    let x=[-.77459666924,0,.77459666924],w=[.55555555556,.88888888889,.55555555556],U=normalize(minus(Z,scale(D,D[2]))),W=cross(D,U),rgb=[0,0,0],reads=0,skips=0,ok=1;
    for(let i=0;i<3;i++){
        let r=mix(b[0],b[1],mul(add(x[i],1),.5)),rt=sqrt(Math.max(0,sub(1,mul(sq(r),.25))));
        for(let j=0;j<3;j++){
            let p0=mix(b[2],b[3],mul(add(x[j],1),.5)),radial=plus(scale(U,cos(p0)),scale(W,sin(p0))),N=normalize(minus(scale(D,mul(r,.5)),scale(radial,rt)));
            let q=node(D,N,r,k,p,count,true);ok=ok&&q.ok;reads+=q.reads;skips+=q.skips;
            if(q.ok){let wt=mul(mul(mul(mul(w[i],w[j]),sub(b[1],b[0])),sub(b[3],b[2])),.25);rgb=plus(rgb,scale(q.rgb,wt))}
        }
    }
    return{rgb:ok?rgb:[-1,-1,-1],ok,reads,skips};
}
function query(i){
    let d=Array.from(Q.slice(i*16,i*16+4)),v=Array.from(Q.slice(i*16+4,i*16+8)),m=Array.from(Q.slice(i*16+8,i*16+12)),b=Array.from(Q.slice(i*16+12,i*16+16));
    let fail=()=>[invalid(),invalid()];
    if(![...d,...v,...m,...b].every(Number.isFinite)||d[3]<30||d[3]>300||v[3]<0||v[3]>=5||Math.floor(v[3])!==v[3]||![0,1].includes(m[0])||m[1]!==1||m[2]!==1||m[3]!==1||Math.abs(sub(dot(d,d),1))>1e-4||Math.abs(sub(dot(v,v),1))>1e-4)return fail();
    let D=normalize(d.slice(0,3)),V=normalize(v.slice(0,3));if(Math.abs(D[2])>f(.92))return fail();
    if(m[0]===0){let q=minus(D,V),r=norm(q);if(r<=f(.2))return fail();let N=scale(q,div(1,r));return[3,5].map(n=>node(D,N,r,d[3],v[3],n,false))}
    if(b[0]<0||b[1]<=b[0]||b[1]>f(.200001)||b[3]<=b[2]||sub(b[3],b[2])>f(.35)||Math.max(Math.abs(b[2]),Math.abs(b[3]))>add(mul(2,PI),1))return fail();
    return[3,5].map(n=>sector(D,d[3],v[3],n,b));
}
let worst=0,fail=0,details=[],accepted=[0,0],refused=[0,0],stats={};
for(let i=0;i<d.query_count;i++){
    const A=query(i),e=E.slice(i*22,i*22+22),mode=Q[i*16+8],k=Q[i*16+3],key=k+'-'+(mode===0?'point':'sector');
    for(let j=0;j<2;j++){
        let a=A[j],eidx=j*4;
        if(a.ok!==e[eidx+3]){fail++;if(details.length<30)details.push({i,j,reason:'status',actual:a,expected:e[eidx+3]})}
        if(a.reads!==e[8+j]||a.skips!==e[10+j]){fail++;if(details.length<30)details.push({i,j,reason:'diagnostic',actual:[a.reads,a.skips],expected:[e[8+j],e[10+j]]})}
        if(a.ok){accepted[j]++;if(!stats[key])stats[key]={den:[0,0],err:[0,0],reads:[0,0],n:[0,0]};
            const st=stats[key];st.reads[j]+=a.reads;st.n[j]++;
            for(let c=0;c<3;c++){
                let tol=e[16+j*3+c]+Math.max(mode===0?2e-6:2e-8,Math.abs(e[eidx+c])*.002),ratio=Math.abs(a.rgb[c]-e[eidx+c])/tol;
                worst=Math.max(worst,ratio);if(!Number.isFinite(ratio)||ratio>1){fail++;if(details.length<30)details.push({i,j,c,reason:'numeric',a:a.rgb[c],e:e[eidx+c],ratio,tol})}
                st.den[j]+=e[12+c]**2;st.err[j]+=(a.rgb[c]-e[12+c])**2;
            }
        }else{refused[j]++;if(a.rgb.some(x=>x!==-1))fail++}
    }
}
let out={accepted,refused,fail,worst,details,summary:Object.fromEntries(Object.entries(stats).map(([k,x])=>[k,{quality:x.err.map((e,j)=>Math.sqrt(e/x.den[j])),avgreads:x.reads.map((r,j)=>r/x.n[j]),n:x.n}]))};
console.log(JSON.stringify(out,null,2));if(fail)process.exit(1);
