// Independent CPU research input loader. No code is fetched/executed.
const fs=require("fs/promises"),path=require("path"),crypto=require("crypto"),manifest=require("./data-manifest.json");
module.exports=async function loadData(arg){
 if(!arg)throw Error("Pass a local mirror root or explicitly --download");
 const data={};
 for(const f of manifest.files){
 let bytes;
 if(arg==="--download"){
  const url="https://raw.githubusercontent.com/"+manifest.mirror+"/"+manifest.commit+"/"+f.path;
  const res=await fetch(url);if(!res.ok)throw Error("Data request failed: "+f.path+" "+res.status);
  bytes=Buffer.from(await res.arrayBuffer());
 }else bytes=await fs.readFile(path.join(arg,f.path));
 const gid=crypto.createHash("sha1").update(Buffer.from("blob "+bytes.length+"\0")).update(bytes).digest("hex");
 if(gid!==f.gitBlob)throw Error("Source blob differs: "+f.path+" "+gid);
 data[f.path]=bytes.toString("utf8").trim().split(/\r?\n/).map(l=>l.replace(/^\uFEFF/,"").split(",").map(Number));
 if(data[f.path].flat().some(x=>!Number.isFinite(x)))throw Error("Unexpected non-finite CSV: "+f.path);
 }
 return data;
};
