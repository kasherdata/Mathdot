"use strict";
// Usage: node test.cjs <Mathdot program> [Blender program]
const fs = require("node:fs"), os = require("node:os"), path = require("node:path"), zlib = require("node:zlib"), cp = require("node:child_process"), assert = require("node:assert/strict");
const { makeHandler } = require("../mcp_stdio.cjs"), { makeTools } = require("./server.cjs");
const engine = path.resolve(process.argv[2]), blender = process.argv[3];
const root = fs.mkdtempSync(path.join(os.tmpdir(), "mathdot-assets-suite-"));

function png(width, height, color) {
	const chunk = (type, data) => {
		const body = Buffer.concat([Buffer.from(type), data]), out = Buffer.alloc(8 + body.length);
		out.writeUInt32BE(data.length); body.copy(out, 4); out.writeUInt32BE(zlib.crc32(body), 4 + body.length);
		return out;
	};
	const head = Buffer.alloc(13);
	head.writeUInt32BE(width); head.writeUInt32BE(height, 4); head.set([8, 6], 8);
	const row = Buffer.concat([Buffer.from([0]), ...Array(width).fill(Buffer.from(color))]);
	return Buffer.concat([Buffer.from("\x89PNG\r\n\x1a\n", "latin1"), chunk("IHDR", head), chunk("IDAT", zlib.deflateSync(Buffer.concat(Array(height).fill(row)))), chunk("IEND", Buffer.alloc(0))]);
}
function wav(samples) {
	const out = Buffer.alloc(44 + samples * 2);
	out.write("RIFF"); out.writeUInt32LE(36 + samples * 2, 4); out.write("WAVEfmt ", 8);
	out.writeUInt32LE(16, 16); out.writeUInt16LE(1, 20); out.writeUInt16LE(1, 22); out.writeUInt32LE(22050, 24); out.writeUInt32LE(44100, 28); out.writeUInt16LE(2, 32); out.writeUInt16LE(16, 34);
	out.write("data", 36); out.writeUInt32LE(samples * 2, 40);
	for (let i = 0; i < samples; i++) out.writeInt16LE(Math.round(8000 * Math.sin(i / 8)), 44 + i * 2);
	return out;
}
// Two triangles in a square of the given size, with a picture and an animation inside the file.
function glb(size, change = json => json) {
	const picture = png(4, 4, [200, 80, 40, 255]);
	const parts = [Buffer.from(new Float32Array([0, 0, 0, size, 0, 0, size, size, 0, 0, size, 0]).buffer), Buffer.from(new Float32Array([0, 0, 1, 0, 1, 1, 0, 1]).buffer), Buffer.from(new Uint16Array([0, 1, 2, 0, 2, 3]).buffer), Buffer.from(new Float32Array([0, 1.5]).buffer), Buffer.from(new Float32Array([0, 0, 0, 0, 2, 0]).buffer), picture];
	const views = [];
	let bin = Buffer.alloc(0);
	for (const part of parts) {
		views.push({ buffer: 0, byteOffset: bin.length, byteLength: part.length });
		bin = Buffer.concat([bin, part, Buffer.alloc((4 - part.length % 4) % 4)]);
	}
	const json = change({
		asset: { version: "2.0" }, scene: 0, scenes: [{ nodes: [0] }], nodes: [{ name: "Board", mesh: 0 }],
		meshes: [{ primitives: [{ attributes: { POSITION: 0, TEXCOORD_0: 1 }, indices: 2, material: 0 }] }],
		materials: [{ name: "Paint", pbrMetallicRoughness: { baseColorTexture: { index: 0 } } }], textures: [{ source: 0 }], images: [{ name: "paint", bufferView: 5, mimeType: "image/png" }],
		animations: [{ name: "lift", samplers: [{ input: 3, output: 4 }], channels: [{ sampler: 0, target: { node: 0, path: "translation" } }] }],
		accessors: [{ bufferView: 0, componentType: 5126, count: 4, type: "VEC3", min: [0, 0, 0], max: [size, size, 0] }, { bufferView: 1, componentType: 5126, count: 4, type: "VEC2" }, { bufferView: 2, componentType: 5123, count: 6, type: "SCALAR" }, { bufferView: 3, componentType: 5126, count: 2, type: "SCALAR", min: [0], max: [1.5] }, { bufferView: 4, componentType: 5126, count: 2, type: "VEC3" }],
		bufferViews: views, buffers: [{ byteLength: bin.length }],
	});
	let text = Buffer.from(JSON.stringify(json));
	text = Buffer.concat([text, Buffer.alloc((4 - text.length % 4) % 4, " ")]);
	const u32 = (...n) => { const b = Buffer.alloc(n.length * 4); n.forEach((v, i) => b.writeUInt32LE(v, i * 4)); return b; };
	return Buffer.concat([Buffer.from("glTF"), u32(2, 28 + text.length + bin.length, text.length), Buffer.from("JSON"), text, u32(bin.length), Buffer.from("BIN\0"), bin]);
}

