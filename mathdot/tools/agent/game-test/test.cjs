"use strict";
// Usage: node test.cjs <Mathdot program>
const fs = require("node:fs"), os = require("node:os"), path = require("node:path"), assert = require("node:assert/strict"), cp = require("node:child_process"), readline = require("node:readline");
const { makeHandler, check } = require("../mcp_stdio.cjs"), { makeTools } = require("./server.cjs");
const engine = path.resolve(process.argv[2]);
const root = fs.mkdtempSync(path.join(os.tmpdir(), "mathdot-game-test-suite-"));

// A copy of the example, with changes: { file: [old text, new text] }.
let copies = 0;
function game(changes = {}) {
	const project = path.join(root, "game" + copies++);
	fs.cpSync(path.join(__dirname, "example"), project, { recursive: true, filter: f => !path.basename(f).startsWith(".") });
	for (const [file, [from, to]] of Object.entries(changes)) {
		const text = fs.readFileSync(path.join(project, file), "utf8");
		assert.ok(text.includes(from), file + " has " + from);
		fs.writeFileSync(path.join(project, file), text.replace(from, to));
	}
	return project;
}
function client(project) {
	const handle = makeHandler({ name: "test", version: "0" }, makeTools({ engine, project }));
	let id = 0;
	const ask = (method, params) => handle({ jsonrpc: "2.0", id: ++id, method, params });
	const ready = ask("initialize", {});
	return async (name, args = {}) => {
		await ready;
		return (await ask("tools/call", { name, arguments: args })).result.structuredContent;
	};
}
const win = [{ act: "press_start" }, { expect: "playing", is: "==", value: true }, { act: "walk", with: { direction: "right" } }, { until: "coins", is: "==", value: 1, within: 120 }];

