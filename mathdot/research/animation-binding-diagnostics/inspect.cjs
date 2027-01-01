"use strict";
// Pure typed snapshot classifier. No files, sockets, evaluation or scene execution.
const MAX_TARGETS=4096, MAX_TRACKS=20000, MAX_NAMES=1024;
const kinds=new Set(["node","node3d","skeleton3d","mesh_instance3d"]);
const transform=new Set(["position3d","rotation3d","scale3d"]);
const plain=s=>typeof s==="string" && s.length>0 && s.length<=128 &&
 !/[:\/\u0000-\u001f]/.test(s) && s!=="." && s!=="..";
const local=p=>p==="." || (typeof p==="string" && p.length<=512 && p.split("/").every(plain));
const list=a=>Array.isArray(a)&&a.length<=MAX_NAMES&&a.every(plain)&&new Set(a).size===a.length;
function inspect(snapshot){
 const refuse=reason=>({ok:false,reason});
 if (!snapshot || typeof snapshot.rootValid!=="boolean" || typeof snapshot.complete!=="boolean" ||
     !Array.isArray(snapshot.targets)||snapshot.targets.length>MAX_TARGETS||
     !Array.isArray(snapshot.tracks)||snapshot.tracks.length>MAX_TRACKS)
   return refuse("invalid_snapshot");
 const nodes=new Map(); let nameCount=0;
 for(const t of snapshot.targets){
   if(!t || !local(t.path)||nodes.has(t.path)||!kinds.has(t.kind)||
      (t.kind==="skeleton3d"&&!list(t.bones))||
      (t.kind==="mesh_instance3d"&&!list(t.shapes)))return refuse("invalid_target");
   const bones=t.kind==="skeleton3d"?t.bones:[],shapes=t.kind==="mesh_instance3d"?t.shapes:[];
   nameCount+=bones.length+shapes.length;
   if(nameCount>65536)return refuse("inventory_limit");
   nodes.set(t.path,{kind:t.kind,bones:new Set(bones),shapes:new Set(shapes)});
 }
 if(snapshot.rootValid&&snapshot.complete&&!nodes.has("."))return refuse("root_missing_from_inventory");
 for(const t of snapshot.tracks)
   if(!t || typeof t.clip!=="string"||t.clip.length>256||
      !Number.isSafeInteger(t.index)||t.index<0||
      typeof t.kind!=="string"||t.kind.length>64||typeof t.enabled!=="boolean"||
      typeof t.path!=="string"||t.path.length>512||!Array.isArray(t.subnames)||
      t.subnames.length>16||!t.subnames.every(s=>typeof s==="string"&&s.length<=128)||
      typeof t.rootMotion!=="boolean"||!Number.isSafeInteger(t.keys)||t.keys<0)
     return refuse("invalid_track");
 const ids=new Set(),out=[];
 for(const t of snapshot.tracks){
   const id=JSON.stringify([t.clip,t.index]);
   if(ids.has(id))return refuse("duplicate_track");
   ids.add(id);
   const x=nodes.get(t.path),s=t.subnames, tf=transform.has(t.kind);
   let status="binding_unknown",detail="unsupported_track_type";
   if(!t.enabled){status="skipped";detail="disabled";}
   else if(!tf&&t.kind!=="blend_shape"){}
   else if(!snapshot.rootValid){status="binding_unknown";detail="invalid_mixer_root";}
   else if(t.keys===0){status="binding_unknown";detail="empty_track";}
   else if(!local(t.path)||!s.every(plain)||s.length>1){status="binding_unknown";detail="noncanonical_path";}
   else if(!x){status=snapshot.complete?"broken":"binding_unknown";detail=snapshot.complete?"missing_node":"incomplete_inventory";}
   else if(tf){
     if(x.kind==="node"){status="broken";detail="transform_requires_node3d";}
     else if(t.rootMotion){status="binding_unknown";detail="root_motion";}
     else if(x.kind==="skeleton3d"&&s.length===1){
       if(x.bones.has(s[0])){status="bound";detail="bone";}
       else{status="broken";detail="missing_bone";}
     }else if(s.length!==0){status="binding_unknown";detail="nonstandard_transform_subname";}
     else{status="bound";detail="node_transform";}
   }else{
     if(s.length!==1){status="broken";detail="blend_shape_subname_required";}
     else if(x.kind!=="mesh_instance3d"){status="broken";detail="blend_shape_requires_mesh_instance3d";}
     else if(!x.shapes.has(s[0])){status="broken";detail="missing_blend_shape";}
     else{status="bound";detail="blend_shape";}
   }
   out.push({clip:t.clip,index:t.index,path:t.path,subnames:s.slice(),kind:t.kind,status,detail});
 }
 return {ok:true,records:out};
}
if(typeof module!=="undefined")module.exports={inspect};