let count = 0;
function setup() {
	const dir = path.join(root, "p" + count++), project = path.join(dir, "game"), drop = path.join(dir, "drop");
	fs.mkdirSync(project, { recursive: true }); fs.mkdirSync(drop);
	fs.writeFileSync(path.join(project, "project.godot"), 'config_version=5\n[application]\nconfig/name="Asset test"\nconfig/features=PackedStringArray("4.8")\n');
	const handle = makeHandler({ name: "test", version: "0" }, makeTools({ engine, project, drop }));
	const ready = handle({ jsonrpc: "2.0", id: 0, method: "initialize", params: {} });
	let id = 0;
	const call = async (name, args = {}) => { await ready; return (await handle({ jsonrpc: "2.0", id: ++id, method: "tools/call", params: { name, arguments: args } })).result.structuredContent; };
	return { project, drop, call, put: (name, data) => fs.writeFileSync(path.join(drop, name), data), disk: res => path.join(project, res.slice(6)) };
}
const near = (a, b) => assert.ok(a.every((v, i) => Math.abs(v - b[i]) < 1e-4), `${a} is not ${b}`);

const tests = {
	async "model, texture and sound are ready when the answer comes"() {
		const { call, put, disk } = setup();
		put("crate.glb", glb(2)); put("wood.png", png(8, 16, [10, 20, 30, 128])); put("hit.wav", wav(22050)); put("notes.txt", "x"); put("tree.part.glb", "half");
		assert.deepEqual((await call("asset_list")).waiting.sort(), ["crate.glb", "hit.wav", "wood.png"]);
		const model = await call("asset_publish", { file: "crate.glb", name: "crate", expected_revision: 0 });
		assert.equal(model.ok, true, JSON.stringify(model));
		assert.equal(model.path, "res://imported/model/crate/r1/crate.glb");
		assert.match(model.uid, /^uid:\/\//);
		assert.deepEqual([model.contents.meshes, model.contents.triangles, model.contents.materials, model.contents.animations], [1, 2, ["Paint"], { lift: 1.5 }]);
		near(model.contents.size, [2, 2, 0]);
		const texture = await call("asset_publish", { file: "wood.png", name: "wood", expected_revision: 1 });
		assert.deepEqual(texture.contents, { kind: "texture", width: 8, height: 16, transparent: true }, JSON.stringify(texture));
		const sound = await call("asset_publish", { file: "hit.wav", name: "hit", expected_revision: 2 });
		assert.deepEqual(sound.contents, { kind: "sound", seconds: 1 }, JSON.stringify(sound));
		const all = await call("asset_list");
		assert.deepEqual([all.revision, Object.keys(all.assets), Object.values(all.assets).map(v => v[0].state)], [3, ["model:crate", "texture:wood", "sound:hit"], ["ready", "ready", "ready"]]);
		assert.ok(fs.existsSync(disk(model.path)));
	},
	async "a new version leaves the old one alone"() {
		const { call, put, disk } = setup();
		put("crate.glb", glb(1));
		const one = await call("asset_publish", { file: "crate.glb", name: "crate", expected_revision: 0 });
		const before = fs.readFileSync(disk(one.path) + ".import", "utf8");
		assert.equal((await call("asset_publish", { file: "crate.glb", name: "crate", expected_revision: 1 })).unchanged, true);
		put("crate.glb", glb(3));
		const two = await call("asset_publish", { file: "crate.glb", name: "crate", expected_revision: 1 });
		assert.deepEqual([two.ok, two.number, two.path], [true, 2, "res://imported/model/crate/r2/crate.glb"], JSON.stringify(two));
		assert.notEqual(two.uid, one.uid);
		assert.equal(fs.readFileSync(disk(one.path) + ".import", "utf8"), before);
		near((await call("asset_inspect", { id: "model:crate", number: 1 })).contents.size, [1, 1, 0]);
		near((await call("asset_inspect", { id: "model:crate" })).contents.size, [3, 3, 0]);
		assert.equal((await call("asset_inspect", { id: "model:crate", number: 3 })).reason, "unknown_asset");
	},
	async "goes on after a server was killed halfway"() {
		const { call, put, disk } = setup();
		fs.mkdirSync(disk("res://imported/texture/a/r1"), { recursive: true });
		fs.writeFileSync(disk("res://imported/texture/a/r1/half.txt"), "half");
		put("a.png", png(2, 2, [1, 2, 3, 255]));
		const a = await call("asset_publish", { file: "a.png", name: "a", expected_revision: 0 });
		assert.deepEqual([a.ok, a.number, a.path], [true, 1, "res://imported/texture/a/r2/a.png"], JSON.stringify(a));
		put("a.png", png(2, 2, [9, 2, 3, 255]));
		const b = await call("asset_publish", { file: "a.png", name: "a", expected_revision: 1 });
		assert.deepEqual([b.ok, b.number, b.path], [true, 2, "res://imported/texture/a/r3/a.png"], JSON.stringify(b));
		assert.equal(fs.readFileSync(disk("res://imported/texture/a/r1/half.txt"), "utf8"), "half");
	},
	async "refusals leave no trace"() {
		const { project, call, put } = setup();
		put("short.glb", glb(1).subarray(0, 200)); put("far.glb", glb(1, j => ({ ...j, images: [{ uri: "../../secret.png" }] }))); put("fake.png", "not a picture"); put("run.gd", "extends Node");
		put("good.png", png(2, 2, [1, 2, 3, 255]));
		// The right first bytes, but nothing behind them.
		put("hollow.png", png(2, 2, [1, 2, 3, 255]).subarray(0, 40));
		const wanted = [["short.glb", "damaged_file"], ["far.glb", "model_needs_other_files"], ["fake.png", "damaged_file"], ["run.gd", "unknown_format"], ["none.png", "not_in_drop_folder"], ["../game/project.godot", "arguments"], ["..", "not_in_drop_folder"], ["hollow.png", "import_failed"]];
		for (const [file, reason] of wanted) assert.equal((await call("asset_publish", { file, name: "thing", expected_revision: 0 })).reason, reason, file);
		assert.equal((await call("asset_publish", { file: "good.png", name: "../up", expected_revision: 0 })).reason, "arguments");
		const stale = await call("asset_publish", { file: "good.png", name: "good", expected_revision: 4 });
		assert.deepEqual([stale.reason, stale.revision], ["catalog_changed", 0]);
		assert.deepEqual(fs.readdirSync(path.join(project, "imported"), { recursive: true }).filter(f => /\.(glb|png|import|json|lock|new)$/.test(f)), []);
	},
	async "sees files that were changed or lost afterwards"() {
		const { project, call, put, disk } = setup();
		put("a.png", png(2, 2, [1, 2, 3, 255]));
		const a = await call("asset_publish", { file: "a.png", name: "a", expected_revision: 0 });
		const state = async () => (await call("asset_list")).assets["texture:a"][0].state;
		const good = fs.readFileSync(disk(a.path));
		fs.appendFileSync(disk(a.path), "x");
		assert.equal(await state(), "changed");
		assert.equal((await call("asset_inspect", { id: "texture:a" })).reason, "changed");
		fs.writeFileSync(disk(a.path), good);
		assert.equal(await state(), "ready");
		fs.rmSync(path.join(project, ".godot", "imported"), { recursive: true });
		assert.equal(await state(), "not_imported");
		fs.rmSync(disk(a.path));
		assert.equal(await state(), "missing");
	},
	async "two at once: one wins, the other is told"() {
		const { project, call, put } = setup();
		put("a.png", png(2, 2, [1, 2, 3, 255])); put("b.png", png(3, 3, [1, 2, 3, 255]));
		const both = await Promise.all(["a", "b"].map(n => call("asset_publish", { file: n + ".png", name: n, expected_revision: 0 })));
		assert.deepEqual(both.map(r => r.reason ?? "ok").sort(), ["busy", "ok"]);
		assert.equal((await call("asset_list")).revision, 1);
		// A lock of a program that no longer runs doesn't block for ever.
		const gone = cp.spawnSync(process.execPath, ["-e", ""]).pid;
		fs.writeFileSync(path.join(project, "imported", ".lock"), String(gone));
		assert.equal((await call("asset_publish", { file: "b.png", name: "c", expected_revision: 1 })).ok, true);
	},
};
if (blender) tests["Blender without a window"] = async () => {
	const { drop, call } = setup();
	const file = path.join(drop, "..", "step.blend");
	const run = args => { const r = cp.spawnSync(blender, ["-b", ...args], { encoding: "utf8", windowsHide: true }); assert.equal(r.status, 0, r.stdout + r.stderr); };
	run(["--factory-startup", "--python-exit-code", "1", "--python-expr", `import bpy; bpy.data.objects.remove(bpy.data.objects['Light']); c = bpy.data.objects['Cube']; c.scale = (1, 2, 0.5); c.modifiers.new('b', 'BEVEL'); bpy.ops.wm.save_as_mainfile(filepath=r'${file}')`]);
	run([file, "--python-exit-code", "1", "--python", path.join(__dirname, "export_glb.py"), "--", path.join(drop, "step.glb")]);
	const r = await call("asset_publish", { file: "step.glb", name: "step", expected_revision: 0 });
	assert.equal(r.ok, true, JSON.stringify(r));
	near(r.contents.size, [2, 1, 4]); // Blender's Z is up, the engine's Y.
	assert.ok(r.contents.triangles > 12, "the bevel came along");
};

(async () => {
	const queue = Object.entries(tests);
	let failed = 0;
	await Promise.all(Array.from({ length: 3 }, async () => {
		while (queue.length) {
			const [name, test] = queue.shift();
			try { await test(); console.log("ok   " + name); } catch (e) { failed++; console.log(`FAIL ${name}\n${e.stack}`); }
		}
	}));
	fs.rmSync(root, { recursive: true, force: true, maxRetries: 10, retryDelay: 100 });
	console.log(failed ? `${failed} failed` : `All ${Object.keys(tests).length} passed`);
	process.exitCode = failed ? 1 : 0;
})();