const tests = {
	async describe() {
		const seen = await client(game())("game_describe");
		assert.equal(seen.ok, true, JSON.stringify(seen));
		assert.deepEqual(seen.fields, { playing: "bool", coins: "int", at: "Vector2", blocked: "bool", dice: "int" });
		assert.deepEqual(seen.actions.walk, { direction: ["left", "right"] });
		assert.deepEqual(seen.seen.at, [100, 100]);
	},
	async "wins, and the wall stops the player"() {
		const r = await client(game())("game_play", { steps: [...win, { until: "blocked", is: "==", value: true, within: 120 }, { expect: "at", is: "near", value: [280, 100], within: 0.2 }, { expect: "coins", is: "==", value: 1 }] });
		assert.equal(r.ok, true, JSON.stringify(r));
	},
	async "does nothing before Start"() {
		const r = await client(game())("game_play", { steps: [{ act: "walk", with: { direction: "right" } }, { wait: 60 }, { expect: "at", is: "near", value: [100, 100], within: 0 }] });
		assert.equal(r.ok, true, JSON.stringify(r));
	},
	async "checkpoints, also after going back"() {
		const r = await client(game())("game_play", {
			steps: [...win, { checkpoint: "coin" }, { act: "walk", with: { direction: "left" } }, { until: "at", is: "near", value: [0, 0], within: 1 }],
		});
		assert.equal(r.reason, "arguments"); // "near" can only be expected, not waited for.
		const s = await client(game())("game_play", {
			steps: [...win, { checkpoint: "coin" }, { wait: 30 }, { restore: "coin" }, { expect: "coins", is: "==", value: 1 }, { act: "walk", with: { direction: "left" } }, { wait: 30 }, { checkpoint: "back" }, { restart: true }, { expect: "coins", is: "==", value: 0 }, { restore: "back" }, { restore: "coin" }],
		});
		assert.equal(s.ok, true, JSON.stringify(s));
	},
	async "same seed, same game"() {
		const play = client(game());
		const [a, b, c] = await Promise.all([play("game_repeat", { steps: win, runs: 3, seed: 5 }), play("game_play", { steps: win, seed: 5 }), play("game_play", { steps: win, seed: 6 })]);
		assert.equal(a.ok, true, JSON.stringify(a));
		assert.equal(a.trace, b.trace);
		assert.notEqual(a.seen.dice, c.seen.dice);
	},
	async "finds the first tick that differs"() {
		const r = await client(game({ "main.gd": ["	player.move_and_slide()", "	player.move_and_slide()\n	if Engine.get_physics_frames() == 20:\n		dice = int(Time.get_unix_time_from_system() * 1000000) + OS.get_process_id()"] }))("game_repeat", { steps: [{ wait: 60 }], runs: 2 });
		assert.equal(r.reason, "runs_differ", JSON.stringify(r));
		assert.deepEqual(Object.keys(r.difference.first), ["dice"]);
		assert.ok(r.difference.tick > 15 && r.difference.tick < 25);
	},
	async "finds a difference late in a long run"() {
		const r = await client(game({ "main.gd": ["	player.move_and_slide()", "	player.move_and_slide()\n	dice = Engine.get_physics_frames()\n	if dice == 21000:\n		dice = int(Time.get_unix_time_from_system() * 1000000) + OS.get_process_id()"] }))("game_repeat", { steps: [{ wait: 10000 }, { wait: 10000 }, { wait: 1500 }], runs: 2 });
		assert.equal(r.reason, "runs_differ", JSON.stringify(r).slice(0, 500));
		assert.ok(r.difference.tick > 20900 && r.difference.tick < 21100);
	},
	async "notices what a restart leaves behind"() {
		const r = await client(game({ "mathdot_game_test.gd": ["coins = 0", "coins += 0"] }))("game_play", { steps: [...win, { restart: true }] });
		assert.equal(r.reason, "restart_not_clean:coins");
		assert.equal(r.failed_step, 4);
	},
	async "wrong plans"() {
		const play = client(game());
		const cases = [
			[{ act: "fly" }, "unknown_action"],
			[{ act: "walk" }, "wrong_arguments"],
			[{ act: "walk", with: { direction: "up" } }, "wrong_argument:direction"],
			[{ act: "teleport", with: { x: 281 } }, "wrong_argument:x"],
			[{ act: "teleport", with: { x: 1.5 } }, "wrong_argument:x"],
			[{ expect: "gems", is: "==", value: 1 }, "unknown_field"],
			[{ expect: "coins", is: "==", value: "1" }, "wrong_type"],
			[{ expect: "playing", is: "<", value: true }, "wrong_type"],
			[{ expect: "coins", is: "==", value: 1 }, "expectation_failed"],
			[{ until: "coins", is: ">", value: 0, within: 5 }, "never_happened"],
			[{ restore: "nowhere" }, "no_such_checkpoint"],
		];
		for (let i = 0; i < cases.length; i += 4) {
			await Promise.all(cases.slice(i, i + 4).map(async ([step, reason]) => {
				const r = await play("game_play", { steps: [{ wait: 1 }, step] });
				assert.equal(r.ok, false);
				assert.equal(r.reason, reason, JSON.stringify([step, r]));
				assert.equal(r.failed_step, 1);
			}));
		}
		assert.equal((await play("game_play", { steps: [{ wait: 50 }], max_ticks: 10 })).reason, "out_of_ticks");
		assert.equal((await play("game_play", { steps: [{ run: "OS.execute" }] })).reason, "arguments");
		assert.equal((await play("game_play", { steps: [{ wait: 1 }], script: "x" })).reason, "arguments");
	},
	async "faults of the game are not hidden"() {
		const error = await client(game({ "main.gd": ["	player.move_and_slide()", "	player.move_and_slide()\n	if playing:\n		get_node(\"Gone\").hide()"] }))("game_play", { steps: [{ act: "press_start" }, { wait: 3 }] });
		assert.equal(error.reason, "errors_in_log");
		assert.ok(error.errors.length > 0);
		const quit = await client(game({ "main.gd": ["	player.move_and_slide()", "	get_tree().quit(3)"] }))("game_play", { steps: [{ wait: 30 }] });
		assert.equal(quit.reason, "game_stopped");
		const none = game();
		fs.rmSync(path.join(none, "mathdot_game_test.gd"));
		assert.equal((await client(none)("game_describe")).reason, "no_game_file");
	},
	async "refuses a plan for older files"() {
		const project = game(), play = client(project);
		const { revision } = await play("game_describe");
		assert.equal((await play("game_play", { steps: [{ wait: 1 }], expected_revision: revision })).ok, true);
		fs.appendFileSync(path.join(project, "main.gd"), "\n");
		assert.equal((await play("game_play", { steps: [{ wait: 1 }], expected_revision: revision })).reason, "game_changed");
	},
	async "over a real pipe"() {
		const child = cp.spawn(process.execPath, [path.join(__dirname, "server.cjs"), engine, game()], { stdio: ["pipe", "pipe", "inherit"] });
		const lines = readline.createInterface({ input: child.stdout })[Symbol.asyncIterator]();
		const ask = async message => { child.stdin.write(JSON.stringify(message) + "\n"); return JSON.parse((await lines.next()).value); };
		assert.equal((await ask({ jsonrpc: "2.0", id: 1, method: "tools/call", params: { name: "game_describe" } })).error.code, -32000);
		assert.equal((await ask({ jsonrpc: "2.0", id: 2, method: "initialize", params: {} })).result.protocolVersion, "2025-06-18");
		child.stdin.write('{"jsonrpc":"2.0","method":"notifications/initialized"}\nnot json\n');
		assert.equal(JSON.parse((await lines.next()).value).error.code, -32600);
		assert.deepEqual((await ask({ jsonrpc: "2.0", id: 3, method: "tools/list" })).result.tools.map(t => t.name), ["game_describe", "game_play", "game_repeat"]);
		const played = (await ask({ jsonrpc: "2.0", id: 4, method: "tools/call", params: { name: "game_play", arguments: { steps: win } } })).result;
		assert.equal(played.isError, false);
		assert.deepEqual(JSON.parse(played.content[0].text), played.structuredContent);
		child.stdin.end();
		assert.equal(await new Promise(done => child.on("close", done)), 0);
	},
	async "argument checker"() {
		const schema = { type: "object", properties: { n: { type: "integer", minimum: 1 } }, required: ["n"], additionalProperties: false };
		assert.equal(check(schema, { n: 1 }), "");
		for (const bad of [null, [], {}, { n: 0 }, { n: 1.5 }, { n: "1" }, { n: 1, m: 1 }, JSON.parse('{"n":1,"__proto__":1}')]) assert.notEqual(check(schema, bad), "", JSON.stringify(bad));
	},
};

(async () => {
	// Each test plays in a copy of its own, so a few can run side by side.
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
