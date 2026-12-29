"use strict";
// Brings files from a drop folder into a game, checks that the engine can really use them, and keeps older versions.
const fs = require("node:fs"), os = require("node:os"), path = require("node:path"), crypto = require("node:crypto"), cp = require("node:child_process");
const TIMEOUT = 600000, MAX_BYTES = 256 << 20;
const HOMES = ["TEMP", "TMP", "TMPDIR", "APPDATA", "LOCALAPPDATA", "HOME", "XDG_CONFIG_HOME", "XDG_DATA_HOME", "XDG_CACHE_HOME"];
const sha = data => crypto.createHash("sha256").update(data).digest("hex");
const starts = (data, text, at = 0) => data.subarray(at, at + text.length).equals(Buffer.from(text, "latin1"));

class Refused extends Error {
	constructor(reason, more = {}) { super(reason); this.answer = { ok: false, reason, ...more }; }
}

// A model must bring everything along: a path to another file could point anywhere.
function checkModel(data) {
	if (data.length < 20 || !starts(data, "glTF") || data.readUInt32LE(4) !== 2 || data.readUInt32LE(8) !== data.length || !starts(data, "JSON", 16)) return false;
	const length = data.readUInt32LE(12);
	if (length > data.length - 20) return false;
	let json;
	try { json = JSON.parse(data.toString("utf8", 20, 20 + length)); } catch { return false; }
	for (const list of [json.buffers, json.images]) {
		for (const item of Array.isArray(list) ? list : []) if (item?.uri !== undefined && !String(item.uri).startsWith("data:")) throw new Refused("model_needs_other_files");
	}
	return true;
}
const FORMATS = {
	".glb": ["model", checkModel],
	".png": ["texture", d => starts(d, "\x89PNG\r\n\x1a\n")],
	".jpg": ["texture", d => starts(d, "\xff\xd8\xff")],
	".webp": ["texture", d => starts(d, "RIFF") && starts(d, "WEBP", 8)],
	".wav": ["sound", d => starts(d, "RIFF") && starts(d, "WAVE", 8)],
	".ogg": ["sound", d => starts(d, "OggS")],
	".mp3": ["sound", d => starts(d, "ID3") || (d[0] === 0xff && (d[1] & 0xe0) === 0xe0)],
};

class Catalog {
	constructor({ engine, project, drop, folder = "imported" }) {
		Object.assign(this, { engine, project, drop, folder });
		this.home = path.join(project, folder);
		this.file = path.join(this.home, "catalog.json");
	}
	disk(res) { return path.join(this.project, res.slice("res://".length)); }

	read() {
		if (!fs.existsSync(this.file)) return { format: 1, revision: 0, assets: {} };
		const catalog = JSON.parse(fs.readFileSync(this.file, "utf8"));
		if (catalog.format !== 1) throw new Refused("unknown_catalog_format");
		return catalog;
	}
	write(catalog) {
		fs.writeFileSync(this.file + ".new", JSON.stringify(catalog, null, "\t") + "\n");
		fs.renameSync(this.file + ".new", this.file);
	}

	// One change at a time, also between two servers.
	async locked(change) {
		fs.mkdirSync(this.home, { recursive: true });
		const lock = path.join(this.home, ".lock");
		for (let tries = 0; ; tries++) {
			try { fs.writeFileSync(lock, String(process.pid), { flag: "wx" }); break; } catch (e) {
				if (e.code !== "EEXIST" || tries) throw e.code === "EEXIST" ? new Refused("busy") : e;
				// Left behind by a server that is gone?
				const owner = Number(fs.readFileSync(lock, "utf8"));
				try { process.kill(owner, 0); throw new Refused("busy"); } catch (gone) {
					if (gone.code !== "ESRCH") throw new Refused("busy");
					fs.rmSync(lock, { force: true });
				}
			}
		}
		try { return await change(); } finally { fs.rmSync(lock, { force: true }); }
	}

	async start(args, extra = {}) {
		const home = fs.mkdtempSync(path.join(os.tmpdir(), "mathdot-assets-"));
		try {
			const env = { ...process.env, ...extra };
			for (const key of HOMES) fs.mkdirSync(env[key] = path.join(home, key));
			return await new Promise((resolve, reject) => {
				const child = cp.spawn(this.engine, ["--headless", "--audio-driver", "Dummy", "--path", this.project, ...args], { env, windowsHide: true, stdio: ["ignore", "pipe", "pipe"] });
				let text = "";
				const timer = setTimeout(() => child.kill(), TIMEOUT);
				for (const stream of [child.stdout, child.stderr]) stream.setEncoding("utf8").on("data", data => { text += data; });
				child.on("error", reject);
				child.on("close", code => { clearTimeout(timer); resolve({ code, text }); });
			});
		} finally {
			fs.rmSync(home, { recursive: true, force: true, maxRetries: 10, retryDelay: 100 });
		}
	}

