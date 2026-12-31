// Original synthetic analytic image patch registration. No video/model/renderer.
const TAU=2*Math.PI;
function rng(s){return ()=>((s=Math.imul(s,1664525)+1013904223|0)>>>0)/4294967296}
function make(r,f){let modes=[];let n=6;for(let i=0;i<n;i++){let a=f===1?0:f===2?(i%2)*Math.PI/2+.012*(r()-.5):TAU*r(),w=f===2?TAU/(2.1+.04*r()):TAU/(4+8*r());modes.push([w*Math.cos(a),w*Math.sin(a),TAU*r(),.055*(.6+.4*r())]);}let speed=f===2?1.8+1.5*r():.15+.65*r(),ang=f===1?1.45+.2*r():TAU*r();return {modes,v:[speed*Math.cos(ang),speed*Math.sin(ang)],f,offset:[4*r()-2,4*r()-2],light:(r()-.5)*.13}}
function image(s,x,y,t){let X=x-s.v[0]*t,Y=y-s.v[1]*t,v=.5;for(let [kx,ky,p,a] of s.modes)v+=a*Math.cos(kx*X+ky*Y+p);if(s.f===3){let q=x-(s.offset[0]+.35*t);if(t===2&&q>0)v=.68+.15*Math.sin(.9*x+1.3*y);}if(s.f===4)v+=s.light*t;if(s.f===5)v=.5+(v-.5)*.05+.012*Math.sin(17*x+9*y+1.7*t)+.009*Math.sin(8*x-14*y+.9*t);return v;}
function fit(s,t0,t1,x,y){let dx=0,dy=0;let a,b,c,rss;for(let it=0;it<8;it++){a=0;b=0;c=0;rss=0;let u=0,v=0;for(let i=-3;i<=3;i++)for(let j=-3;j<=3;j++){let X=x+i+dx,Y=y+j+dy,gx=(image(s,X+.003,Y,t1)-image(s,X-.003,Y,t1))/.006,gy=(image(s,X,Y+.003,t1)-image(s,X,Y-.003,t1))/.006;let e=image(s,x+i,y+j,t0)-image(s,X,Y,t1);a+=gx*gx;b+=gx*gy;c+=gy*gy;u+=gx*e;v+=gy*e;rss+=e*e;}let aa=a+1e-7,cc=c+1e-7,det=aa*cc-b*b;let sx=(cc*u-b*v)/det,sy=(aa*v-b*u)/det,L=Math.hypot(sx,sy);if(L>1){sx/=L;sy/=L}dx+=sx;dy+=sy;if(Math.hypot(dx,dy)>10)break;if(L<1e-5)break;}a=0;b=0;c=0;rss=0;for(let i=-3;i<=3;i++)for(let j=-3;j<=3;j++){let X=x+i+dx,Y=y+j+dy,gx=(image(s,X+.003,Y,t1)-image(s,X-.003,Y,t1))/.006,gy=(image(s,X,Y+.003,t1)-image(s,X,Y-.003,t1))/.006,e=image(s,x+i,y+j,t0)-image(s,X,Y,t1);a+=gx*gx;b+=gx*gy;c+=gy*gy;rss+=e*e;}let tr=a+c,lo=Math.max(0,(tr-Math.hypot(a-c,2*b))*.5);return {d:[dx,dy],rms:Math.sqrt(rss/49),rank:tr>0?lo/tr:0,minEig:lo};}
function sample(r,f){let s=make(r,f),x=s.offset[0]-.2,y=s.offset[1];let direct=fit(s,0,2,x,y),back=fit(s,2,0,x+direct.d[0],y+direct.d[1]),first=fit(s,0,1,x,y),second=fit(s,1,2,x+first.d[0],y+first.d[1]);let d=direct.d,e=Math.hypot(d[0]-2*s.v[0],d[1]-2*s.v[1]),visible=f!==3||x+2*s.v[0] <= s.offset[0]+.7;return {f,good:visible&&e<=.35,error:e,photo:direct.rms,fb:Math.hypot(d[0]+back.d[0],d[1]+back.d[1]),cycle:Math.hypot(d[0]-first.d[0]-second.d[0],d[1]-first.d[1]-second.d[1]),rank:direct.rank,minEig:direct.minEig};}
function data(seed,n){let r=rng(seed),a=[];for(let f=0;f<6;f++)for(let i=0;i<n;i++)a.push(sample(r,f));return a}

