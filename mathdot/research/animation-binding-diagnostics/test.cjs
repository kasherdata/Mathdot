"use strict";
const {inspect}=require("./inspect.cjs");
const cases=[
 // truth labels are explicit independently authored fixture expectations.
 ["rotation3d","Armature",["Hand"],false,true,2,"bound","bone"],
 ["position3d","Armature",["OldHand"],false,true,2,"broken","missing_bone"],
 ["scale3d","Armature",["Hand"],false,true,3,"bound","bone"],
 ["position3d","Armature",[],false,true,2,"bound","node_transform"],
 ["rotation3d","Prop",[],false,true,2,"bound","node_transform"],
 ["rotation3d","Absent",[],false,true,2,"broken","missing_node"],
 ["rotation3d","UI",[],false,true,2,"broken","transform_requires_node3d"],
 ["blend_shape","Face",["Blink"],false,true,2,"bound","blend_shape"],
 ["blend_shape","Face",["OldBlink"],false,true,2,"broken","missing_blend_shape"],
 ["blend_shape","Prop",["Blink"],false,true,2,"broken","blend_shape_requires_mesh_instance3d"],
 ["blend_shape","Face",[],false,true,2,"broken","blend_shape_subname_required"],
 ["rotation3d","Armature",["OldHand"],true,true,2,"binding_unknown","root_motion"],
 ["rotation3d","Armature",["OldHand"],false,false,2,"skipped","disabled"],
 ["value","Absent",["anything"],false,true,2,"binding_unknown","unsupported_track_type"],
 ["method","Prop",[],false,true,2,"binding_unknown","unsupported_track_type"],
 ["rotation3d","Armature",["Hand"],false,true,0,"binding_unknown","empty_track"],
 ["rotation3d","Prop",["ignored"],false,true,2,"binding_unknown","nonstandard_transform_subname"],
 ["rotation3d","../Armature",["Hand"],false,true,2,"binding_unknown","noncanonical_path"],
 ["rotation3d","/root/Armature",["Hand"],false,true,2,"binding_unknown","noncanonical_path"],
 ["rotation3d","Armature",["Hand","extra"],false,true,2,"binding_unknown","noncanonical_path"],
 ["rotation3d",".",[],false,true,2,"bound","node_transform"],
];
function run(){
 const targets=[{path:".",kind:"node3d"},{path:"Armature",kind:"skeleton3d",bones:["Hand","Root"]},
 {path:"Prop",kind:"node3d"},{path:"UI",kind:"node"},{path:"Face",kind:"mesh_instance3d",shapes:["Blink"]}];
 let records=0, positives=0, trueNegatives=0, unknownOrSkip=0, wrong=0;
 for(let seed=0;seed<128;seed++){
   // Permute order and names but retain authored truth; no production/private data.
   const suffix="_"+seed;
   const ren=p=>p==="."||p.includes("/")?p:p+suffix;
   const tgs=targets.map(t=>({...t,path:ren(t.path),bones:t.bones?.map(x=>x+suffix),shapes:t.shapes?.map(x=>x+suffix)}));
   const ts=cases.map((c,index)=>({clip:"Synthetic"+seed,index,kind:c[0],path:ren(c[1]),subnames:c[2].map(x=>x+suffix),rootMotion:c[3],enabled:c[4],keys:c[5]}));
   if(seed%2)ts.reverse();
   const a=inspect({rootValid:true,complete:true,targets:tgs,tracks:ts});
   if(!a.ok)throw Error(a.reason);
   for(const r of a.records){
     const expected=cases[r.index];
     records++;
     wrong+=Number(r.status!==expected[6]||r.detail!==expected[7]);
     if(expected[6]==="broken")positives++;
     else if(expected[6]==="bound")trueNegatives++;
     else unknownOrSkip++;
   }
 }
 const one={rootValid:true,complete:true,targets,tracks:[{clip:"X",index:0,kind:"rotation3d",path:"Armature",subnames:["Hand"],rootMotion:false,enabled:true,keys:1}]};
 const refused=[
  {...one,targets:[...targets,targets[0]]},
  {...one,tracks:[...one.tracks,...one.tracks]},
  {...one,targets:[{path:".",kind:"skeleton3d",bones:["Root","Root"]}]},
  {...one,tracks:[{...one.tracks[0],keys:-1}]},
  {...one,targets:[{path:"../Outside",kind:"node3d"}]},
  {...one,tracks:[{...one.tracks[0],rootMotion:null}]},
  {...one,targets:Array(4097).fill(targets[0])}
 ];
 let malformed=refused.filter(x=>!inspect(x).ok).length;
 const incomplete=inspect({...one,complete:false,tracks:[{...one.tracks[0],path:"Missing"}]}).records[0];
 if(incomplete.detail!=="incomplete_inventory")throw Error("partial inventory guard");
 const noRoot=inspect({...one,rootValid:false}).records[0];
 if(noRoot.detail!=="invalid_mixer_root"||wrong||malformed!==refused.length)throw Error("fixture failure");
 return {records,positives,trueNegatives,unknownOrSkip,wrong,malformed,totalMalformed:refused.length,invalidRootGuard:true,incompleteInventoryGuard:true};
}
if(typeof module!=="undefined")module.exports={run};
if(typeof require!=="undefined"&&require.main===module)console.log(JSON.stringify(run(),null,2));
