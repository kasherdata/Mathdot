"use strict";
const assert=require("node:assert/strict");
const {validateFixtureUI}=require("./mathdot_playtest_adapter.cjs");
let n=0;
function check(ok,label){assert(ok,label);n++}
const sample={availability:"available",frame:7,tick:0,viewport_size:[640,360],image_availability:"unavailable_headless",items:[
 {id:"score",kind:"label",text:"Score: 0 / 1",visible:true,disabled:null,bounds:[16,12,200,28]},
 {id:"objective",kind:"label",text:"Collect the token",visible:true,disabled:null,bounds:[16,44,280,28]},
 {id:"claimed_status",kind:"button",text:"Token claimed",visible:false,disabled:true,bounds:[16,76,200,36]}
]};
const valid=x=>validateFixtureUI(x,0,{score:0},false)!==null;
check(valid(sample),"valid headless UI");
for(const [label,change] of [
 ["wrong score text",x=>x.items[0].text="Score: 1 / 1"],
 ["wrong objective",x=>x.items[1].text="Token collected"],
 ["claimed visible before score",x=>x.items[2].visible=true],
 ["fake actionable button",x=>x.items[2].disabled=false],
 ["label disabled flag",x=>x.items[0].disabled=true],
 ["extra property",x=>x.items[0].path="/root"],
 ["duplicate role",x=>x.items[1].id="score"],
 ["swapped roles",x=>x.items.reverse()],
 ["outside bounds",x=>x.items[0].bounds[0]=-1],
 ["nonfinite bounds",x=>x.items[0].bounds[2]=Infinity],
 ["changed layout",x=>x.items[1].bounds[2]=281],
 ["extra control",x=>x.items.push(x.items[0])],
 ["wrong viewport",x=>x.viewport_size=[1920,1080]],
 ["wrong tick",x=>x.tick=1],
 ["negative frame",x=>x.frame=-1],
 ["fractional frame",x=>x.frame=.5],
 ["spoof visible image",x=>x.image_availability="capture_context_available"],
 ["spoof desktop",x=>x.image_availability="desktop"],
 ["extra envelope field",x=>x.node_path="/root"],
 ["unsupported availability",x=>x.availability="other"]
]){
 const x=structuredClone(sample);change(x);check(!valid(x),label);
}
const scored=structuredClone(sample);scored.items[0].text="Score: 1 / 1";scored.items[1].text="Token collected";scored.items[2].visible=true;
check(validateFixtureUI(scored,0,{score:1},false)!==null,"valid collected state");
check(validateFixtureUI({...sample,image_availability:"capture_context_available"},0,{score:0},true)!==null,"opt-in capture context only");
check(validateFixtureUI({availability:"unavailable_layout",frame:1,tick:0,viewport_size:[0,0],image_availability:"unavailable_test_viewport",items:[]},0,{score:0},false)!==null,"explicit unavailable layout");
check(!valid({availability:"unavailable_layout",frame:1,tick:0,viewport_size:[0,0],image_availability:"unavailable_test_viewport",items:sample.items}),"unavailable layout cannot leak controls");
console.log("UI_SNAPSHOT_MODEL_CHECKS="+n+" PASS");
