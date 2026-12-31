"use strict";
// Starts a game in a home folder of its own, so saves and settings of the player stay untouched.
const fs = require("node:fs"), os = require("node:os"), path = require("node:path"), crypto = require("node:crypto"), cp = require("node:child_process");
const MARKER = "MATHDOT_GAME_TEST=", TIMEOUT = 120000, MAX_OUTPUT = 32 << 20;
const HOMES = ["TEMP", "TMP", "TMPDIR", "APPDATA", "LOCALAPPDATA", "HOME", "XDG_CONFIG_HOME", "XDG_DATA_HOME", "XDG_CACHE_HOME"];

// Changes when a file of the project is added, removed or written. Reads no contents, so it is quick in a big project.
function revision(project) {
	const hash = crypto.createHash("sha256");
	(function walk(dir) {
		for (const entry of fs.readdirSync(path.join(project, dir), { withFileTypes: true }).sort((a, b) => (a.name < b.name ? -1 : 1))) {
			if (entry.name.startsWith(".")) continue;
			const name = dir + entry.name;
			if (entry.isDirectory()) walk(name + "/");
			else if (entry.isFile()) {
				const stat = fs.statSync(path.join(project, name));
				hash.update(`${name}\0${stat.size}\0${stat.mtimeMs}\n`);
			}
		}
	})("");
	return hash.digest("hex").slice(0, 32);
}

function ticksPerSecond(project) {
	const found = /^common\/physics_ticks_per_second=(\d+)/m.exec(fs.readFileSync(path.join(project, "project.godot"), "utf8"));
	return found ? found[1] : "60";
}

async function run({ engine, project }, { steps = [], seed = 1, max_ticks = 36000, describe = false }) {
	const home = fs.mkdtempSync(path.join(os.tmpdir(), "mathdot-game-test-"));
	try {
		const env = { ...process.env, MATHDOT_GAME_TEST_PLAN: path.join(home, "plan.json") };
		for (const key of HOMES) {
			env[key] = path.join(home, key);
			fs.mkdirSync(env[key]);
		}
		fs.writeFileSync(env.MATHDOT_GAME_TEST_PLAN, JSON.stringify({ steps, seed, max_ticks, describe }));
		const args = ["--headless", "--audio-driver", "Dummy", "--path", project, "--fixed-fps", ticksPerSecond(project), "--script", path.join(__dirname, "runner.gd")];
		const { code, text } = await new Promise((resolve, reject) => {
			const child = cp.spawn(engine, args, { env, windowsHide: true, stdio: ["ignore", "pipe", "pipe"] });
			let text = "";
			const timer = setTimeout(() => child.kill(), TIMEOUT);
			for (const stream of [child.stdout, child.stderr]) {
				stream.setEncoding("utf8");
				stream.on("data", data => {
					text += data;
					if (text.length > MAX_OUTPUT) child.kill();
				});
			}
			child.on("error", reject);
			child.on("close", code => { clearTimeout(timer); resolve({ code, text }); });
		});
		const lines = text.split(/\r?\n/);
		const last = lines.findIndex(line => line.startsWith(MARKER));
		// Complaints while the engine shuts down say nothing about the game.
		const errors = (last < 0 ? lines : lines.slice(0, last)).filter(line => /^\s*(SCRIPT ERROR|ERROR|USER ERROR|USER SCRIPT ERROR):/.test(line)).map(line => line.trim().slice(0, 300));
		if (last < 0) return { ok: false, reason: "game_stopped", exit_code: code, errors: errors.slice(0, 20) };
		const { reason, step, tick, seen, steps: done, fields, actions, rows } = JSON.parse(lines[last].slice(MARKER.length));
		const result = { ok: !reason && errors.length === 0, reason: reason || (errors.length ? "errors_in_log" : ""), tick, seen, trace: crypto.createHash("sha256").update(JSON.stringify(rows)).digest("hex") };
		if (step >= 0) result.failed_step = step;
		if (errors.length) result.errors = errors.slice(0, 20);
		if (describe) Object.assign(result, { actions, fields });
		else result.steps = done;
		Object.defineProperty(result, "rows", { value: rows, enumerable: false });
		return result;
	} finally {
		fs.rmSync(home, { recursive: true, force: true, maxRetries: 10, retryDelay: 100 });
	}
}

// The first tick at which two runs of one plan differ, or null.
function firstDifference(a, b) {
	for (let i = 0; i < Math.max(a.rows.length, b.rows.length); i++) {
		if (JSON.stringify(a.rows[i]) === JSON.stringify(b.rows[i])) continue;
		const tick = Math.min(...[a, b].map(r => (r.rows[i] ? r.rows[i][0] : Infinity)));
		return { tick, first: a.rows[i]?.[0] === tick ? a.rows[i][1] : {}, second: b.rows[i]?.[0] === tick ? b.rows[i][1] : {} };
	}
	return null;
}

async function repeat(where, plan, runs) {
	const all = await Promise.all(Array.from({ length: runs }, () => run(where, plan)));
	const bad = all.find(r => !r.ok);
	if (bad?.rows === undefined && bad) return bad;
	for (const other of all.slice(1)) {
		const difference = other.rows && all[0].rows ? firstDifference(all[0], other) : null;
		if (difference) return { ok: false, reason: "runs_differ", difference };
	}
	return bad || { ...all[0], runs };
}

module.exports = { run, repeat, revision, firstDifference };