// The quota is a lower bound on a count of samples.
function minimumCount(n) {
    return Math.ceil(19 * n / 20);
}

function accepted(x, p) {
    return x.photo <= p.photo && x.fb <= p.fb && x.cycle <= p.cycle &&
        x.rank >= p.rank && x.minEig >= p.minEig;
}

// Track membership. A new true positive cannot undo the loss of a baseline match.
function retention(rows, base, p) {
    let shared = 0;
    for (const x of rows) {
        if (x.good && accepted(x, base) && accepted(x, p)) ++shared;
    }
    return shared;
}

function score(rows, p) {
    const out = Array.from({length: 6}, () => ({n: 0, good: 0, wrong: 0, ag: 0, aw: 0, ss: 0}));
    for (const x of rows) {
        const s = out[x.f];
        ++s.n;
        s.good += x.good;
        s.wrong += !x.good;
        if (accepted(x, p)) {
            s.ag += x.good;
            s.aw += !x.good;
            s.ss += x.error * x.error;
        }
    }
    return out;
}

function total(rows) {
    const z = {};
    for (const k of Object.keys(rows[0])) z[k] = rows.reduce((s, x) => s + x[k], 0);
    z.rms = Math.sqrt(z.ss / (z.ag + z.aw));
    return z;
}

function choose(train, base, target, mode, countOnly = false) {
    const cycles = mode.includes('cycle') ? [.15, .35, .65, 1.2, 2, Infinity] : [Infinity];
    const ranks = mode.includes('rank') ? [0, .005, .02, .05, .1] : [0];
    const minima = mode.includes('rank') ? [0, .001, .005, .02, .04] : [0];
    let best = null;
    // Keep the original grid order and tie breaks.
    for (const fb of [.1, .25, .5, 1, 2]) {
        for (const photo of [.005, .015, .03, .06, .12]) {
            for (const cycle of cycles) {
                for (const rank of ranks) {
                    for (const minEig of minima) {
                        const p = {fb, photo, cycle, rank, minEig};
                        const z = total(score(train, p));
                        if (z.ag < target) continue;
                        if (!countOnly && retention(train, base, p) < target) continue;
                        if (!best || z.aw < best.z.aw || (z.aw === best.z.aw && z.ag > best.z.ag)) {
                            best = {p, z};
                        }
                    }
                }
            }
        }
    }
    if (!best) throw new Error('No setting met the training quota for ' + mode);
    return best.p;
}

function evaluate() {
    const train = data(721904, 180);
    const base = {photo: .06, fb: .5, cycle: Infinity, rank: 0, minEig: 0};
    const baseTrain = total(score(train, base));
    const target = minimumCount(baseTrain.ag);
    const methods = {
        basic: base,
        tuned: choose(train, base, target, 'base'),
        rank: choose(train, base, target, 'rank'),
        cycle: choose(train, base, target, 'cycle'),
        both: choose(train, base, target, 'rankcycle'),
        bothCount: choose(train, base, target, 'rankcycle', true),
    };

    // The held-out split is generated only after parameter selection.
    const heldout = data(881917, 360);
    const result = {target, baseTrain, methods, train: {}, heldout: {}};
    for (const [split, rows] of Object.entries({train, heldout})) {
        for (const [k, p] of Object.entries(methods)) {
            const families = score(rows, p);
            result[split][k] = {total: total(families), families, retainedGood: retention(rows, base, p)};
        }
    }
    return {result, train, heldout};
}

if (require.main === module) console.log(JSON.stringify(evaluate().result, null, 2));
module.exports = {evaluate, minimumCount, retention};
