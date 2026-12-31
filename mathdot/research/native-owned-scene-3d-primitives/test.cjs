"use strict";
// Usage: node test.cjs <absolute path to the Mathdot editor>
// Makes a throwaway project per case under the temp folder and never opens another one.
const fs = require("node:fs"), os = require("node:os"), path = require("node:path"), crypto = require("node:crypto"), cp = require("node:child_process"), assert = require("node:assert/strict");
const engine = process.argv[2];
if (process.argv.length !== 3 || !path.isAbsolute(engine) || !fs.statSync(engine).isFile()) throw Error("Give the absolute path of a Mathdot editor.");
const PARALLEL = 4;
const sha = file => crypto.createHash("sha256").update(fs.readFileSync(file)).digest("hex");
const blank = '[gd_scene format=3]\n\n[node name="MathdotOwnedScene" type="Node"]\n';
const modes = ["save", "full", "undo", ...["mesh_size", "mesh_copy", "color", "texture", "material_flag", "override", "shape_shared", "shape_gone", "shape_margin", "layer"].map(x => "tamper_" + x)];

function launch(args, env, log) {
	return new Promise((resolve, reject) => {
		const child = cp.spawn(engine, ["--headless", "--audio-driver", "Dummy", ...args], { env, windowsHide: true });
		let text = "";
		for (const stream of [child.stdout, child.stderr]) stream.on("data", d => { text += d; });
		const timer = setTimeout(() => child.kill(), 120000);
		child.on("error", reject);
		child.on("close", code => { clearTimeout(timer); fs.writeFileSync(log, text); resolve({ code, text }); });
	});
}
function marker(run, name, label) {
	assert.equal(run.code, 0, label + " exit code\n" + run.text);
	// Godot prints this one by chance on machines with few cores, and then waits. Official 4.8 does it too.
	const text = run.text.replace(/WARNING: Jolt Physics job system exceeded the maximum number of jobs/g, "");
	assert.doesNotMatch(text, /(^|\n)\s*(ERROR|SCRIPT ERROR|WARNING):/, label);
	const rows = run.text.split(/\r?\n/).filter(l => l.startsWith(name + "="));
	assert.equal(rows.length, 1, label + " has one result");
	const result = JSON.parse(rows[0].slice(name.length + 1));
	assert.deepEqual(result.failures, [], label);
	return result;
}
async function test(mode) {
	const dir = fs.mkdtempSync(path.join(os.tmpdir(), "mathdot-owned-3d-"));
	const project = path.join(dir, "project"), scene = path.join(project, "mathdot_owned_scene.tscn");
	fs.cpSync(path.join(__dirname, "fixture"), project, { recursive: true });
	fs.copyFileSync(path.join(__dirname, "course.json"), path.join(project, "course.json"));
	fs.writeFileSync(scene, blank);
	const before = sha(scene), id = crypto.randomBytes(16).toString("hex");
	const settings = path.join(project, "project.godot");
	fs.writeFileSync(settings, `config_version=5\n[application]\nconfig/name="Mathdot Owned 3D ${id}"\n[editor_plugins]\nenabled=PackedStringArray("res://addons/mathdot_owned_3d/plugin.cfg")\n[physics]\n3d/physics_engine="Jolt Physics"\n[mathdot]\nowned_authoring/enabled=true\nowned_authoring/project_id="${id}"\nowned_authoring/initial_scene_sha256="${before}"\nowned_authoring/test_mode="${mode}"\n`);
	const settingsBefore = sha(settings);
	const env = { ...process.env };
	for (const key of ["TEMP", "TMP", "TMPDIR", "APPDATA", "LOCALAPPDATA", "XDG_CONFIG_HOME", "XDG_DATA_HOME", "XDG_CACHE_HOME"]) {
		env[key] = path.join(dir, "home", key);
		fs.mkdirSync(env[key], { recursive: true });
	}
	const edited = marker(await launch(["--editor", "--path", project], env, path.join(dir, "editor.log")), "MATHDOT_OWNED_3D_RESULT", mode);
	const saves = mode === "save" || mode === "full";
	assert.equal(sha(scene) !== before, saves, mode + " changes the file only when saving");
	assert.equal(sha(settings), settingsBefore, mode + " leaves the settings alone");
	const row = { mode, checks: edited.checks };
	if (saves) {
		assert.doesNotMatch(fs.readFileSync(scene, "utf8"), /ext_resource|script/, "nothing from outside in the scene");
		row.play = marker(await launch(["--path", project, "--fixed-fps", "60", "--script", "res://play.gd"], env, path.join(dir, "play.log")), "MATHDOT_OWNED_3D_PLAY", mode + " play");
	}
	console.log(JSON.stringify(row));
	return edited.checks + (row.play ? row.play.checks : 0);
}
(async () => {
	const queue = [...modes];
	let total = 0;
	await Promise.all(Array.from({ length: PARALLEL }, async () => { while (queue.length) { const checks = await test(queue.shift()); total += checks; } }));
	console.log("OWNED_3D_RESULT=" + JSON.stringify({ ok: true, cases: modes.length, checks: total }));
})().catch(e => { console.error(e.message); process.exit(1); });