	// What the engine finds inside, for each path. An empty answer means it can't be used.
	async look(paths) {
		const { text } = await this.start(["--script", path.join(__dirname, "inspect.gd")], { MATHDOT_ASSET_PATHS: JSON.stringify(paths) });
		const line = text.split(/\r?\n/).find(l => l.startsWith("MATHDOT_ASSETS="));
		if (!line) throw new Refused("engine_stopped", { log: text.slice(-2000) });
		return JSON.parse(line.slice("MATHDOT_ASSETS=".length));
	}

	// From the .import file: the lasting ID, and whether everything the engine made from the file is there.
	imported(res) {
		const file = this.disk(res) + ".import";
		const text = fs.existsSync(file) ? fs.readFileSync(file, "utf8") : "";
		const made = [...(/^dest_files=\[(.*)\]/m.exec(text)?.[1] ?? "").matchAll(/"([^"]+)"/g)].map(m => m[1]);
		return { uid: /^uid="([^"]+)"/m.exec(text)?.[1] ?? "", done: !/^valid=false/m.test(text) && made.length > 0 && made.every(f => fs.existsSync(this.disk(f))) };
	}
	state(version) {
		const file = this.disk(version.path);
		if (!fs.existsSync(file)) return "missing";
		if (sha(fs.readFileSync(file)) !== version.sha256) return "changed";
		return this.imported(version.path).done ? "ready" : "not_imported";
	}

	list() {
		const { revision, assets } = this.read();
		const waiting = fs.readdirSync(this.drop, { withFileTypes: true }).filter(e => e.isFile() && path.extname(e.name).toLowerCase() in FORMATS && !e.name.includes(".part.")).map(e => e.name);
		return { ok: true, revision, waiting, assets: Object.fromEntries(Object.entries(assets).map(([id, versions]) => [id, versions.map(v => ({ ...v, state: this.state(v) }))])) };
	}

	async inspect(id, number) {
		const versions = this.read().assets[id];
		const version = versions?.[(number ?? versions.length) - 1];
		if (!version) throw new Refused("unknown_asset");
		const state = this.state(version);
		if (state !== "ready") throw new Refused(state, { path: version.path });
		const contents = (await this.look([version.path]))[version.path];
		return contents.kind ? { ok: true, id, ...version, state, contents } : { ok: false, reason: "not_loadable", path: version.path };
	}

	publish(source, name, expected) {
		return this.locked(async () => {
			const catalog = this.read();
			if (catalog.revision !== expected) throw new Refused("catalog_changed", { revision: catalog.revision });
			const from = path.join(this.drop, source);
			const info = fs.existsSync(from) && fs.lstatSync(from);
			if (path.basename(source) !== source || !info || !info.isFile()) throw new Refused("not_in_drop_folder");
			if (info.size > MAX_BYTES) throw new Refused("too_big");
			const extension = path.extname(source).toLowerCase(), [kind, valid] = FORMATS[extension] ?? [];
			if (!kind) throw new Refused("unknown_format");
			const data = fs.readFileSync(from);
			if (!valid(data)) throw new Refused("damaged_file");

			const id = `${kind}:${name}`, versions = catalog.assets[id] ?? [], digest = sha(data);
			if (versions.at(-1)?.sha256 === digest && this.state(versions.at(-1)) === "ready") return { ok: true, id, unchanged: true, revision: catalog.revision, ...versions.at(-1) };
			// Every version has a folder of its own, because a model's pictures are unpacked beside it.
			// A folder the catalog doesn't know, such as one from a server that was killed, is left alone.
			let folder = versions.length + 1, place;
			while (fs.existsSync(this.disk(place = `res://${this.folder}/${kind}/${name}/r${folder}`))) folder++;
			const target = `${place}/${name}${extension}`;
			fs.mkdirSync(this.disk(place), { recursive: true });
			let keep = false;
			try {
				fs.writeFileSync(this.disk(target), data, { flag: "wx" });
				const run = await this.start(["--import"]);
				const { uid, done } = this.imported(target);
				const contents = done ? (await this.look([target]))[target] : {};
				if (contents.kind !== kind) throw new Refused("import_failed", { errors: run.text.split(/\r?\n/).filter(l => /^\s*(ERROR|SCRIPT ERROR|USER ERROR):/.test(l)).slice(0, 10) });
				// Only now does the catalog mention it, so nobody finds a file that isn't ready.
				const version = { number: versions.length + 1, path: target, uid, sha256: digest };
				catalog.assets[id] = [...versions, version];
				catalog.revision++;
				this.write(catalog);
				keep = true;
				return { ok: true, id, revision: catalog.revision, ...version, state: "ready", contents };
			} finally {
				if (!keep) fs.rmSync(this.disk(place), { recursive: true, force: true });
			}
		});
	}
}
module.exports = { Catalog, Refused };
