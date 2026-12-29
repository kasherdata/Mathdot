// Static regression inventory; not a UI acceptance test.
import {readFileSync} from 'node:fs';
const file=(p)=>readFileSync(new URL('../../../'+p,import.meta.url),'utf8');
const e=file('editor/scene/3d/path_3d_editor_plugin.cpp');
const p=file('scene/3d/path_3d.cpp');
const checks=[
 ['six known posture uses', (e.match(/->get_point_baked_posture\(/g)||[]).length===6],
 ['tilt drag guarded',e.includes('case HandleType::HANDLE_TYPE_TILT: {\n\t\t\tif (!mathdot_path_has_baked_posture(c))')],
 ['stale name/value/set guarded', (e.match(/c\.is_null\(\) \|\| mathdot_path_refused_tilt_handle\(c, p_id, p_secondary\) \|\| mathdot_path_refused_raw_handle\(c, p_id, p_secondary\)/g)||[]).length===3],
 ['stale commit guarded',e.includes('if (mathdot_path_refused_tilt_handle(c, p_id, p_secondary)) {')],
 ['tilt handles and disks gated',e.includes('if (posture_available && Path3DEditorPlugin::singleton->curve_edit_tilt->is_pressed())')],
 ['tilt reset gated',e.includes('posture_available ? viewport->point_to_screen')&&e.includes('else if (posture_available && dist_to_p_up < click_dist)')],
 ['position subgizmo neutral fallback',e.includes('mathdot_path_has_baked_posture(curve) ? curve->get_point_baked_posture(p_id, true) : Basis()')],
 ['quality-only raw geometry guard',e.includes('if (mathdot_path_has_baked_posture(p_curve)) {\n\t\treturn false;')],
 ['finite original IDs preserved',e.includes('finite_primary_ids.append(idx)')&&e.includes('add_handles(primary_handle_points, handles_material, finite_primary_ids)')],
 ['invalid raw tessellation refused',e.includes('if (mathdot_path_has_nonfinite_raw_geometry(c)) {')],
 ['runtime debug bounded only when opt-in',p.includes('curve->is_mathdot_quality_bake_enabled() ? int(MIN(double(length) / double(interval) + 2.0, 16384.0)) : int(length / interval) + 2')],
 ['editor debug bounded only when opt-in',e.includes('c->is_mathdot_quality_bake_enabled() ? int(MIN(double(length) / double(interval) + 2.0, 16384.0)) : int(length / interval) + 2')]];
console.log(JSON.stringify({ok:checks.every(x=>x[1]),checks,warning:'Static source inventory only; run native runtime and editor interaction fixture.'},null,2));
if(!checks.every(x=>x[1]))process.exitCode=1;
