// Standalone GLTF synthetic fixture builder.
function build(){
function base64(a){const abc="ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";let s="";for(let i=0;i<a.length;i+=3){let x=(a[i]<<16)|((a[i+1]||0)<<8)|(a[i+2]||0);s+=abc[(x>>18)&63]+abc[(x>>12)&63]+(i+1<a.length?abc[(x>>6)&63]:"=")+(i+2<a.length?abc[x&63]:"=");}return s;}
function doc(codes,type,joints,types=[type,type],other=null){let n=codes.length,bytes=[],views=[],accessors=[];function add(values,t,vec,normalized=false,extra={}){while(bytes.length%4)bytes.push(0);let off=bytes.length,sz=t===5121?1:t===5123?2:4,a=new Uint8Array(values.length*sz),d=new DataView(a.buffer);values.forEach((v,i)=>t===5121?d.setUint8(i,v):t===5123?d.setUint16(i*2,v,true):d.setFloat32(i*4,v,true));bytes.push(...a);let v=views.length;views.push({buffer:0,byteOffset:off,byteLength:a.length});let i=accessors.length;accessors.push({bufferView:v,componentType:t,count:3,type:vec, ...(normalized?{normalized:true}:{}),...extra});return i;}
 let pos=add([0,0,0,1,0,0,0,1,.125],5126,"VEC3",false,{min:[0,0,0],max:[1,1,.125]}),attrs={POSITION:pos};
 for(let g=0;g<n/4;g++){let j=joints.slice(4*g,4*g+4),w=codes.slice(4*g,4*g+4);attrs["JOINTS_"+g]=add([...j,...j,...j],5121,"VEC4");attrs["WEIGHTS_"+g]=add([...w,...(other?other.slice(4*g,4*g+4):w),...w],types[g],"VEC4",types[g]!==5126);}
 let bones=Array.from({length:n},(_,i)=>i+3),nodes=[{name:"Root",children:[1,2]},{name:"Mesh",mesh:0,skin:0},{name:"SkeletonRoot",children:bones},...bones.map((_,i)=>({name:"Joint"+i}))];
 return {asset:{version:"2.0",generator:"Mathdot synthetic QA"},scene:0,scenes:[{nodes:[0]}],nodes,skins:[{joints:bones,skeleton:2}],meshes:[{name:"Triangle",primitives:[{attributes:attrs,mode:4}]}],buffers:[{byteLength:bytes.length,uri:"data:application/octet-stream;base64,"+base64(bytes)}],bufferViews:views,accessors};}
function row(name,codes,type,joints,expectedDefault,expectedOpt,eligible=true,types){return {name,count:codes.length,eligible,expectedDefault,expectedOpt,document:doc(codes,type,joints,types)};}
const j8=[0,1,2,3,4,5,6,7],j4=[0,1,2,3],u16=[2159,10113,9438,6123,11375,13519,10910,1898],p=[4,3,7,1,0,5,6,2],u8=[0,64,0,33,0,67,0,91],u4=[44755,9632,10339,809],def16=u16.map(x=>x-1),def8=[0,16447,0,8480,0,17218,0,23386];
return [
 row("u16_8",u16,5123,j8,def16,u16),
 row("u16_8_permuted",p.map(i=>u16[i]),5123,p,p.map(i=>u16[i]),p.map(i=>u16[i])),
 row("u8_8",u8,5121,j8,def8,u8.map(x=>x*257)),
 row("u16_4",u4,5123,j4,u4.map(x=>x-1),u4),
 row("float_equal_4",[.25,.25,.25,.25],5126,j4,[16383,16383,16383,16383],[16384,16384,16384,16383]),
 row("bad_integer_sum",u16.map((x,i)=>i===7?x-1:x),5123,j8,null,null,false),
 row("duplicate_positive_joint",u16,5123,[0,0,2,3,4,5,6,7],null,null,false),
 row("off_grid_tiny_float",[1,2**-100,0,0],5126,j4,null,null,false),
 row("mixed_component_groups",[0,64,0,33,0,67*257,0,91*257],5121,j8,null,null,false,[5121,5123]),
 {name:"one_invalid_vertex_transactional",count:8,eligible:false,expectedDefault:null,expectedOpt:null,document:doc(u16,5123,j8,[5123,5123],u16.map((x,i)=>i===7?x-1:x))}
];
}
console.log(JSON.stringify(build()));
