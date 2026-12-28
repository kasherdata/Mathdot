"use strict";
// Two fixed checked-in layouts: adjacent research folder, or local source checkout.
let observer;
try { observer=require.resolve("../native-editor-job-queue/mathdot_mcp_adapter.cjs"); }
catch{ observer=require.resolve("../mathdot-native-snapshot/mathdot/research/native-editor-job-queue/mathdot_mcp_adapter.cjs"); }
module.exports=require(observer);
